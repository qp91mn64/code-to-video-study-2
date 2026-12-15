"""Drawing toolkit for the matrix-multiplication explainer.

The whole video is drawn with Pillow on a fixed 1920x1080 canvas. Fades are
implemented by mixing a foreground colour with its known backdrop, so the
drawing path stays in RGB mode and remains fast enough for frame-by-frame
rendering.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional, Sequence

from PIL import ImageFont

WIDTH = 1920
HEIGHT = 1080
FPS = 30

Color = tuple[int, int, int]


def rgb(value: str) -> Color:
    """Convert '#RRGGBB' to an RGB tuple."""
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


# Palette: warm paper, dark ink, coral for rows / coefficients, teal for
# columns / results, pale gold for computed entries.
BG: Color = rgb("#F7F4ED")
INK: Color = rgb("#202B36")
MUTED: Color = rgb("#697480")
ORANGE: Color = rgb("#D65A3A")
TEAL: Color = rgb("#247B85")
GOLD: Color = rgb("#D99A2B")
GOLD_DARK: Color = rgb("#A97016")
GOLD_LIGHT: Color = rgb("#F7E1A6")
BOX_EMPTY: Color = rgb("#ECE8DF")
PANEL: Color = rgb("#FFFDF8")
BORDER: Color = rgb("#E2DCD1")
TRACK: Color = rgb("#E5E0D6")
PROGRESS: Color = rgb("#303C48")

# Fonts shipped with Windows. The project targets Windows; on another OS
# point these names at suitable Chinese sans / math serif fonts.
_FONT_DIR = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
_FONT_FILES = {
    "cn": ("msyh.ttc", 0),       # Microsoft YaHei
    "cnb": ("msyhbd.ttc", 0),    # Microsoft YaHei Bold
    "m": ("cambria.ttc", 0),     # Cambria (math text and numerals)
    "mi": ("cambriai.ttf", 0),   # Cambria Italic
    "mb": ("cambriab.ttf", 0),   # Cambria Bold
    "mbi": ("cambriaz.ttf", 0),  # Cambria Bold Italic
}


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def mix(color: Color, backdrop: Color, amount: float) -> Color:
    """Blend color over backdrop. amount=1 keeps color, amount=0 hides it."""
    amount = clamp(amount)
    return tuple(round(color[i] * amount + backdrop[i] * (1.0 - amount)) for i in range(3))  # type: ignore[return-value]


def ease_out(value: float) -> float:
    value = clamp(value)
    return 1.0 - (1.0 - value) ** 3


def ease_in_out(value: float) -> float:
    value = clamp(value)
    return value * value * (3.0 - 2.0 * value)


def appear(t: float, start: float, duration: float = 0.4) -> float:
    """Ease-out progress of an element that starts at `start`."""
    if duration <= 0:
        return 1.0 if t >= start else 0.0
    return ease_out(clamp((t - start) / duration))


def leave(t: float, start: float, duration: float = 0.3) -> float:
    """1 before `start`, easing to 0 over `duration`."""
    if duration <= 0:
        return 0.0 if t >= start else 1.0
    return 1.0 - ease_in_out(clamp((t - start) / duration))


@lru_cache(maxsize=512)
def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    """Load and cache a font face at a pixel size."""
    if kind not in _FONT_FILES:
        raise ValueError(f"Unknown font kind: {kind!r}")
    filename, index = _FONT_FILES[kind]
    path = _FONT_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Missing font {path}. This renderer expects the Windows fonts "
            "Microsoft YaHei and Cambria."
        )
    return ImageFont.truetype(str(path), size=size, index=index)


@dataclass(frozen=True)
class Span:
    """A piece of a line of text with its own font and optional colour."""

    text: str
    kind: str = "m"
    color: Optional[Color] = None
    scale: float = 1.0
    dy: float = 0.0  # baseline offset as a fraction of the base size


SUB_SCALE = 0.64
SUB_DY = 0.18


def S(
    text: str,
    kind: str = "m",
    *,
    color: Optional[Color] = None,
    scale: float = 1.0,
    dy: float = 0.0,
) -> Span:
    return Span(text, kind, color, scale, dy)


def SUB(text: str, kind: str = "m", *, color: Optional[Color] = None) -> Span:
    return Span(text, kind=kind, color=color, scale=SUB_SCALE, dy=SUB_DY)


@lru_cache(maxsize=8192)
def _spans_width_cached(spans: tuple[Span, ...], size: int) -> float:
    total = 0.0
    for span in spans:
        face = font(span.kind, max(1, round(size * span.scale)))
        total += face.getlength(span.text)
    return total


def spans_width(spans: Sequence[Span], size: float) -> float:
    return _spans_width_cached(tuple(spans), int(round(size)))


def draw_spans(
    draw,
    spans: Sequence[Span],
    *,
    x: float,
    y: float,
    size: float,
    color: Color = INK,
    alpha: float = 1.0,
    backdrop: Color = BG,
    align: str = "left",
) -> float:
    """Draw rich text with a shared baseline. Returns the line width."""
    if alpha <= 0:
        return 0.0
    spans_tuple = tuple(spans)
    size_i = int(round(size))
    width = _spans_width_cached(spans_tuple, size_i)
    if align == "center":
        x -= width / 2.0
    elif align == "right":
        x -= width
    cursor = x
    for span in spans_tuple:
        face = font(span.kind, max(1, round(size_i * span.scale)))
        fill = mix(span.color or color, backdrop, alpha)
        draw.text(
            (round(cursor), round(y + span.dy * size_i)),
            span.text,
            font=face,
            fill=fill,
            anchor="ls",
        )
        cursor += face.getlength(span.text)
    return width


def draw_text(
    draw,
    text: str,
    *,
    x: float,
    y: float,
    kind: str = "cn",
    size: float = 40,
    color: Color = INK,
    alpha: float = 1.0,
    backdrop: Color = BG,
    align: str = "left",
) -> float:
    return draw_spans(
        draw,
        [S(text, kind)],
        x=x,
        y=y,
        size=size,
        color=color,
        alpha=alpha,
        backdrop=backdrop,
        align=align,
    )


@dataclass(frozen=True)
class Block:
    spans: tuple[Span, ...]
    alpha: float = 1.0
    gap_after: float = 0.0


def blk(spans: Sequence[Span], alpha: float = 1.0, gap_after: float = 0.0) -> Block:
    return Block(tuple(spans), alpha, gap_after)


def draw_blocks(
    draw,
    blocks: Sequence[Block],
    *,
    x: float,
    y: float,
    size: float,
    color: Color = INK,
    alpha: float = 1.0,
    backdrop: Color = BG,
    align: str = "left",
) -> float:
    """Draw consecutive rich-text blocks, each with its own alpha.

    Blocks keep their space even while their alpha is zero, so elements can
    fade in one by one without the line shifting.
    """
    size_i = int(round(size))
    total = sum(_spans_width_cached(b.spans, size_i) + b.gap_after for b in blocks)
    if align == "center":
        x -= total / 2.0
    elif align == "right":
        x -= total
    cursor = x
    for block in blocks:
        width = _spans_width_cached(block.spans, size_i)
        draw_spans(
            draw,
            block.spans,
            x=cursor,
            y=y,
            size=size,
            color=color,
            alpha=alpha * block.alpha,
            backdrop=backdrop,
        )
        cursor += width + block.gap_after
    return total


def rect(
    draw,
    box: Sequence[float],
    *,
    fill: Optional[Color] = None,
    radius: float = 0.0,
    outline: Optional[Color] = None,
    width: int = 1,
) -> None:
    x0, y0, x1, y1 = (round(v) for v in box)
    if radius > 0:
        draw.rounded_rectangle(
            (x0, y0, x1, y1),
            radius=round(radius),
            fill=fill,
            outline=outline,
            width=width,
        )
    else:
        draw.rectangle((x0, y0, x1, y1), fill=fill, outline=outline, width=width)


@dataclass(frozen=True)
class MatrixGeom:
    """Geometry of a bracketed matrix; x/y are the outer top-left corner."""

    x: float
    y: float
    rows: int
    cols: int
    cell_w: float
    cell_h: float
    pad_x: float = 24.0
    pad_y: float = 14.0

    @property
    def total_width(self) -> float:
        return 2.0 * self.pad_x + self.cols * self.cell_w

    @property
    def total_height(self) -> float:
        return 2.0 * self.pad_y + self.rows * self.cell_h

    @property
    def center_x(self) -> float:
        return self.x + self.total_width / 2.0

    @property
    def center_y(self) -> float:
        return self.y + self.total_height / 2.0

    @property
    def content_left(self) -> float:
        return self.x + self.pad_x

    @property
    def content_top(self) -> float:
        return self.y + self.pad_y

    def cell_box(
        self, row: int, col: int, *, inset_x: float = 0.0, inset_y: float = 0.0
    ) -> tuple[float, float, float, float]:
        x0 = self.content_left + col * self.cell_w + inset_x
        y0 = self.content_top + row * self.cell_h + inset_y
        x1 = self.content_left + (col + 1) * self.cell_w - inset_x
        y1 = self.content_top + (row + 1) * self.cell_h - inset_y
        return x0, y0, x1, y1

    def cell_center(self, row: int, col: int) -> tuple[float, float]:
        return (
            self.content_left + (col + 0.5) * self.cell_w,
            self.content_top + (row + 0.5) * self.cell_h,
        )


def draw_brackets(
    draw,
    geom: MatrixGeom,
    *,
    color: Color = INK,
    alpha: float = 1.0,
    backdrop: Color = BG,
    line_width: int = 4,
    tick: float = 18.0,
) -> None:
    if alpha <= 0:
        return
    ink = mix(color, backdrop, alpha)
    x0 = geom.x + 2
    x1 = geom.x + geom.total_width - 2
    top = geom.y + 2
    bottom = geom.y + geom.total_height - 2
    for xx, direction in ((x0, 1), (x1, -1)):
        draw.line([(round(xx), round(top)), (round(xx), round(bottom))], fill=ink, width=line_width)
        draw.line(
            [(round(xx), round(top)), (round(xx + direction * tick), round(top))],
            fill=ink,
            width=line_width,
        )
        draw.line(
            [(round(xx), round(bottom)), (round(xx + direction * tick), round(bottom))],
            fill=ink,
            width=line_width,
        )


def draw_matrix(
    draw,
    geom: MatrixGeom,
    values: Sequence[Sequence[int | str]],
    *,
    size: float = 52,
    color: Color = INK,
    alpha: float = 1.0,
    backdrop: Color = BG,
    row_highlight: Optional[tuple[int, Color, float]] = None,
    col_highlight: Optional[tuple[int, Color, float]] = None,
) -> None:
    """Draw a numeric matrix with optional row/column bands."""
    if alpha <= 0:
        return

    if row_highlight is not None:
        row, band_color, band_alpha = row_highlight
        strength = 0.22 * clamp(band_alpha * alpha)
        if strength > 0:
            x0 = geom.content_left - 6
            x1 = geom.content_left + geom.cols * geom.cell_w + 6
            y0 = geom.content_top + row * geom.cell_h + 4
            y1 = geom.content_top + (row + 1) * geom.cell_h - 4
            rect(draw, (x0, y0, x1, y1), fill=mix(band_color, BG, strength), radius=16)

    if col_highlight is not None:
        col, band_color, band_alpha = col_highlight
        strength = 0.22 * clamp(band_alpha * alpha)
        if strength > 0:
            x0 = geom.content_left + col * geom.cell_w + 4
            x1 = geom.content_left + (col + 1) * geom.cell_w - 4
            y0 = geom.content_top - 6
            y1 = geom.content_top + geom.rows * geom.cell_h + 6
            rect(draw, (x0, y0, x1, y1), fill=mix(band_color, BG, strength), radius=16)

    draw_brackets(draw, geom, color=color, alpha=alpha, backdrop=backdrop)
    face = font("m", max(1, round(size)))
    ink = mix(color, backdrop, alpha)
    for r, row in enumerate(values):
        for c, value in enumerate(row):
            cx, cy = geom.cell_center(r, c)
            draw.text((round(cx), round(cy)), str(value), font=face, fill=ink, anchor="mm")


def draw_heading(
    draw,
    number: str,
    title: str,
    *,
    alpha: float = 1.0,
    slide: float = 0.0,
    backdrop: Color = BG,
) -> None:
    """Small section number + section title in the top-left corner."""
    if alpha <= 0:
        return
    base_y = 136 + slide
    draw_spans(
        draw,
        [S(number, "cnb", color=ORANGE)],
        x=160,
        y=base_y - 11,
        size=30,
        alpha=alpha,
        backdrop=backdrop,
    )
    draw_spans(
        draw,
        [S(title, "cnb")],
        x=232,
        y=base_y,
        size=60,
        alpha=alpha,
        backdrop=backdrop,
    )

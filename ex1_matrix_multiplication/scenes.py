"""Scene scripts for the matrix-multiplication explainer.

Each scene function receives (draw, t, duration): t is local scene time in
seconds. Scene-level fades and the progress bar live in make_video.py.
"""

from __future__ import annotations

from typing import Callable

from video_kit import (
    BG,
    BORDER,
    BOX_EMPTY,
    GOLD_DARK,
    GOLD_LIGHT,
    INK,
    MUTED,
    ORANGE,
    PANEL,
    SUB,
    SUB_DY,
    SUB_SCALE,
    TEAL,
    WIDTH,
    MatrixGeom,
    S,
    Span,
    appear,
    blk,
    clamp,
    draw_blocks,
    draw_brackets,
    draw_heading,
    draw_matrix,
    draw_spans,
    ease_out,
    font,
    leave,
    mix,
    rect,
    spans_width,
)

# ---------------------------------------------------------------------------
# Shared content
# ---------------------------------------------------------------------------

# Worked example used in the "how to calculate" scene.
A_VALUES = (
    (1, 2, 0),
    (3, 1, 2),
)
B_VALUES = (
    (1, 0),
    (2, 1),
    (3, 2),
)
C_VALUES = (
    (5, 2),
    (11, 5),
)

# Counterexample for non-commutativity of matrix multiplication.
NC_A = (
    (1, 1),
    (0, 1),
)
NC_B = (
    (1, 0),
    (1, 1),
)
NC_AB = (
    (2, 1),
    (1, 1),
)
NC_BA = (
    (1, 1),
    (1, 2),
)

INTRO_DURATION = 4.5
DEFINITION_DURATION = 12.5
CALCULATION_DURATION = 19.2
PROPERTIES_DURATION = 19.5
VECTORS_DURATION = 25.5
OUTRO_DURATION = 5.3


def _spans_width(spans: list[Span], size: float) -> float:
    return spans_width(spans, size)


def _center_spans(draw, spans: list[Span], *, y: float, size: float, alpha: float = 1.0, color=INK) -> None:
    draw_spans(draw, spans, x=WIDTH / 2, y=y, size=size, color=color, alpha=alpha, align="center")


# ---------------------------------------------------------------------------
# 0. Intro
# ---------------------------------------------------------------------------


def draw_intro(draw, t: float, duration: float) -> None:
    title_alpha = appear(t, 0.35, 0.80)
    title_slide = (1.0 - title_alpha) * 20.0
    draw_spans(
        draw,
        [S("矩阵乘法", "cnb")],
        x=WIDTH / 2,
        y=522 + title_slide,
        size=136,
        alpha=title_alpha,
        align="center",
    )

    sub_alpha = appear(t, 0.90, 0.60)
    sub_slide = (1.0 - sub_alpha) * 14.0
    draw_blocks(
        draw,
        [blk([S("C", "mi"), S(" = ", "m"), S("A", "mi"), S("B", "mi")])],
        x=WIDTH / 2,
        y=662 + sub_slide,
        size=78,
        alpha=sub_alpha,
        align="center",
    )


# ---------------------------------------------------------------------------
# 01. Definition
# ---------------------------------------------------------------------------


def draw_definition(draw, t: float, duration: float) -> None:
    head_alpha = appear(t, 0.12, 0.42)
    draw_heading(draw, "01", "定义", alpha=head_alpha, slide=(1.0 - head_alpha) * 12.0)

    a_a = appear(t, 0.45, 0.50)
    a_b = appear(t, 0.72, 0.50)
    a_eq = appear(t, 1.05, 0.40)
    a_c = appear(t, 1.35, 0.50)
    line_alpha = appear(t, 0.45, 0.50)
    line_y = 438 + (1.0 - line_alpha) * 14.0

    sub = dict(scale=SUB_SCALE, dy=SUB_DY)
    blocks = [
        blk(
            [
                S("A", "mi"),
                S("m", "m", **sub),
                S("×", "m", **sub),
                S("n", "mb", color=ORANGE, **sub),
            ],
            a_a,
            gap_after=28,
        ),
        blk(
            [
                S("B", "mi"),
                S("n", "mb", color=ORANGE, **sub),
                S("×", "m", **sub),
                S("p", "m", **sub),
            ],
            a_b,
            gap_after=38,
        ),
        blk([S("=", "m")], a_eq, gap_after=38),
        blk(
            [
                S("C", "mi"),
                S("m", "m", **sub),
                S("×", "m", **sub),
                S("p", "m", **sub),
            ],
            a_c,
        ),
    ]
    draw_blocks(
        draw,
        blocks,
        x=WIDTH / 2,
        y=line_y,
        size=108,
        alpha=line_alpha,
        align="center",
    )

    key_alpha = appear(t, 2.35, 0.50)
    key_slide = (1.0 - key_alpha) * 12.0
    draw_blocks(
        draw,
        [blk([S("内侧维度", "cnb", color=ORANGE), S("相同，才能相乘", "cnb")])],
        x=WIDTH / 2,
        y=632 + key_slide,
        size=54,
        alpha=key_alpha,
        align="center",
    )

    note_alpha = appear(t, 3.0, 0.50)
    note_slide = (1.0 - note_alpha) * 10.0
    draw_blocks(
        draw,
        [
            blk(
                [
                    S("结果取外侧两维：", "cn"),
                    S("m", "mi", color=INK),
                    S(" × ", "m", color=INK),
                    S("p", "mi", color=INK),
                ]
            )
        ],
        x=WIDTH / 2,
        y=713 + note_slide,
        size=38,
        alpha=note_alpha,
        color=MUTED,
        align="center",
    )


# ---------------------------------------------------------------------------
# 02. How to calculate
# ---------------------------------------------------------------------------

_CALC_CELL_W = 108.0
_CALC_CELL_H = 100.0
_CALC_GAP = 28.0
_CALC_CENTER_Y = 590.0
_CALC_EXPANSION_Y = 860.0


def _build_calc_layout():
    a_width = 2 * 24 + 3 * _CALC_CELL_W
    b_width = 2 * 24 + 2 * _CALC_CELL_W
    op_size = 60.0
    op_w = _spans_width([S("×", "m")], op_size)
    eq_w = _spans_width([S("=", "m")], op_size)
    total = a_width + _CALC_GAP + op_w + _CALC_GAP + b_width + _CALC_GAP + eq_w + _CALC_GAP + b_width
    x = (WIDTH - total) / 2.0

    def centered_geom(px: float, rows: int, cols: int) -> MatrixGeom:
        height = 2 * 14 + rows * _CALC_CELL_H
        return MatrixGeom(px, _CALC_CENTER_Y - height / 2.0, rows, cols, _CALC_CELL_W, _CALC_CELL_H)

    geom_a = centered_geom(x, 2, 3)
    x += a_width + _CALC_GAP
    op1_x = x + op_w / 2.0
    x += op_w + _CALC_GAP
    geom_b = centered_geom(x, 3, 2)
    x += b_width + _CALC_GAP
    eq_x = x + eq_w / 2.0
    x += eq_w + _CALC_GAP
    geom_c = centered_geom(x, 2, 2)
    return geom_a, geom_b, geom_c, op1_x, eq_x, op_size


_CALC_GEOM_A, _CALC_GEOM_B, _CALC_GEOM_C, _CALC_OP1_X, _CALC_EQ_X, _CALC_OP_SIZE = _build_calc_layout()
_CELL_ORDER = ((0, 0), (0, 1), (1, 0), (1, 1))
_CELL_DURATIONS = (5.0, 3.4, 3.4, 3.4)
_CELL_STARTS = []
_cursor = 1.25
for _duration in _CELL_DURATIONS:
    _CELL_STARTS.append(_cursor)
    _cursor += _duration
_CALC_FINISH = _cursor  # 16.45 s


def _calc_cell_fill(t: float, row: int, col: int) -> float:
    idx = _CELL_ORDER.index((row, col))
    start = _CELL_STARTS[idx]
    duration = _CELL_DURATIONS[idx]
    return ease_out(clamp((t - (start + duration - 1.0)) / 0.30))


def _draw_calc_label(draw, geom: MatrixGeom, name: str, dims: str, alpha: float, slide: float) -> None:
    if alpha <= 0:
        return
    spans = [S(name, "mi"), S(f"  {dims}", "m", color=MUTED, scale=0.70)]
    draw_spans(
        draw,
        spans,
        x=geom.center_x,
        y=geom.y - 24 + slide,
        size=44,
        alpha=alpha,
        align="center",
    )


def _draw_rule_line(draw, t: float) -> None:
    a_rule = appear(t, 0.12, 0.45)
    rule = [
        S("c", "mi"),
        SUB("ij"),
        S(" = ", "m"),
        S("A", "mi"),
        S(" 的第 ", "cn"),
        S("i", "mi"),
        S(" 行", "cn", color=ORANGE),
        S(" · ", "m"),
        S("B", "mi"),
        S(" 的第 ", "cn"),
        S("j", "mi"),
        S(" 列", "cn", color=TEAL),
    ]
    draw_spans(
        draw,
        rule,
        x=WIDTH / 2,
        y=245 + (1.0 - a_rule) * 10.0,
        size=44,
        alpha=a_rule,
        align="center",
    )
    a_sub = appear(t, 0.25, 0.40)
    draw_spans(
        draw,
        [S("对应相乘，再相加", "cn")],
        x=WIDTH / 2,
        y=297 + (1.0 - a_sub) * 8.0,
        size=35,
        color=MUTED,
        alpha=a_sub,
        align="center",
    )


def _draw_calc_result_matrix(draw, geom: MatrixGeom, t: float, setup: float, current) -> None:
    draw_brackets(draw, geom, alpha=setup)
    if setup <= 0:
        return
    face = font("m", 54)
    for r in range(2):
        for c in range(2):
            fill = _calc_cell_fill(t, r, c)
            cell_bg = mix(BOX_EMPTY, BG, setup)
            if fill > 0:
                cell_bg = mix(GOLD_LIGHT, cell_bg, fill)
            box = geom.cell_box(r, c, inset_x=7, inset_y=6)
            rect(draw, box, fill=cell_bg, radius=16)
            if fill > 0:
                cx, cy = geom.cell_center(r, c)
                draw.text(
                    (round(cx), round(cy)),
                    str(C_VALUES[r][c]),
                    font=face,
                    fill=mix(INK, cell_bg, fill),
                    anchor="mm",
                )
    if current is not None:
        r, c, hi_alpha = current
        if hi_alpha > 0:
            fill = _calc_cell_fill(t, r, c)
            cell_bg = mix(GOLD_LIGHT, mix(BOX_EMPTY, BG, setup), fill)
            box = geom.cell_box(r, c, inset_x=7, inset_y=6)
            rect(
                draw,
                box,
                outline=mix(GOLD_DARK, cell_bg, hi_alpha),
                radius=16,
                width=4,
            )


def _draw_calc_expansion(draw, t: float) -> None:
    last_idx = len(_CELL_ORDER) - 1
    current_idx = None
    for idx, (start, duration) in enumerate(zip(_CELL_STARTS, _CELL_DURATIONS)):
        if start <= t < start + duration:
            current_idx = idx
            break

    persistent = False
    if current_idx is None:
        # Keep the final worked example on screen once every result is filled.
        if t < _CELL_STARTS[last_idx] + _CELL_DURATIONS[last_idx]:
            return
        current_idx = last_idx
        persistent = True

    r, c = _CELL_ORDER[current_idx]
    start = _CELL_STARTS[current_idx]
    duration = _CELL_DURATIONS[current_idx]
    local = duration if persistent else t - start

    if persistent or current_idx == last_idx:
        expr_alpha = appear(local, 0.25, 0.35)
    else:
        expr_alpha = appear(local, 0.25, 0.35) * leave(local, duration - 0.32, 0.24)
    if expr_alpha <= 0:
        return

    result_at = 1.15 if current_idx == 0 else 0.85
    result_alpha = appear(local, result_at, 0.36)

    expression: list[Span] = [S("c", "mi"), SUB(f"{r + 1}{c + 1}"), S(" = ", "m")]
    terms = 3
    for k in range(terms):
        expression.append(S(str(A_VALUES[r][k]), "m", color=ORANGE))
        expression.append(S("×", "m"))
        expression.append(S(str(B_VALUES[k][c]), "m", color=TEAL))
        if k < terms - 1:
            expression.append(S(" + ", "m"))
    expression.append(S(" = ", "m"))
    result_spans = [S(str(C_VALUES[r][c]), "mb")]

    draw_blocks(
        draw,
        [blk(expression), blk(result_spans, alpha=result_alpha)],
        x=WIDTH / 2,
        y=_CALC_EXPANSION_Y,
        size=52,
        alpha=expr_alpha,
        align="center",
    )


def draw_calculation(draw, t: float, duration: float) -> None:
    head_alpha = appear(t, 0.12, 0.42)
    draw_heading(draw, "02", "怎么算", alpha=head_alpha, slide=(1.0 - head_alpha) * 12.0)
    _draw_rule_line(draw, t)

    setup = appear(t, 0.35, 0.55)
    slide = (1.0 - setup) * 12.0
    if setup <= 0:
        return

    geom_a = MatrixGeom(
        _CALC_GEOM_A.x, _CALC_GEOM_A.y + slide, 2, 3, _CALC_CELL_W, _CALC_CELL_H
    )
    geom_b = MatrixGeom(
        _CALC_GEOM_B.x, _CALC_GEOM_B.y + slide, 3, 2, _CALC_CELL_W, _CALC_CELL_H
    )
    geom_c = MatrixGeom(
        _CALC_GEOM_C.x, _CALC_GEOM_C.y + slide, 2, 2, _CALC_CELL_W, _CALC_CELL_H
    )

    current_idx = None
    for idx, (start, dur) in enumerate(zip(_CELL_STARTS, _CELL_DURATIONS)):
        if start <= t < start + dur:
            current_idx = idx
            break

    row_hl = None
    col_hl = None
    current_for_c = None
    if current_idx is not None:
        row, col = _CELL_ORDER[current_idx]
        raw = t - _CELL_STARTS[current_idx]
        hi_in = ease_out(clamp(raw / 0.35))
        hi_out = leave(raw, _CELL_DURATIONS[current_idx] - 0.35, 0.30)
        hi_alpha = hi_in * hi_out
        if hi_alpha > 0:
            row_hl = (row, ORANGE, hi_alpha)
            col_hl = (col, TEAL, hi_alpha)
            current_for_c = (row, col, hi_alpha)

    _draw_calc_label(draw, geom_a, "A", "2×3", setup, slide)
    _draw_calc_label(draw, geom_b, "B", "3×2", setup, slide)
    _draw_calc_label(draw, geom_c, "C", "2×2", setup, slide)

    op_ink = mix(INK, BG, setup)
    op_font = font("m", int(_CALC_OP_SIZE))
    draw.text(
        (round(_CALC_OP1_X), round(_CALC_CENTER_Y + slide)),
        "×",
        font=op_font,
        fill=op_ink,
        anchor="mm",
    )
    draw.text(
        (round(_CALC_EQ_X), round(_CALC_CENTER_Y + slide)),
        "=",
        font=op_font,
        fill=op_ink,
        anchor="mm",
    )

    draw_matrix(
        draw,
        geom_a,
        A_VALUES,
        size=56,
        alpha=setup,
        row_highlight=row_hl,
    )
    draw_matrix(
        draw,
        geom_b,
        B_VALUES,
        size=56,
        alpha=setup,
        col_highlight=col_hl,
    )
    _draw_calc_result_matrix(draw, geom_c, t, setup, current_for_c)
    _draw_calc_expansion(draw, t)


# ---------------------------------------------------------------------------
# 03. Properties
# ---------------------------------------------------------------------------

_CARD_X = 150.0
_CARD_Y0 = 270.0
_CARD_W = 780.0
_CARD_H = 150.0
_CARD_GAP = 24.0
_CARD_STARTS = (0.45, 1.45, 2.45)

_PANEL_X = 990.0
_PANEL_Y = 270.0
_PANEL_W = 780.0
_PANEL_H = 650.0
_PANEL_BOTTOM = _PANEL_Y + _PANEL_H
_PANEL_HEADING_Y = 330.0


def _card_formula(index: int) -> list[Span]:
    if index == 0:
        return [
            S("(", "m"),
            S("AB", "mi"),
            S(")", "m"),
            S("C", "mi"),
            S(" = ", "m"),
            S("A", "mi"),
            S("(", "m"),
            S("BC", "mi"),
            S(")", "m"),
        ]
    if index == 1:
        return [
            S("A", "mi"),
            S("(", "m"),
            S("B", "mi"),
            S(" + ", "m"),
            S("C", "mi"),
            S(")", "m"),
            S(" = ", "m"),
            S("AB", "mi"),
            S(" + ", "m"),
            S("AC", "mi"),
            S("    ", "m"),
            S("(", "m"),
            S("A", "mi"),
            S(" + ", "m"),
            S("B", "mi"),
            S(")", "m"),
            S("C", "mi"),
            S(" = ", "m"),
            S("AC", "mi"),
            S(" + ", "m"),
            S("BC", "mi"),
        ]
    return [
        S("I", "mi"),
        SUB("m"),
        S("A", "mi"),
        S(" = ", "m"),
        S("A", "mi"),
        S("I", "mi"),
        SUB("n"),
        S(" = ", "m"),
        S("A", "mi"),
    ]


_CARD_LABELS = ("结合律", "分配律", "单位矩阵")


def _draw_cards(draw, t: float) -> None:
    for index in range(3):
        alpha = appear(t, _CARD_STARTS[index], 0.45)
        if alpha <= 0:
            continue
        ease = appear(t, _CARD_STARTS[index], 0.45)
        top = _CARD_Y0 + index * (_CARD_H + _CARD_GAP) + (1.0 - ease) * 16.0
        rect(
            draw,
            (_CARD_X, top, _CARD_X + _CARD_W, top + _CARD_H),
            fill=mix(PANEL, BG, alpha),
            radius=20,
            outline=mix(BORDER, BG, alpha),
            width=2,
        )
        draw_spans(
            draw,
            [S(_CARD_LABELS[index], "cn")],
            x=_CARD_X + 36,
            y=top + 46,
            size=28,
            color=MUTED,
            alpha=alpha,
        )
        draw_spans(
            draw,
            _card_formula(index),
            x=_CARD_X + 36,
            y=top + 110,
            size=42,
            alpha=alpha,
        )

    note_alpha = appear(t, 3.15, 0.40)
    if note_alpha > 0:
        draw_spans(
            draw,
            [S("前提：相关矩阵的维度匹配。", "cn")],
            x=_CARD_X + 6,
            y=838,
            size=30,
            color=MUTED,
            alpha=note_alpha,
        )


def _draw_inline_label(draw, spans: list[Span], *, x: float, center_y: float, size: float, alpha: float, backdrop) -> float:
    label_width = _spans_width(spans, size)
    draw_spans(
        draw,
        spans,
        x=x,
        y=center_y + size * 0.33,
        size=size,
        alpha=alpha,
        backdrop=backdrop,
    )
    return label_width


def _draw_properties_panel(draw, t: float) -> None:
    panel_alpha = appear(t, 3.42, 0.40)
    if panel_alpha <= 0:
        return
    rect(
        draw,
        (_PANEL_X, _PANEL_Y, _PANEL_X + _PANEL_W, _PANEL_BOTTOM),
        fill=mix(PANEL, BG, panel_alpha),
        radius=26,
        outline=mix(BORDER, BG, panel_alpha),
        width=2,
    )

    head_alpha = appear(t, 3.82, 0.40)
    if head_alpha > 0:
        draw_spans(
            draw,
            [S("交换律一般不成立", "cnb")],
            x=_PANEL_X + 44,
            y=_PANEL_HEADING_Y,
            size=40,
            alpha=head_alpha,
            backdrop=PANEL,
        )

    label_size = 40.0
    cell_w, cell_h = 70.0, 60.0
    pad_x, pad_y = 20.0, 14.0
    mat_w = 2 * pad_x + 2 * cell_w
    top_y = 424.0
    result_y = 656.0
    matrix_size = 44.0

    label_a = [S("A", "mi"), S(" = ", "m")]
    label_b = [S("B", "mi"), S(" = ", "m")]
    label_ab = [S("AB", "mi"), S(" = ", "m")]
    label_ba = [S("BA", "mi"), S(" = ", "m")]

    # Top row: A and B.
    top_alpha = appear(t, 4.12, 0.45)
    if top_alpha > 0:
        slide = (1.0 - top_alpha) * 12.0
        la_w = _spans_width(label_a, label_size)
        lb_w = _spans_width(label_b, label_size)
        gap = 70.0
        total = la_w + mat_w + gap + lb_w + mat_w
        x = _PANEL_X + (_PANEL_W - total) / 2.0
        for values, label, lw in ((NC_A, label_a, la_w), (NC_B, label_b, lb_w)):
            geom = MatrixGeom(x + lw, top_y + slide, 2, 2, cell_w, cell_h, pad_x, pad_y)
            _draw_inline_label(
                draw,
                label,
                x=x,
                center_y=geom.center_y,
                size=label_size,
                alpha=top_alpha,
                backdrop=PANEL,
            )
            draw_matrix(
                draw,
                geom,
                values,
                size=matrix_size,
                alpha=top_alpha,
                backdrop=PANEL,
            )
            x += lw + mat_w + gap

    # Two products: AB and BA, laid out as one centered pair.
    w_ab = _spans_width(label_ab, label_size)
    w_ba = _spans_width(label_ba, label_size)
    gap = 48.0
    total = w_ab + mat_w + gap + w_ba + mat_w
    x_ab = _PANEL_X + (_PANEL_W - total) / 2.0
    result_groups = (
        (x_ab, w_ab, NC_AB, label_ab, 5.32),
        (x_ab + w_ab + mat_w + gap, w_ba, NC_BA, label_ba, 6.82),
    )
    for group_x, label_w, values, label, start in result_groups:
        alpha = appear(t, start, 0.45)
        if alpha <= 0:
            continue
        slide = (1.0 - alpha) * 12.0
        geom = MatrixGeom(
            group_x + label_w, result_y + slide, 2, 2, cell_w, cell_h, pad_x, pad_y
        )
        _draw_inline_label(
            draw,
            label,
            x=group_x,
            center_y=geom.center_y,
            size=label_size,
            alpha=alpha,
            backdrop=PANEL,
        )
        draw_matrix(
            draw,
            geom,
            values,
            size=matrix_size,
            alpha=alpha,
            backdrop=PANEL,
        )

    conclusion_alpha = appear(t, 8.35, 0.45)
    if conclusion_alpha > 0:
        draw_spans(
            draw,
            [
                S("AB", "mi"),
                S(" ", "m"),
                S("≠", "m", color=ORANGE),
                S(" ", "m"),
                S("BA", "mi"),
            ],
            x=_PANEL_X + _PANEL_W / 2.0,
            y=869,
            size=52,
            alpha=conclusion_alpha,
            backdrop=PANEL,
            align="center",
        )


def draw_properties(draw, t: float, duration: float) -> None:
    head_alpha = appear(t, 0.12, 0.42)
    draw_heading(draw, "03", "基本性质", alpha=head_alpha, slide=(1.0 - head_alpha) * 12.0)
    _draw_cards(draw, t)
    _draw_properties_panel(draw, t)


# ---------------------------------------------------------------------------
# 04. Relationship with vectors
# ---------------------------------------------------------------------------

_VEC_LABEL_X = 160.0
_VEC_CONTENT_X = 470.0
_VEC_ROWS = (
    # (label, formula baseline, formula spans, description spans)
    (
        "矩阵 × 向量",
        300.0,
        [
            S("Ax", "mi"),
            S(" = ", "m"),
            S("x", "mi", color=TEAL),
            SUB("1", "m", color=TEAL),
            S("a", "mi", color=ORANGE),
            SUB("1", "m", color=ORANGE),
            S(" + ", "m"),
            S("x", "mi", color=TEAL),
            SUB("2", "m", color=TEAL),
            S("a", "mi", color=ORANGE),
            SUB("2", "m", color=ORANGE),
            S(" + ⋯ + ", "m"),
            S("x", "mi", color=TEAL),
            SUB("n", "m", color=TEAL),
            S("a", "mi", color=ORANGE),
            SUB("n", "m", color=ORANGE),
        ],
        [
            S("A 的列向量 ", "cn"),
            S("a", "mi", color=ORANGE),
            SUB("j", "mi", color=ORANGE),
            S(" 的线性组合，", "cn"),
            S("x", "mi", color=TEAL),
            SUB("j", "mi", color=TEAL),
            S(" 是系数。", "cn"),
        ],
    ),
    (
        "矩阵 × 矩阵",
        570.0,
        [
            S("AB", "mi"),
            S(" = [", "m"),
            S("Ab", "mi", color=TEAL),
            SUB("1", "m", color=TEAL),
            S("   ", "m"),
            S("Ab", "mi", color=TEAL),
            SUB("2", "m", color=TEAL),
            S("   ", "m"),
            S("⋯", "m"),
            S("   ", "m"),
            S("Ab", "mi", color=TEAL),
            SUB("p", "mi", color=TEAL),
            S("]", "m"),
        ],
        [
            S("B 的每一列 ", "cn"),
            S("b", "mi", color=ORANGE),
            SUB("j", "mi", color=ORANGE),
            S(" 被 ", "cn"),
            S("A", "mi"),
            S(" 作用，成为 ", "cn"),
            S("AB", "mi"),
            S(" 的对应列。", "cn"),
        ],
    ),
    (
        "变换的复合",
        840.0,
        [
            S("(AB)x", "mi"),
            S(" = ", "m"),
            S("A(Bx)", "mi"),
        ],
        [
            S("先作用 ", "cn"),
            S("B", "mi"),
            S("，再作用 ", "cn"),
            S("A", "mi"),
            S("，等价于左乘乘积矩阵 ", "cn"),
            S("AB", "mi"),
            S("。", "cn"),
        ],
    ),
)
_VEC_STARTS = (0.55, 8.0, 15.45)


def draw_vectors(draw, t: float, duration: float) -> None:
    head_alpha = appear(t, 0.12, 0.42)
    draw_heading(draw, "04", "与向量的关系", alpha=head_alpha, slide=(1.0 - head_alpha) * 12.0)

    for idx, (label, formula_y, formula_spans, desc_spans) in enumerate(_VEC_ROWS):
        start = _VEC_STARTS[idx]
        label_alpha = appear(t, start, 0.40)
        formula_alpha = appear(t, start + 0.08, 0.45)
        desc_alpha = appear(t, start + 0.42, 0.45)

        if label_alpha > 0:
            draw_spans(
                draw,
                [S(label, "cnb", color=ORANGE)],
                x=_VEC_LABEL_X,
                y=formula_y - 10 + (1.0 - label_alpha) * 12.0,
                size=30,
                alpha=label_alpha,
            )
        if formula_alpha > 0:
            draw_spans(
                draw,
                formula_spans,
                x=_VEC_CONTENT_X,
                y=formula_y + (1.0 - formula_alpha) * 14.0,
                size=64,
                alpha=formula_alpha,
            )
        if desc_alpha > 0:
            draw_spans(
                draw,
                desc_spans,
                x=_VEC_CONTENT_X,
                y=formula_y + 66 + (1.0 - desc_alpha) * 12.0,
                size=34,
                color=MUTED,
                alpha=desc_alpha,
            )


# ---------------------------------------------------------------------------
# 05. Outro
# ---------------------------------------------------------------------------


def draw_outro(draw, t: float, duration: float) -> None:
    a_label = appear(t, 0.28, 0.45)
    if a_label > 0:
        _center_spans(
            draw,
            [S("矩阵乘法", "cnb", color=ORANGE)],
            y=350 + (1.0 - a_label) * 10.0,
            size=32,
            alpha=a_label,
        )

    a1 = appear(t, 0.50, 0.55)
    if a1 > 0:
        _center_spans(
            draw,
            [
                S("左边取", "cnb"),
                S("行", "cnb", color=ORANGE),
                S("，右边取", "cnb"),
                S("列", "cnb", color=TEAL),
            ],
            y=525 + (1.0 - a1) * 16.0,
            size=74,
            alpha=a1,
        )

    a2 = appear(t, 0.90, 0.55)
    if a2 > 0:
        _center_spans(
            draw,
            [S("对应相乘，再相加", "cnb")],
            y=635 + (1.0 - a2) * 16.0,
            size=74,
            alpha=a2,
        )

    a3 = appear(t, 1.30, 0.50)
    if a3 > 0:
        _center_spans(
            draw,
            [S("内侧维度相同，结果取外侧两维", "cn")],
            y=752 + (1.0 - a3) * 10.0,
            size=38,
            color=MUTED,
            alpha=a3,
        )


SceneDraw = Callable[[object, float, float], None]

SCENES = (
    ("intro", INTRO_DURATION, draw_intro),
    ("definition", DEFINITION_DURATION, draw_definition),
    ("calculation", CALCULATION_DURATION, draw_calculation),
    ("properties", PROPERTIES_DURATION, draw_properties),
    ("vectors", VECTORS_DURATION, draw_vectors),
    ("outro", OUTRO_DURATION, draw_outro),
)

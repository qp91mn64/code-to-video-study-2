"""Verify the math, the renderer, and the encoded MP4.

Run from anywhere:
    python ex1_matrix_multiplication/tests/verify_video.py

The script writes a timestamped Markdown report and a contact sheet next to
itself. It exits with code 1 if any check fails.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
TESTS = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import make_video  # noqa: E402
import scenes  # noqa: E402
from video_kit import BG, INK  # noqa: E402

VIDEO = ROOT / "matrix_multiplication.mp4"
CONTACT_SHEET = TESTS / "contact_sheet.png"
EXPECTED_SECONDS = 86.5
EXPECTED_FPS = 30
EXPECTED_SIZE = (1920, 1080)

SHEET_FRAMES = (
    (2.6, "开场"),
    (10.5, "定义：维度规则"),
    (21.0, "计算：第 1 行 × 第 1 列"),
    (35.0, "计算：四个元素完成"),
    (42.0, "性质：展示过程中"),
    (51.0, "性质：反例完成"),
    (63.0, "向量：矩阵 × 向量"),
    (80.3, "向量：三条关系"),
    (84.2, "收尾口诀"),
)


def matmul(a, b):
    rows = len(a)
    inner = len(b)
    cols = len(b[0])
    assert len(a[0]) == inner
    return [
        [sum(a[i][k] * b[k][j] for k in range(inner)) for j in range(cols)]
        for i in range(rows)
    ]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_font(size: int):
    font_path = Path("C:/Windows/Fonts/msyh.ttc")
    try:
        return ImageFont.truetype(str(font_path), size=size)
    except OSError:
        return ImageFont.load_default()


def make_contact_sheet(ffmpeg: str, out_path: Path) -> None:
    """Extract frames from the encoded MP4 and tile them."""
    tile_w, tile_h = 640, 360
    margin, gap, label_h = 24, 18, 38
    cols = 3
    rows = (len(SHEET_FRAMES) + cols - 1) // cols
    sheet_w = margin * 2 + cols * tile_w + (cols - 1) * gap
    sheet_h = margin * 2 + rows * (tile_h + label_h) + (rows - 1) * gap
    sheet = Image.new("RGB", (sheet_w, sheet_h), BG)
    draw = ImageDraw.Draw(sheet)
    label_font = load_font(22)

    with tempfile.TemporaryDirectory(prefix="mm_verify_") as tmp:
        tmp_path = Path(tmp)
        for idx, (timestamp, label) in enumerate(SHEET_FRAMES):
            frame_path = tmp_path / f"frame_{idx:02d}.png"
            cmd = [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                f"{timestamp:.3f}",
                "-i",
                str(VIDEO),
                "-frames:v",
                "1",
                str(frame_path),
            ]
            subprocess.run(cmd, check=True)
            tile = Image.open(frame_path).convert("RGB").resize(
                (tile_w, tile_h), Image.Resampling.LANCZOS
            )
            col = idx % cols
            row = idx // cols
            x = margin + col * (tile_w + gap)
            y = margin + row * (tile_h + label_h + gap)
            sheet.paste(tile, (x, y))
            caption = f"{idx + 1:02d}  {label}  ·  {timestamp:.1f}s"
            draw.text((x, y + tile_h + 8), caption, font=label_font, fill=INK)
    sheet.save(out_path)
    print(f"contact sheet: {out_path}")


def main() -> int:
    checks: list[tuple[str, bool, str]] = []

    def record(name: str, ok: bool, detail: str) -> None:
        checks.append((name, bool(ok), detail))
        print(("PASS" if ok else "FAIL"), name, "-", detail)

    # 1. Mathematical content.
    product = matmul(scenes.A_VALUES, scenes.B_VALUES)
    record(
        "工作示例 2×3 × 3×2 的结果",
        product == [list(row) for row in scenes.C_VALUES],
        f"code={product}, displayed={[list(row) for row in scenes.C_VALUES]}",
    )
    record(
        "反例 AB",
        matmul(scenes.NC_A, scenes.NC_B) == [list(row) for row in scenes.NC_AB],
        f"computed={matmul(scenes.NC_A, scenes.NC_B)}",
    )
    record(
        "反例 BA 且 AB ≠ BA",
        matmul(scenes.NC_B, scenes.NC_A) == [list(row) for row in scenes.NC_BA]
        and scenes.NC_AB != scenes.NC_BA,
        f"computed={matmul(scenes.NC_B, scenes.NC_A)}",
    )
    record(
        "时长与帧数计算",
        abs(make_video.TOTAL_SECONDS - EXPECTED_SECONDS) < 1e-6
        and make_video.TOTAL_FRAMES == round(EXPECTED_SECONDS * EXPECTED_FPS),
        f"total={make_video.TOTAL_SECONDS}s, frames={make_video.TOTAL_FRAMES}",
    )

    # 2. Renderer smoke test at each scene midpoint.
    smoke_failures = []
    for name, start, end, _draw_fn, _duration in make_video.TIMELINE:
        midpoint = (start + end) / 2.0
        try:
            frame = make_video.render_frame(midpoint)
            if frame.size != EXPECTED_SIZE or frame.mode != "RGB":
                smoke_failures.append(f"{name}@{midpoint:.1f}s size/mode={frame.size}/{frame.mode}")
        except Exception as exc:  # pragma: no cover - diagnostic path
            smoke_failures.append(f"{name}@{midpoint:.1f}s: {exc}")
    record(
        "六个场景的中点静帧均渲染成功",
        not smoke_failures,
        "all 1920x1080 RGB" if not smoke_failures else "; ".join(smoke_failures),
    )

    # 3. Encoded file.
    record("MP4 存在", VIDEO.exists(), str(VIDEO))
    video_ok = False
    meta_text = ""
    decode_text = ""
    fps_ok = size_ok = codec_ok = False
    if VIDEO.exists():
        reader = imageio_ffmpeg.read_frames(str(VIDEO))
        try:
            meta = next(reader)
        finally:
            reader.close()
        size_ok = tuple(meta.get("size", ())) == EXPECTED_SIZE
        fps = float(meta.get("fps") or 0.0)
        fps_ok = abs(fps - EXPECTED_FPS) < 0.01
        codec = str(meta.get("codec", "")).lower()
        codec_ok = codec == "h264"
        meta_text = (
            f"codec={codec}, size={meta.get('size')}, source_size={meta.get('source_size')}, "
            f"fps={fps}, duration={meta.get('duration')}"
        )
        frame_count, duration = imageio_ffmpeg.count_frames_and_secs(str(VIDEO))
        decode_text = f"decoded frames={frame_count}, duration={duration:.3f}s"
        video_ok = (
            size_ok
            and fps_ok
            and codec_ok
            and frame_count == make_video.TOTAL_FRAMES
            and abs(duration - EXPECTED_SECONDS) < 0.06
        )
    record("H.264 编码", video_ok and codec_ok, meta_text)
    record("分辨率与帧率", video_ok and size_ok and fps_ok, decode_text)
    record("完整解码后的帧数与时长", video_ok, decode_text)

    if video_ok:
        make_contact_sheet(imageio_ffmpeg.get_ffmpeg_exe(), CONTACT_SHEET)
        record("从成片抽取关键帧并生成总览图", CONTACT_SHEET.exists(), str(CONTACT_SHEET))
    else:
        record("从成片抽取关键帧并生成总览图", False, "skipped because the video check failed")

    passed = sum(1 for _name, ok, _detail in checks if ok)
    all_ok = passed == len(checks)
    timestamp = datetime.now()
    report_name = f"verification_{timestamp:%Y%m%d-%H%M%S}.md"
    report_path = TESTS / report_name

    lines = [
        "# 矩阵乘法演示视频校验记录",
        "",
        f"- 时间：{timestamp.isoformat(timespec='seconds')}",
        f"- 成片：`{VIDEO.relative_to(ROOT.parent).as_posix()}`",
        f"- 结果：{'全部通过' if all_ok else '存在失败项'}（{passed}/{len(checks)}）",
    ]
    if VIDEO.exists():
        lines.extend(
            [
                f"- 文件大小：{VIDEO.stat().st_size:,} 字节",
                f"- SHA-256：`{sha256(VIDEO)}`",
                f"- 视频参数：{meta_text}",
                f"- 解码结果：{decode_text}",
            ]
        )
    lines.extend(["", "## 检查项", ""])
    for name, ok, detail in checks:
        lines.append(f"- [{'x' if ok else ' '}] {name}：{detail}")
    lines.extend(
        [
            "",
            "## 检查方法",
            "",
            "1. 用纯 Python 重新计算视频中的矩阵示例和交换律反例，与画面使用的常量比较。",
            "2. 重新渲染六个章节中点，确认 Pillow 绘制路径没有异常。",
            "3. 用 imageio-ffmpeg 读取成片的编码、分辨率、帧率、帧数和时长。",
            "4. 从编码后的 MP4 抽帧，生成 `contact_sheet.png` 供人工复核。",
            "",
            "运行命令：`python ex1_matrix_multiplication/tests/verify_video.py`",
        ]
    )
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"report: {report_path}")
    print(f"RESULT: {'PASS' if all_ok else 'FAIL'} ({passed}/{len(checks)})")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

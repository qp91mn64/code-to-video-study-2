"""Render the matrix-multiplication explainer to an MP4.

Usage:
    python make_video.py                    # full video
    python make_video.py --times 2,8,15     # save still frames for review
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw
import imageio_ffmpeg

from scenes import SCENES
from video_kit import BG, FPS, HEIGHT, PROGRESS, TRACK, WIDTH, clamp, ease_in_out

HERE = Path(__file__).resolve().parent
DEFAULT_OUTPUT = HERE / "matrix_multiplication.mp4"
SCENE_FADE = 0.28
PROGRESS_Y0 = 1072
PROGRESS_Y1 = 1076


def build_timeline():
    """Return [(name, start, end, draw_fn, duration)] and total seconds."""
    timeline = []
    cursor = 0.0
    for name, duration, draw_fn in SCENES:
        timeline.append((name, cursor, cursor + duration, draw_fn, duration))
        cursor += duration
    return timeline, cursor


TIMELINE, TOTAL_SECONDS = build_timeline()
TOTAL_FRAMES = int(round(TOTAL_SECONDS * FPS))


def _scene_at(t: float):
    for name, start, end, draw_fn, duration in TIMELINE:
        if start <= t < end:
            return name, start, end, draw_fn, duration
    # The final frame can land exactly on the end boundary.
    name, start, end, draw_fn, duration = TIMELINE[-1]
    return name, start, end, draw_fn, duration


def scene_fade(local_t: float, duration: float) -> float:
    fade_in = ease_in_out(clamp(local_t / SCENE_FADE))
    fade_out = ease_in_out(clamp((duration - local_t) / SCENE_FADE))
    return min(fade_in, fade_out)


def draw_progress(draw: ImageDraw.ImageDraw, fraction: float) -> None:
    draw.rectangle((0, PROGRESS_Y0, WIDTH, PROGRESS_Y1), fill=TRACK)
    x = round(WIDTH * clamp(fraction))
    if x > 0:
        draw.rectangle((0, PROGRESS_Y0, x, PROGRESS_Y1), fill=PROGRESS)


def render_frame(t: float) -> Image.Image:
    """Render one RGB frame at absolute time t (seconds)."""
    name, start, end, draw_fn, duration = _scene_at(t)
    local_t = t - start
    backdrop = Image.new("RGB", (WIDTH, HEIGHT), BG)
    scene_image = Image.new("RGB", (WIDTH, HEIGHT), BG)
    draw = ImageDraw.Draw(scene_image)
    draw_fn(draw, local_t, duration)
    frame = Image.blend(backdrop, scene_image, scene_fade(local_t, duration))
    draw_progress(ImageDraw.Draw(frame), t / TOTAL_SECONDS)
    return frame


def save_stills(times: list[float], directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for t in times:
        clamped_t = clamp(t, 0.0, TOTAL_SECONDS - 1.0 / FPS)
        frame = render_frame(clamped_t)
        target = directory / f"frame_{clamped_t:06.2f}s.png"
        frame.save(target)
        print(f"saved {target}")


def render_video(output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    print(
        f"Rendering {TOTAL_FRAMES} frames ({TOTAL_SECONDS:.1f}s at {FPS} fps) "
        f"to {output}",
        flush=True,
    )
    writer = imageio_ffmpeg.write_frames(
        str(output),
        size=(WIDTH, HEIGHT),
        fps=FPS,
        codec="libx264",
        pix_fmt_in="rgb24",
        pix_fmt_out="yuv420p",
        quality=None,
        macro_block_size=1,
        ffmpeg_log_level="warning",
        output_params=[
            "-preset",
            "medium",
            "-crf",
            "18",
            "-movflags",
            "+faststart",
        ],
    )
    writer.send(None)
    try:
        for frame_index in range(TOTAL_FRAMES):
            t = frame_index / FPS
            frame = render_frame(t)
            writer.send(frame.tobytes())
            if frame_index % 60 == 0 or frame_index == TOTAL_FRAMES - 1:
                elapsed = time.time() - started
                pct = (frame_index + 1) / TOTAL_FRAMES * 100.0
                print(
                    f"  {frame_index + 1:4d}/{TOTAL_FRAMES} "
                    f"({pct:5.1f}%)  {elapsed:6.1f}s elapsed",
                    flush=True,
                )
    finally:
        writer.close()
    elapsed = time.time() - started
    print(f"Done in {elapsed:.1f}s: {output}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render the matrix multiplication explainer.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Output MP4 path.")
    parser.add_argument(
        "--times",
        default=None,
        help="Comma-separated times in seconds. Saves PNG stills instead of the video.",
    )
    parser.add_argument(
        "--still-dir",
        type=Path,
        default=HERE / "preview",
        help="Directory for --times stills.",
    )
    args = parser.parse_args(argv)

    if args.times is not None:
        try:
            times = [float(part.strip()) for part in args.times.split(",") if part.strip()]
        except ValueError as exc:
            parser.error(f"--times needs comma-separated numbers: {exc}")
        if not times:
            parser.error("--times received an empty list")
        save_stills(times, args.still_dir)
        return 0

    render_video(args.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())

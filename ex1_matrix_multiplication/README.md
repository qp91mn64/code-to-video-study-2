# 矩阵乘法演示视频

用 Python 逐帧绘制、再由 FFmpeg 编码的无声演示视频。成片为 `matrix_multiplication.mp4`：1920×1080、30fps、H.264、86.5 秒，包含 2595 帧。所有文字都在画面里，没有旁白或配乐。

## 内容与时间线

| 时间 | 内容 |
| --- | --- |
| 00:00–00:04.5 | 开场：`C = AB` |
| 00:04.5–00:17.0 | 定义：`A(m×n) B(n×p) = C(m×p)`，内侧维度相同才能相乘，结果取外侧两维 |
| 00:17.0–00:36.2 | 怎么算：`2×3` 乘 `3×2` 的四格计算，高亮 A 的行和 B 的列 |
| 00:36.2–00:55.7 | 基本性质：结合律、双边分配律、单位矩阵，以及交换律反例 |
| 00:55.7–01:21.2 | 与向量的关系：列向量的线性组合、AB 的列、变换的复合 |
| 01:21.2–01:26.5 | 收尾：左边取行，右边取列；对应相乘，再相加 |

画面总览见 [tests/contact_sheet.png](tests/contact_sheet.png)。

## 运行

需要 Python 3.10 及以上。脚本在 Windows 上使用系统自带的微软雅黑和 Cambria 字体；换到其他系统时，改 `video_kit.py` 里的 `_FONT_FILES` 即可。FFmpeg 由 `imageio-ffmpeg` 提供，不需要另装。

```powershell
cd ex1_matrix_multiplication
python -m pip install -r requirements.txt
python make_video.py
```

成片写到 `matrix_multiplication.mp4`。开发时可以只导出若干静帧：

```powershell
python make_video.py --times 10,21,35,51,72,84
```

静帧写到 `preview/`。自检成片：

```powershell
python tests/verify_video.py
```

自检会重算示例矩阵和反例，检查成片的分辨率、帧率、编码、帧数与时长，并从 MP4 抽帧生成 `tests/contact_sheet.png`，同时写出带时间戳的校验记录。

## 源码

- `make_video.py`：入口；场景时间线、转场、进度条、逐帧渲染和编码。
- `scenes.py`：六个场景的绘制函数及各自的时间参数；视频里的数字和文字都在这里。
- `video_kit.py`：字体、缓动、富文本、矩阵等绘制工具。
- `requirements.txt`：`Pillow` 与 `imageio-ffmpeg`。
- `tests/verify_video.py`：数学内容和成片参数的自动校验。

改时长时，改 `scenes.py` 顶部的 `*_DURATION` 常量；改具体节奏时，改 `_CELL_STARTS`、`_CELL_DURATIONS`、`_VEC_STARTS` 等参数。若改动了示例数字，要同时更新画面公式和 `tests/verify_video.py` 的校验。

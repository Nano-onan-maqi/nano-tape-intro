---
name: nano-pixel-cursor
description: 把《HappyWan》里的立体像素箭头、白瓷食指和同点翻转动作加到图片、录屏或视频里。用于点按、框选、拉环回弹、拖动、导出带透明通道的指针视频和交付可编辑的 Blender 指针。用户指定《真实感》的银边平滑指针时保留其原有样式。
---

# Nano 像素指针

用户只要素材时，给 [箭头](assets/arrow.png)、[白瓷手](assets/point.png) 或 [Blender 模型](assets/pixel-cursor.blend)。两张透明 PNG 为 832 × 832，共用热点 (320, 104)。需要动画时按下述方式输出。

## 先定接触点，再定手势

1. 查原始图片或录屏的尺寸、帧率、旧鼠标、按钮位置和操作时间。已有鼠标先找净画。找不到时说明叠加会出现双指针，可以先出独立透明层。不要改写源文件。
2. 照 [示例轨迹](assets/demo.json) 在工作目录写 JSON。用跟拍前的画面坐标，原点在左上。每键时间为秒，x、y 分别除以画面宽和高。光标自身围绕同一热点旋转。移动用 `arrow`，食指到达目标前翻到 `point`。到位后按下，`press` 从 0 到 1 再回 0。拖动时持续按住，松开再离场。
3. 框选参考 [独立框选](assets/select.json)。复用片中动作可选 [拉环](assets/pull.json)、[选片台](assets/contact-sheet.json)、[推带](assets/insert.json)。它们保留原构图的运动，换画面要重新对齐目标。已有同版录像带片头时，不要重复覆盖它自带的手。
4. 录屏合成用 `-i`，要交给剪辑软件叠加时用 `--alpha`。透明层保留热点、手势、阴影和可选框选。镜头跟拍与局部挤压需要底图。普通截图上的物体不会自动跟手移动，移动物体需要独立图层或已录好的动作。

## 本地执行

将 S 设为这个 SKILL.md 所在的目录。需要 FFmpeg、ffprobe 及 uv，已有 Python 3.10+、NumPy、OpenCV 时可用对应解释器替代 `uv run --script`。

```sh
S="${CODEX_HOME:-$HOME/.codex}/skills/nano-pixel-cursor"
uv run --script "$S/scripts/render.py" -o 指针演示.mp4
uv run --script "$S/scripts/render.py" -i 录屏.mp4 -t 轨迹.json -o 带指针.mp4
uv run --script "$S/scripts/render.py" --alpha 1920x1080 --fps 30 -t "$S/assets/select.json" -o 框选.mov
```

需要手写轨迹、调强度、保护字幕、接入 Python 或修改模型时，读 [参数与动作](references/usage.md)。

## 核对结果

读回导出文件，核对时长、帧数和音轨。看翻转中间帧、按下、回弹、拖动末帧、出画五处。点按时指尖落在同一处，框选起点不漂。透明视频再检查 alpha 和在浅色底上的实际叠加效果。交付可播放文件、使用过的轨迹和必要的限制说明。

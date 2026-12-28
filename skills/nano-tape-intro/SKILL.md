---
name: nano-tape-intro
description: 为本地视频或图片制作《HappyWan》式三维录像带片头。适用于用像素手框选变字、拉环滑脱后再拉、转盒弹出片名、推带入机，最后从圆形放映窗连续进入正片。可换三处文字、接正片、输出 12.4 秒小样或含片头的全片。只需要鼠标透明层、点按或拖动时使用 nano-pixel-cursor。
---

# Nano 录像带片头

保持这一镜的机位、物理动作和两次拉环节奏。用户提供的文字逐字照用，包含大小写和标点。默认只写到用户的工作目录，源片保持原样。

1. 定好 `before`（纸面起始词）、`after`（框选后短词）、`title`（盒后片名）和接入素材。缺少输入时可用内置演示做小样，说明用了示例。要原版字样时选 [HappyWan](assets/happywan.json)，仍需另给正片。把最终参数和相对素材路径写在项目的 JSON 文件里。
2. 用 ffprobe 检查画幅、时长、声音和色彩。模板固定 16∶9、30 fps。正片从 F236 进入窗口，F274 满画幅，期间持续前进。正片从指定入点到尾部都要保留时用 `--full`。只做 12.4 秒片头时去掉这个参数。对竖屏或重要内容靠边的素材，先试 `--fit contain` 或调整裁切重心。
3. 在 F0、F60、F155、F250 先出图看字、遮挡和构图。检查字形完整、标题可读、画面没有截掉关键信息。做小样可加 `--height 540`。确认构图后输出 1080p。
4. 读回成片，核对帧数、声音与时长。抽查 F43 框选、F80 滑脱、F98 再抓、F155 标题、F215 入机和 F235–236、F273–274 两处衔接，正片只能起播一次。遇到短素材要说明定格的时长。交付成片、配置文件和实际使用的入点，指出是否保留正片音轨及轻弹版音效。

## 运行

S 指向本文件所在目录。需要含 libx264 的 FFmpeg、ffprobe 和 uv。已有 Python 3.10+、NumPy、OpenCV、Pillow 时可用对应的 Python 替换 `uv run --script`。普通出片无需 Blender。

```sh
S="${CODEX_HOME:-$HOME/.codex}/skills/nano-tape-intro"
uv run --script "$S/scripts/render.py" -o 片头演示.mp4
uv run --script "$S/scripts/render.py" --config 片头.json --frame 155 -o 标题试排.png
uv run --script "$S/scripts/render.py" --config 片头.json -i 正片.mp4 --full -o 含片头全片.mp4
```

默认保留指尖轻扣、框选和拉环回弹。想突出像素手时可试 `--touch-db 1 --deck-db -4`，有口播时可用 `--sfx-db -4`。用户要求只改音效时，单独用 `scripts/foley.py` 混音并复制原视频流，核对接入点。

读 [使用手册](references/usage.md) 了解预设、接口、裁切、字体、声音与剪辑时间点。机械底片、机位和遮挡已烘焙，片头本身已有像素指针。不要重复添加第二支。

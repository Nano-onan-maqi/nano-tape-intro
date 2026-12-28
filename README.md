# Nano Motion · 录像带片头与像素指针

[**▶ 在线播放片头**](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#tape)　·　[**▶ 在线播放指针**](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#pixel)　·　[透明素材演示](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#layers)　·　[原版对照](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#original)

把《HappyWan》开头的两套动作带进下一个项目。**录像带片头**保留框选变字、拉环回弹、转盒入机和推入正片的连续镜头。**像素指针**可以单独叠加到录屏、图片和视频上。

[**换字与录制轨迹**](https://nano-onan-maqi.github.io/nano-tape-intro/)　·　[**下载两个 Skill**](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-motion-skills.zip)　·　[**离线完整包**](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-motion-studio.zip)　·　[**只拿透明指针素材**](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-pixel-cursor-overlays.zip)

| 要做什么 | 下载 | 使用说明 |
| --- | --- | --- |
| 改三处字，换成自己的正片 | [nano-tape-intro.zip](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-tape-intro.zip) | [片头参数与时间点](skills/nano-tape-intro/references/usage.md) |
| 画指针轨迹，做点按、框选和拖动 | [nano-pixel-cursor.zip](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-pixel-cursor.zip) | [轨迹与透明导出](skills/nano-pixel-cursor/references/usage.md) |
| 直接拖进剪辑软件 | [四条透明 MOV、两张 PNG、Blender 模型](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-pixel-cursor-overlays.zip) | [观看透明层叠加效果](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#layers) |

**直接看视频**可点上方播放链接或下方动图。两部样片打开后静音预览，点「有声重播」从头听音效。可切换 1080p 和 720p，也能复制当前样片的链接。

需要离线预览时，下载完整包并全部解压，双击 **打开预览.html**。可看视频、试排文字、录制指针轨迹。两个 Skill 文件夹和透明素材均在里面。首次用 uv 渲染时仍需联网准备依赖，也可提前在本地安装依赖。

## 01　录像带片头

[![Nano Play 演示。像素手选中 replay，改成回放，拉出录像带并在圆窗内开播。](previews/tape.webp)](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#tape)

[有声播放](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#tape) · [换字试排](https://nano-onan-maqi.github.io/nano-tape-intro/#tape) · [下载 1080p 有声样片](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-tape-intro-preview.mp4) · [原版机械段](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#original) · [轻弹音效 WAV](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-tape-sfx.wav) · [MP3 试听](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-tape-sfx.mp3)

片头长 **12.4 秒**，横屏 1920 × 1080、30 fps。图中的 `replay → 回放 → Nano Play` 分别对应纸面起始词、框选后的短词和从盒后弹出的片名。可直接替换这三处字，或选择 [原版字样](skills/nano-tape-intro/assets/happywan.json)。预设自带字形，自定义文字使用本机字体。换电脑后要保持相同字形，请用 `--font` 指定同一款字体。

| 时间 | 画面 |
| ---: | --- |
| 0.00–2.20 秒 | 像素手入画，拖出绿色选框，纸上文字跟随框线改变 |
| 2.20–3.80 秒 | 拉环滑脱，胶片弹回，手指再次抓紧 |
| 3.80–5.27 秒 | 带盒翻转，立体片名逐字弹起 |
| 5.27–7.87 秒 | 盒盖打开，推带入机，放映窗点亮 |
| 7.87–9.13 秒 | 正片从第 236 帧开始播放，第 274 帧铺满画面 |
| 9.13 秒以后 | 延续同一条正片。默认第 372 帧结束，使用 `--full` 可保留后续内容 |

**轻弹版音效**跟着像素手的动作走。指尖落下时轻扣，框线加速时触点声变密，拉环滑脱时回弹。换上正片后，演示里的播放键和滑块声自动退出。可以[单调指尖、磁带、机芯和转场](skills/nano-tape-intro/references/usage.md#调整轻弹版音效)，也能用 `--no-sfx` 只留正片原声。拟音由 Sound 生成，并结合《HappyWan》的手势声重新混音。

**在 Codex 里**附上视频，复制这段话。

```text
用 $nano-tape-intro 做片头。纸上先写 focus，框选后变成「对焦」，带盒弹出的片名是「城市微光」。
从放映窗接入我附的视频，保留轻弹版音效和正片原声。先给我看标题帧，再输出带完整正片的 1080p 视频。
```

在预览页修改文字后，点「播放试排」。满意后导出 `nano-intro.json`，连同正片交给 Skill。网页供试排，正式出片使用本机字体和逐帧遮挡。正片接入时只起播一次。默认示例使用自制的指针演示，原版对照保留到显像管点亮，未收录原片音乐、口播或人物镜头。

## 02　立体像素指针

[![立体箭头翻成像素食指，按播放键，再拖动滑块。](previews/pixel.webp)](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#pixel)

[有声播放](https://nano-onan-maqi.github.io/nano-tape-intro/watch.html#pixel) · [在线录制轨迹](https://nano-onan-maqi.github.io/nano-tape-intro/#pixel) · [下载 1080p 60 fps 有声样片](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-pixel-cursor-preview.mp4) · [箭头 PNG](skills/nano-pixel-cursor/assets/arrow.png) · [手指 PNG](skills/nano-pixel-cursor/assets/point.png) · [可编辑模型](skills/nano-pixel-cursor/assets/pixel-cursor.blend)

箭头和手指围绕同一触点翻转，按下时指尖下压，阴影收拢。录屏合成支持镜头轻跟随、按压挤压和字幕保护。透明层保留指针、阴影和可选的框选，不改变下层画面。

1. 进入「像素指针」，选择干净截图，或直接在内置播放器上试用。截图留在浏览器中。
2. 点「录制轨迹」，在画面里移动、按下、拖动、松开。点「结束录制」后可以回放。导出 `nano-track.json`。
3. 给 Codex 同时附上轨迹和画面。指针按原图宽高的比例定位，截图和录屏应使用相同构图。录屏已有系统光标时，请先准备隐藏光标的底片，避免两个指针同时出现。

```text
用 $nano-pixel-cursor 读取我的 nano-track.json，把像素指针加到这段录屏。
保留原声和帧率，保护底部字幕。再导出一条同尺寸、带透明通道的 ProRes 4444 MOV。
```

[透明素材包](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-pixel-cursor-overlays.zip) 可直接放到素材上方轨道。包括框选 2.70 秒、两次拉环 4.20 秒、选片台六次点按 7.80 秒、推带 1.67 秒。均为 1080p、30 fps、直通 Alpha。另附的两张 832 × 832 PNG 共用触点 **(320, 104)**。原录像带片头已经包含手势，无需再叠一层。

已有 [Nano Cursor](https://github.com/Nano-onan-maqi/nano-cursor) 的平滑瓷白版本时，两款可并排安装。旧轨迹中的 `grab` 会映射到像素食指。

## 安装

**在 Codex 中安装**。下载 [双 Skill 包](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest/download/nano-motion-skills.zip) 并解压。将需要的文件夹放进 `~/.codex/skills/`，如设置了 `CODEX_HOME` 则放进其下的 `skills/`，重启 Codex。已有同名目录时先备份。安装后路径应如下。

```text
~/.codex/skills/
├── nano-tape-intro/SKILL.md
└── nano-pixel-cursor/SKILL.md
```

也可以把下面这句发给带有 Skill Installer 的 Codex。

```text
用 $skill-installer 从 Nano-onan-maqi/nano-tape-intro 安装 skills/nano-tape-intro 和 skills/nano-pixel-cursor。
```

**本机渲染**需要 FFmpeg 与 ffprobe 可直接运行。H.264 使用 libx264，透明导出使用 prores_ks。推荐用 uv，首次调用会准备脚本声明的依赖。已有 Python 3.10+、NumPy、OpenCV、Pillow 时，也可以把 `uv run --script` 换成相应的 Python 解释器。只有修改三维指针模型才需要 Blender。

## 不安装 Skill，直接在终端出片

以下命令在完整仓库的根目录执行。前两条无需提供素材。

```sh
uv run --script skills/nano-tape-intro/scripts/render.py -o 片头预览.mp4
uv run --script skills/nano-pixel-cursor/scripts/render.py -o 指针预览.mp4
```

把网页导出的 JSON 和素材放到当前目录。第一条仅输出片名试排图，第二条接入整段正片，最后两条分别合成录屏和导出透明层。

```sh
uv run --script skills/nano-tape-intro/scripts/render.py --config nano-intro.json --frame 155 -o 片名试排.png
uv run --script skills/nano-tape-intro/scripts/render.py --config nano-intro.json -i 正片.mp4 --full -o 含片头全片.mp4
uv run --script skills/nano-pixel-cursor/scripts/render.py -t nano-track.json -i 录屏.mp4 --safe -o 带指针录屏.mp4
uv run --script skills/nano-pixel-cursor/scripts/render.py -t nano-track.json --alpha 1920x1080 --fps 30 -o 透明指针.mov
```

录屏请用恒定帧率、方形像素的 SDR 视频。素材为竖版时，片头可用 `--fit contain` 保留完整画面，指针可按源片的横竖尺寸合成。固定机械动作和机位已渲染在片头底片内，指针模型可单独编辑。

[完整版本和校验值](https://github.com/Nano-onan-maqi/nano-tape-intro/releases/latest) · [片头脚本](skills/nano-tape-intro/scripts/render.py) · [指针脚本](skills/nano-pixel-cursor/scripts/render.py)

维护模板时，可从仓库根目录运行 `uv run --script tests/smoke.py`。测试会在临时目录核对指尖位置、透明通道、预设字样、正片连续性与声音入点。

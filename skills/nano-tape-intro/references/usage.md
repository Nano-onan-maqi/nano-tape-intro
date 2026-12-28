# 从三处字到一条片头

从本 Skill 根目录执行以下命令。先在终端确认 `ffmpeg -version` 与 `ffprobe -version` 可用。用 uv 运行时，首次会准备脚本声明的 Python 包。素材的解码、投影、排字、混音和编码在本机完成。

## 第一次试用

```sh
uv run --script scripts/render.py -o 录像带样片.mp4
```

会得到 1920 × 1080、30 fps、372 帧的 H.264 视频。纸上先是 **replay**，框选后出现 **回放**，转盒时 **Nano Play** 从后面弹出，最后进入随包附的像素指针演示。默认启用轻弹版音效。模板可独立运行。

| 预设 | 纸面起始词 | 框选后 | 弹出片名 |
| --- | --- | --- | --- |
| [replay](../assets/replay.json) | replay | 回放 | Nano Play |
| [happywan](../assets/happywan.json) | render | 渲染 | HappyWan |
| [focus](../assets/focus.json) | focus | 对焦 | NanoTape |
| [play](../assets/play.json) | play | 播放 | Nano |
| [create](../assets/create.json) | create | 创作 | 新片上映 |

每列的内置字样都可以单独复用，已附排版图形，机器上没有相应字体时也能出片。预设只约定画面里的字，想更换正片请提供素材。

## 直接选片名和正片

```sh
uv run --script scripts/render.py -i "我的影片.mp4" --before create --after 创作 --title "新片上映" --full -o 含片头全片.mp4
uv run --script scripts/render.py -i "海报.png" --config assets/happywan.json --fit contain --mute -o 海报片头.mp4
```

需要反复调版时，把这一份保存成 `片头.json`，放在 `预告.mp4` 旁边。

```json
{
  "input": "预告.mp4",
  "before": "focus",
  "after": "对焦",
  "title": "城市微光",
  "start": 1.5,
  "fit": "cover",
  "focus_x": 0.60,
  "focus_y": 0.5,
  "height": 1080,
  "sfx": true,
  "source_audio": true,
  "full": true
}
```

```sh
uv run --script scripts/render.py --config 片头.json --frame 155 -o 片名试排.png
uv run --script scripts/render.py --config 片头.json --frame 250 -o 放映窗试排.png
uv run --script scripts/render.py --config 片头.json --height 540 --no-full -o 小样.mp4
uv run --script scripts/render.py --config 片头.json -o 城市微光.mp4
```

配置里的 `input`、`font` 相对 JSON 所在目录解析，命令行里的路径相对当前工作目录解析。命令行参数优先。网页下载的配置只有文字和选项，可另用 `-i` 指向本机正片。

## 剪辑对齐

| 画面 | 从零计的帧号 | 位置 |
| --- | ---: | ---: |
| 纸面起始词 | 0 | 0.000 秒 |
| 指针框选中 | 43 | 1.433 秒 |
| 第一次拉环 | 66 | 2.200 秒 |
| 滑脱回弹 | 80 | 2.667 秒 |
| 再抓、拉开 | 98 | 3.267 秒 |
| 盒后标题 | 155 | 5.167 秒 |
| 机芯咬合 | 215 | 7.167 秒 |
| 正片第一帧进入显像管 | 236 | 7.867 秒 |
| 满画幅，正在播放正片 F38 | 274 | 9.133 秒 |
| 默认片头出点，不包含这一帧 | 372 | 12.400 秒 |

- **只输出默认片头**时使用正片的前 136 帧（约 4.533 秒），素材不足时定格到 12.4 秒，音频不足部分补静音。接下去剪正片时应从转换为 30 fps 后的 F136 开始。
- **要保留正片全长**时使用 `--full`。正片以 30 fps 连续播放，前面加 236 帧。例如 10 秒素材从第 1.5 秒起播，成片长约 16.367 秒。短到无法推满画幅的素材，会定格到至少显示一帧全屏。单图只使用默认时长，不接受 `--full` 和非零 `--start`。
- **做单帧预览**时使用 `--frame 0` 到 `--frame 371`，输出 PNG。F0、F60、F155 分别检查三处字，F250 检查显像管，F274 检查全屏。看连续动作时建议先渲 540p 小样。

## 调整轻弹版音效

听前两秒的三个动作。F26 指尖落下，F30–52 选框随手指加速，右下角收住时轻扣一下。F80 拉环滑脱后有一次短回弹。机芯放在后面，给手势留出空间。

| 参数 | 对应声音 |
| --- | --- |
| `--touch-db` | 指尖、框选、文字弹出等触点 |
| `--tape-db` | 拉环、带盒、卷轴 |
| `--deck-db` | 进带、卡扣和显像管 |
| `--motion-db` | 掠过、翻转和空间过渡 |
| `--sfx-db` | 整体音效，包括自带播放器的互动声。正片原声保持原电平 |

每项默认 0 dB，范围 −60 至 +12 dB。增益过高时按比例降低整个音效混音，避免削波。配置文件用 `touch_db`、`tape_db`、`deck_db`、`motion_db` 和 `sfx_db`。下面第一条让手指更靠前，第二条只导出片头音效，第三条带上演示里的播放键和滑块。

```sh
uv run --script scripts/render.py -i 正片.mp4 --touch-db 1 --deck-db -4 --full -o 轻弹版.mp4
uv run --script scripts/foley.py -o 片头.wav
uv run --script scripts/foley.py --with-demo -o 演示.wav
```

独立音效为 48 kHz 双声道 PCM WAV。从 F0 铺到 F236 前，正好 377600 个采样点。换入自己的片子后，从 F236 起保留输入素材的声音，自动移除播放器示范声。可把 `assets/foley/` 里的前四组分轨单独拖进剪辑软件，起点都对齐 F0。`player.wav` 只配合随包演示使用，起点是 F236。独立输出会给片尾加 10 毫秒淡出。

音效使用 Sound 生成的拟音与《HappyWan》原项目的手势声重新剪辑、叠加和混音。未包含原片音乐、口播或商业音效库源文件。

## 参数速查

| 选项 | 用法 |
| --- | --- |
| `-i`、`--input` | 本地横屏或竖屏 SDR 视频，或一张 PNG、JPEG、WebP、BMP、TIFF。输出固定为横屏。HDR 请先转为 SDR |
| `--before`、`--after`、`--title` | 每项限单行 1–32 字符。建议起始词 4–8 个英文字母，框选 2–4 个汉字，片名 2–6 个汉字或 4–12 个英文字母。长字串等比缩小 |
| `--font`、`--font-index` | 自定义字样会尝试系统字体。可用一个包含三处字形的 TTF、OTF 或 TTC 覆盖全部排版。TTC 字面索引从 0 开始。跨电脑复用自定义字样时请指定同一份字体和字面索引，避免自动匹配到不同的字形。使用具备相应用途许可的字体。排字按单字投影，推荐中英文，不适合需要复杂连写的字形 |
| `--height` | 540、720、1080，默认 1080。输出分别为 960 × 540、1280 × 720、1920 × 1080 |
| `--fit cover` | 默认铺满，超出部分裁掉。`--focus-x 0` 保左，1 保右。`--focus-y 0` 保上，1 保下。两者默认 0.5 |
| `--fit contain` | 完整保留画面，空余位置为深色。`--focus-x` 和 `--focus-y` 控制画面在留白区内的对齐 |
| `--start` | 从源视频第一帧开始计算的秒数，默认 0。输出从指定入点接入画面和声音 |
| `--no-sfx` | 关闭全部模板音效，保留正片原声 |
| `--no-source-audio` | 关正片声音。默认取首条音轨，从 F236 接入，混成 48 kHz 双声道 AAC。没有为项目添加配乐 |
| `--mute` | 视频完全静音，无音轨。需要单独混音时可以使用 |
| `--replace` | 允许覆盖同名输出。默认拒绝覆盖，输入文件和内置素材始终受保护 |

## 可改到哪里

`stage.mp4` 为重新渲染的无字机械场景，`occlusion.mp4` 处理像素手、拉环与盒盖的前后关系。`motion.json` 记录纸面、标题、显像管的逐帧投影。脚本使用它们叠字、做立体侧边和投放画面。文字、正片、入点、构图和声音都能换。动作时长、物件材质、标签装饰和机位已经固定，未附原片工程、原片音乐或人物镜头。

# 像素指针使用手册

**最省事的方式**是把 [箭头](../assets/arrow.png) 或 [指尖](../assets/point.png) 拖进剪辑软件，将锚点设在 832 × 832 画布的 (320, 104)。缩放、转动时，指尖仍落在按钮上。已做好的四条透明 MOV 可在仓库 Releases 里单独下载。

内置播放器示例带有手指翻转、按钮和滑块的轻弹音效，可用 `--mute` 关闭。传入自己的截图、录屏或其他轨迹后，演示音效自动退出，录屏默认保留原声。透明 MOV 默认无声。

## 从动作用途选预设

| 轨迹 | 时长 | 复用方式 |
| --- | ---: | --- |
| [demo.json](../assets/demo.json) | 4.53 秒 | 无需素材。按下播放器左键，再把滑块从左拖到右 |
| [select.json](../assets/select.json) | 2.70 秒 | 从画面 30%、32% 框到 70%、67%。松手后稍作停留 |
| [pull.json](../assets/pull.json) | 4.20 秒 | 开头 F0–125 的手势。两次用力之间有滑脱和回弹，适合给拉环、拉杆对位 |
| [contact-sheet.json](../assets/contact-sheet.json) | 7.80 秒 | 选片台六次接触在 F52、89、123、146、166、202，第一帧是镜头内 F0 |
| [insert.json](../assets/insert.json) | 1.67 秒 | 开头 F174–223 的推带动作。与原版对齐时放在整片 5.80 秒处 |

后三条从原始 3D 场景逐帧投影，保留热点、方向、比例和时间，使用统一的指针材质重新合成。原镜头的物件、照明和机位不在透明层内。把透明层放在对应按钮或道具的上方。如果要求手经过其他物件背后，需为前景准备遮罩。

## 用时间和位置写轨迹

先在没有跟拍的原图上读取坐标。例如 1920 × 1080 屏幕上，按钮中心为 (1440, 432)，则 x = 0.75，y = 0.40。把以下内容保存为 `轨迹.json`，动画会在 0.80 秒按下。

```json
{
  "duration": 2.0, "fps": 30, "size": 1, "turn": 0.16,
  "follow": 0, "squeeze": 0.8, "shadow": 0.9, "safe": true,
  "keys": [
    {"t": 0, "x": 0.18, "y": 0.65, "shape": "arrow", "angle": -18},
    {"t": 0.65, "x": 0.75, "y": 0.40, "shape": "point", "angle": 8},
    {"t": 0.72, "press": 0},
    {"t": 0.80, "press": 1},
    {"t": 0.89, "press": 1},
    {"t": 1.03, "press": 0},
    {"t": 1.31, "shape": "arrow", "angle": -18},
    {"t": 1.88, "x": 1.12, "y": 0.72, "opacity": 0}
  ]
}
```

- 时间从片段起点按秒计算，必须严格递增。首键写 `t,x,y`，后键没写的值沿用前值。首键前隐藏，末键后保持至 `duration`，出点不含尾帧。
- `shape` 为 `arrow` 或 `point`。到达目标键时翻转完成。`turn` 是翻转秒数，范围 0–1，默认约 0.167。旧版 Nano Cursor 的 `grab` 键会映射为像素食指，`press` 仍按旧轨迹执行。
- `angle` 顺时针为正，单位是度。`press`、`opacity` 范围 0–1。每键 `scale` 为 0.05–5。进入该键的 `ease` 可选 `smooth`、`linear`、`hold`。逐帧坐标推荐 `linear`。
- 需要绿色选框时，在顶层添加 `"select": [0.65, 1.72, 2.45]`，三项依次是按下、松开和消失。起点取按下时的热点，对角点跟随指尖至松开。这个选框只负责图形显示。原片里的文字切换由录像带片头 Skill 完成。
- 对已有轨迹，只需换目标位置。若要整体偏移，给每个 x、y 加相同偏移。若要延后触发，给所有 `t`、`duration` 和 `select` 时间加上相同的秒数。

## 渲染

下列命令从本 Skill 目录执行。首次运行 uv 会准备脚本声明的依赖。已有这些 Python 包时也可直接运行 `python3 scripts/render.py`。

```sh
uv run --script scripts/render.py -i 截图.png -t 轨迹.json -o 演示.mp4 --fps 60
uv run --script scripts/render.py -i 录屏.mp4 -t 轨迹.json -o 合成.mp4 --safe --follow 0.65
uv run --script scripts/render.py --alpha 1080x1920 --fps 30 -t 轨迹.json -o 竖版指针.mov
```

| 参数 | 可选值 | 作用 |
| --- | --- | --- |
| `--size` | 0.1–4 | 全局大小，默认 1。短边为 720 时，透明画布边长约 166 像素 |
| `--follow` | 0–2 | 0 固定机位，1 轻微滞后跟随。已运镜的素材可设为 0 |
| `--squeeze` | 0–2 | 触点下方画面局部挤压，每帧从干净底图重新计算 |
| `--shadow` | 0–2 | 控制随按压收拢的阴影，0 可关 |
| `--turn` | 0–1 秒 | 0 立即切换，默认经同一转轴翻面 |
| `--safe` | 开启 | 底部 29% 逐渐减弱跟拍和挤压，底部 15% 固定。指针仍能经过 |
| `--mute` | 开启 | 去掉源视频或内置演示的声音。默认优先复制音轨，其余转 AAC |
| `--replace` | 开启 | 允许覆盖指定输出。默认拒绝覆盖 |

PNG、JPEG、WebP 等单图以轨迹时长出片。视频请用恒定帧率、方形像素、SDR 画面，输出保留视频帧率和全长，奇数边补一像素。H.264 需 FFmpeg 的 libx264。透明 MOV 需 prores_ks，采用 ProRes 4444，使用偶数宽高，以轨迹时长导出。导入时按直通 Alpha 解读。

## 模型与代码

[打开 Blender 工程](../assets/pixel-cursor.blend)，第 1 帧是箭头，第 9 帧转至侧面，第 17 帧为手。移动 `HOTSPOT • animate me` 控制接触点。改动后另存为新文件。场景中的白色瓷砖、石墨边和背壳是独立网格。

[建模脚本](../scripts/build_cursor.py) 可从零生成模型和 17 个角度的透明图。常规合成无需 Blender。以下命令使用已加入 PATH 的 Blender 5.x，测试版本为 5.2.2。若只要工程，在命令末尾加 `--no-render`。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P scripts/build_cursor.py -- ./new-cursor
```

接入 Python 时间线时，将 `scripts` 加入模块路径，实例化 `from pixel_cursor import Cursor` 和 `rig = Cursor(spec)`。在时间 t 秒调用 `rig.render(clean_bgr, t)` 得到合成画面，或用 `rig.overlay(width, height, t)` 取直通 BGRA 透明层。跟随惯性按固定 60 Hz 采样，逐帧跳看不会改变轨迹。

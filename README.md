# 太空电梯 · astra6.3 体验作品

**电影暂停了，镜头还能动吗？** 在第 8 秒按下 `Tab`，从 07 号舱底飞到舱顶。右下角的电影原片仍停在同一帧。

[**在线接管镜头**](https://baobao1996121.github.io/cinema-takeover/)　·　[离线 HTML](https://github.com/BaoBao1996121/cinema-takeover/releases/latest/download/space-elevator.html)　·　[宣传片与体验包](https://github.com/BaoBao1996121/cinema-takeover/releases/latest)

[![主画面俯看 07 号舱，右下角原片保留同一时刻的仰视角度。点击进入互动体验。](docs/preview.jpg)](https://baobao1996121.github.io/cinema-takeover/)

*Space Elevator · A browser-based WebGL 2 experiment. Take control of the camera while the story keeps playing. The inset shows the corresponding film frame. This is an unofficial project inspired by The Wandering Earth II.*

## 试两次接管

在桌面版 Chrome 或 Edge 中打开，选择「播放原声预告」。首访会分批加载约 51 MB 的素材。建议开启浏览器硬件加速。

- **第 8 秒**　按 `Tab`，按住右键拖动，看看电梯的另一面。按空格让它继续升空。
- **第 22 秒**　按 `T` 重新播放预告，等到舱内对话时再按 `Tab`。走到乘客旁边，听他们把话说完。再按一次 `Tab`，回到电影当前的机位。

| 操作 | 键鼠 |
| --- | --- |
| 接管镜头或回到电影机位 | `Tab` |
| 暂停、继续 | 空格 |
| 移动、升降、加速 | `WASD`、`E / Q`、按住 `Shift` |
| 看向四周、绕主体旋转 | 左键拖动、右键拖动 |
| 切换跟随或定点观察 | `G` |
| 原片小窗 | `V` 开关，拖标题栏移动，滚轮等比缩放 |
| 声音、全屏、操作说明 | `M`、`F`、`?` |

触屏可点「点此接管」，单指转头，双指环绕。体验限于各镜头的重建空间，切镜时随剧情换场。你可以换机位，剧情沿原有时间线推进。

## 它是怎么工作的

主画面由 WebGL 2 实时绘制。小窗独立解码电影原片。两边共用同一个源帧号，暂停、拖进度条或接手时都按这个帧号取图。40 秒预告包含两段停住剧情的运镜，接手后的剧情主线共 12 个镜头、846 帧、35.25 秒。镜头之外的结构、人物表情与光照含推断补全。

- [运镜](src/route.js) 和 [接管逻辑](src/showcase.js) 控制观察位置与剧情时间。
- [原片解码](src/reel.js) 和 [小窗控制](src/monitor.js) 负责预读、同步、移动和缩放。
- [资源清单](src/edition.json) 记录素材指纹、镜头和帧映射。[着色器](src/shaders) 分别处理升空、港区和机舱。
- [制作代码](workshop/) 包含镜头标定、角色表演、材质和宣传片制作脚本，可从[制作路线](workshop/README.md)开始阅读。
- [可部署站点](docs/) 包含相对路径资源。素材加载后校验 SHA-256，缓存可用时按站点路径复用。

## 本地运行与构建

克隆仓库后，在根目录运行以下命令，用浏览器打开 [本地体验](http://127.0.0.1:8765/)。静态站点已包含可运行版本。

```sh
python -m http.server 8765 --bind 127.0.0.1 --directory docs
```

修改 `src/` 后，用 Python 3.10 或以上版本重建。构建只使用标准库。输出为 `docs/` 站点和可直接双击的 `build/space-elevator.html`。

```sh
python tools/build.py --standalone
python tools/build.py --standalone --check
```

可选的浏览器回归测试需要本机 Chrome、NumPy 和 Python Playwright。它会在断网浏览器上下文中运行预告、核对 1,920 个运镜时间点，测试接管、原声切换、原片小窗和触屏交互。

```sh
python -m pip install numpy playwright
python tests/interactive.py chrome
```

运行 `python tests/site.py` 还可以用 Edge 测试分包下载、断网刷新、预告接手和继续播放。

## 许可与来源

原创程序和着色器采用 [MIT 许可](LICENSE)。本项目是《流浪地球2》的非官方互动技术演示。电影画面、原声、角色、宣传片以及模型和纹理等素材不在代码许可范围内。使用这些素材需另行核实相应权利。有关基础人脸拓扑的来源和变更见[素材说明](docs/NOTICE.txt)与 [MediaPipe 许可](docs/LICENSE-MediaPipe.txt)。

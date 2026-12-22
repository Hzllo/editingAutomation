---
name: parcel-motion
description: 在本项目用本机 HyperFrames CLI 和 GSAP 制作、复跑或核验竖屏物流口播动画。适用于有原片、逐帧切片表、定稿声音和 SRT 的本地合成。
---

# 本地物流动画

在工作区显式引用 `视频制作自动化/animation/.agents/skills/parcel-motion/SKILL.md`。以本文件上三级目录 `视频制作自动化/animation` 为命令目录。仅在该目录下写文件，无需安装全局技能。

```sh
sh render.sh
```

该命令会更新本试验 v03 的帧、成片、字幕和核验文件。保留旧交付时先在试验目录另建版本，修改输出路径。单独复核现有 v03 用 `sh local.sh python3 verify.py`。依赖缺失时才运行 `sh local.sh npm ci --ignore-scripts --no-audit --no-fund`，使用锁文件。正常渲染不用联网。

- [环境](../../../local.sh) 只对子进程设置 HOME、临时目录、缓存、PATH 和浏览器路径。使用本机 Node、Chrome、Python 3.9 的 Pillow、系统苹方 SC 和项目 ffmpeg/ffprobe。换机先核对 Python 包路径、字体和硬件编码支持。
- [画面入口](../../../scene/index.html) 引用本地 GSAP。只把绘图脚本交给 HyperFrames。原片和音轨由本地 FFmpeg 读取。按 `sh local.sh hyperframes render scene --format png-sequence --fps 29 -w 3 -o .tmp/frames --no-browser-gpu` 生成透明帧，第一张对应输出帧 0。
- [原创素材](../../../scene/art.js) 中的 box、truck、depot、landscape 可在本项目复用。坐标单位为像素，车辆参数 d 为轮子滚动距离。[分镜](../../../scene/story.js) 按秒设置 GSAP 时钟、缓动和转场。改变秒数要同时更新画中画窗口。示例中的 UPS 解释仅适用美国站，保留假设和长途件限定，条码仅为装饰。
- [合成](../../../compose.py) 从原片按含入不含出帧号取画面，按同一版 MP4 复制 AAC。只在最后叠一层字幕，审片目录仅放 MP4，SRT 留上一级。真人和音轨仅限本期本地审片。修订时不要用烧录片做画中画。
- 换节目时先按新原片、切片表、已确认音轨以及 SRT 对齐帧率、起点、片长、切点和各场景，更新 HTML 和 JS 的时长、合成及核验中的固定断言。本例字幕解析针对一分钟内的时间码，长片需改为完整时分秒解析。
- [核验](../../../verify.py) 检查解码、帧时间戳、音频包与字幕，再看 `核验/分镜.jpg` 和 `核验/剪点.jpg` 的面部、交接问号、扫描时机和字幕避让。验证失败时检查 `核验/render.log` 和命令报错，修复后重跑。不要启动常驻服务、上传或自动发布。
- 撤销前退出本次渲染，仅移走 `视频制作自动化/animation` 整个目录，含隐藏项。原片、前版节目和资产库均在外部，保留原状。

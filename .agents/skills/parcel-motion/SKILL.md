---
name: parcel-motion
description: 使用 HyperFrames 和 GSAP 制作、复跑或核验本地 Canvas 动画素材，适用于已确定时间轴、声音和字幕的节目工程。
---

# Canvas 动画

这是仓库级动画技能。动画源码位于 `视频制作自动化/animation`，运行前执行：

```sh
视频制作自动化/setup-local.sh simple-init
```

动画依赖、缓存和样例输出统一位于外部资产库的 `资产库/.local/animation`，不会安装到系统 Node 或仓库目录：

```sh
sh 视频制作自动化/animation/render.sh
```

渲染入口会调用项目级 HyperFrames CLI 和 GSAP，生成帧、合成视频并执行验证。新节目应复制动画源码到本期节目工程，按制作单中的画幅、帧率、时间轴、输入文件和输出位置更新参数，不修改仓库样例来承载节目交付。

常用源码位置：

- `animation/scene/index.html` 画布入口和 composition 元数据
- `animation/scene/*.js` 绘图函数和时间轴
- `animation/compose.py` 帧、视频、字幕和音频合成
- `animation/verify.py` 解码、时间戳、字幕和关键帧验证

实际节目交付、原片、音频和审片记录放在仓库外的 `节目/<节目名称>`。不要把生产素材、渲染缓存或节目专用内容提交到仓库。

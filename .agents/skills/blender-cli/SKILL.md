---
name: blender-cli
description: 使用项目外部资产库中的 Blender CLI 制作和渲染需要 3D 场景、灯光、粒子、物理动画或空间镜头的视频素材。真实网页点击录制和普通 UI 动画不使用 Blender。
---

# Blender CLI

使用 `资产库/.local/blender`，不要调用系统 Blender。运行前确认已经执行 `视频制作自动化/setup-local.sh full-workspace`。

适合使用 Blender 的情况包括 3D 场景、镜头运动、灯光、粒子、物理动画和需要真实空间关系的素材。TMS 页面真实操作继续使用浏览器录制，普通 UI 动画和字幕包装继续使用 HyperFrames 或 FFmpeg。

使用后台模式和项目脚本渲染，避免打开 Blender 界面：

```sh
资产库/.local/blender --background --python 工程/render.py
```

输出至少为 2560×1440。最终交付需要 4K 时使用 3840×2160。临时文件放在本期节目工程目录，渲染完成后核对帧数、分辨率、帧率、透明通道和 FFmpeg 合成结果。

# 视频制作自动化

这是 `editingAutomation` 工作区的本地自动化仓库。节目文件位于相邻的 `../节目`，资产库位于相邻的 `../资产库`，也可分别用 `VIDEO_SHOWS_ROOT` 和 `ASSET_LIBRARY_ROOT` 覆盖。

## 目录约定

- `docs/` 保存流程和脚本说明。
- `scripts/` 保存资产检索、锁定、粗剪和音频处理脚本。
- `templates/` 保存制作单模板。
- `tests/` 保存自动化测试。
- `animation/` 保存可复用的动画工程源码，不保存渲染缓存或节目成片。
- `runtime/manifest.json` 记录工作区迁移边界。

## 首次操作

从 Git 克隆后第一条命令是 `./setup-local.sh clone-only`。它会解析 `VIDEO_WORKSPACE_ROOT`、`ASSET_LIBRARY_ROOT` 和 `VIDEO_SHOWS_ROOT`，创建空资产库/节目最小结构，按 `animation/package-lock.json` 准备 HyperFrames/GSAP，并检查 Pillow 的可用路径；它不制造任何生产资产。

接着运行 `./build.sh` 完成 clone-only 代码构建。资产接入后再运行 `./setup-local.sh full-workspace`、`./check.sh`，需要完整节目渲染时显式运行 `./animation/render.sh` 和 `./verify.sh`。

缺少资产、FFmpeg、ffprobe、whisper.cpp、模型或 Pillow 时，先看 bootstrap 输出的缺项、搜索路径和下一步命令。允许设置 `VIDEO_PYTHON_USER_SITE`、`VIDEO_PYTHONPATH` 或将 Pillow 安装到仓库内 `.python`，禁止写入用户绝对路径，禁止自动生成生产素材。

不要把原片、成片、节目锁文件或资产库清单复制进本仓库。npm 缓存、临时 HOME、渲染帧和审片输出都留在被 `.gitignore` 排除的目录中。不要上传、发布或配置远程 Git 地址。


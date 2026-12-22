# 视频制作自动化

这是 `editingAutomation` 工作区的本地自动化仓库。节目文件位于相邻的 `../节目`，资产库位于相邻的 `../资产库`，也可分别用 `VIDEO_SHOWS_ROOT` 和 `ASSET_LIBRARY_ROOT` 覆盖。

## 目录约定

- `docs/` 保存流程和脚本说明。
- `scripts/` 保存资产检索、锁定、粗剪和音频处理脚本。
- `templates/` 保存制作单模板。
- `tests/` 保存自动化测试。
- `animation/` 保存可复用的动画工程源码，不保存渲染缓存或节目成片。
- `runtime/manifest.json` 记录工作区迁移边界。

不要把原片、成片、节目锁文件或资产库清单复制进本仓库。首次运行 `setup-local.sh` 会按照 `animation/package-lock.json` 在 `animation/node_modules` 准备 HyperFrames 和 GSAP，npm 缓存、临时 HOME 和渲染帧都留在被 `.gitignore` 排除的目录中。不要上传、发布或配置远程 Git 地址。


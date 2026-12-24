# 视频制作自动化

先读 [README](README.md) 和[制作流程](docs/制作流程.md)。个人或单个 Agent 可以按顺序执行，协作时共用本期[制作单](templates/制作单模板.md)。无需配置角色、安装专属技能或读取旧会话。

续作先核对制作单、实际文件和最近验收记录。交接时写回版本、相对路径、结论、阻塞和下一步。缺少证据时标记待确认，保留原件和历史版本。

这是 `editingAutomation` 工作区的本地自动化仓库。节目文件位于相邻的 `../节目`，资产库位于相邻的 `../资产库`，也可分别用 `VIDEO_SHOWS_ROOT` 和 `ASSET_LIBRARY_ROOT` 覆盖。

## 目录约定

- `docs/` 保存流程和脚本说明。
- `scripts/` 保存资产检索、锁定、粗剪和音频处理脚本。
- `templates/` 保存制作单模板。
- `tests/` 保存自动化测试。
- `animation/` 保存可复用的动画工程源码，不保存渲染缓存或节目成片。HyperFrames、GSAP、npm 缓存、临时 HOME 和渲染中间文件统一放在外部 `资产库/.local/animation`。
- `runtime/manifest.json` 记录工作区迁移边界。

## 首次操作

从 Git 克隆后第一条命令是 `./setup-local.sh simple-init`。它会解析 `VIDEO_WORKSPACE_ROOT`、`ASSET_LIBRARY_ROOT` 和 `VIDEO_SHOWS_ROOT`，创建空资产库/节目最小结构，按 `animation/package-lock.json` 准备 HyperFrames/GSAP，并检查 Pillow 的可用路径；它不制造任何生产资产。

接着运行 `./build.sh` 完成代码构建。资产接入后运行 `./setup-local.sh full-init`、`./check.sh`。仓库检查和动画样例的适用范围见 README。审片按[验收规范](docs/审片验收规范.md)核对本期实际文件。

缺少资产、FFmpeg、ffprobe、whisper.cpp、模型、Blender 或 Pillow 时，先看 bootstrap 输出的缺项、搜索路径和下一步命令。视频脚本使用项目 `.local/.venv`，所有外部 CLI、模型和音频环境统一放在外部 `资产库/.local`，禁止写入用户 site-packages、系统工具目录或自动生成生产素材。

不要把原片、成片、节目锁文件或资产库清单复制进本仓库。npm 缓存、临时 HOME、渲染帧和审片输出都留在被 `.gitignore` 排除的目录中。不要配置远程 Git 地址。制作任务止于本地交付，外发须另按[发布规范](docs/发布规范.md)核实授权与素材权利。


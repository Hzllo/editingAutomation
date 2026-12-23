# 视频制作自动化

本地视频制作脚本和通用工程。当前 Git 仓库根目录就是 `视频制作自动化`，外部资产库和节目目录通过环境变量接入，旧的 `视频制作` 目录已移入废纸篓，不是运行时依赖或可用回滚源。

## 迁移映射

| 旧路径 | 新路径 | 处理 |
|---|---|---|
| `视频制作/制作流程.md`、`视频剪辑自动化技术与生成流程.md` | `视频制作自动化/docs/` | 复制并改为新根目录命令 |
| `视频制作/制作单模板.md` | `视频制作自动化/templates/制作单模板.md` | 复制 |
| `视频制作/资产库/catalog.py`、`资产库/脚本/口播粗剪-v01.py` | `视频制作自动化/scripts/` | 复制，路径改为环境变量或相对路径 |
| `视频制作/资产库/音频/*` | `视频制作自动化/scripts/audio/` | 复制通用处理脚本，资产库保留登记源和本地依赖 |
| `视频制作/资产库/test_catalog.py` | `视频制作自动化/tests/test_catalog.py` | 复制并更新导入路径 |
| `视频制作/动画试验` | `视频制作自动化/animation/` | 仅保留通用工程源码、锁文件和技能说明 |
| `视频制作/资产库` | `资产库/` | 复制清单、索引、素材、音频、参考、模板和本地工具 |
| `视频制作/节目` | `节目/` | 复制原片、成片、工程、清单和锁文件 |

动画试验的 v03 审片成片和记录已归档到对应节目目录。新仓库不包含渲染缓存、依赖安装目录或审片输出。

## Agent 初始化

仓库克隆后，Agent 只需先运行 clone-only bootstrap。它会解析相邻工作区根目录，创建空的 `资产库` 和 `节目` 最小目录，按 `animation/package-lock.json` 准备 Node 依赖，并搜索可用的 Pillow 路径；它不会生成清单、原片、成片或其它生产资产。

```sh
git clone <repository-url> 视频制作自动化
cd 视频制作自动化
./setup-local.sh clone-only
./build.sh
```

`build.sh` 默认是 clone-only 代码构建，只做依赖准备、Python/ shell 语法检查和不依赖生产资产的单测。缺少外部资产时它仍可完成，提示会列出搜索路径、下一步命令和 full-workspace 的入口。

接入已有资产库和节目目录时，使用环境变量，不把机器绝对路径写进脚本：

```sh
export VIDEO_WORKSPACE_ROOT="$PWD/.."
export ASSET_LIBRARY_ROOT="/path/to/asset-library"
export VIDEO_SHOWS_ROOT="/path/to/shows"
./setup-local.sh full-workspace
./check.sh
```

项目 Python 由 uv 固定在 `.local/.venv`，缓存固定在 `.local/uv-cache`。所有入口都使用该解释器，不探测或写入用户 site-packages。`setup-local.sh` 可重复运行，会执行 `uv sync` 同步 `pyproject.toml` 和 `uv.lock`。

`full-workspace` 要求资产库提供 `清单.json`、FFmpeg、ffprobe、whisper-cli 和 `ggml-small-q5_1.bin`。缺少其中任何一项会以退出码 2 结束并给出搜索路径及补齐命令，bootstrap 不会凭空创建生产资产。

完整动画渲染和节目验片属于显式操作：

```sh
./animation/render.sh
./verify.sh
```

`verify.sh` 会执行 full-workspace 构建、资产清单检查、单测、脚本语法检查和无远程 Git 检查。`.local`、`animation/node_modules`、`.python`、npm 缓存、临时 HOME、帧缓存和审片输出均被 `.gitignore` 排除，不会进入本地 Git 提交。

资产库数据库固定在 `资产库/.local/catalog.sqlite3`，登记源是 `资产库/清单.json`。资产脚本支持 `ASSET_LIBRARY_ROOT`，节目路径支持 `VIDEO_SHOWS_ROOT`，工作区支持 `VIDEO_WORKSPACE_ROOT`。编辑 Bot 调用资产检索时先运行 `./setup-local.sh clone-only`，再使用 `./.local/.venv/bin/python scripts/catalog.py find ...`。

`setup-local.sh` 只在 HyperFrames 或 GSAP 缺失时准备动画依赖，使用 `animation/.npm` 缓存和 `npm ci --ignore-scripts --no-audit --no-fund`。

迁移映射中的 `视频制作/...` 仅是历史来源记录，旧目录已移入废纸篓，克隆后的仓库不需要恢复它。


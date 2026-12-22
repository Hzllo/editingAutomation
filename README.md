# 视频制作自动化

本地视频制作脚本和通用工程。工作区根目录由 `资产库`、`节目` 和本仓库组成，旧的 `视频制作` 目录保留作迁移回滚副本。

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

## 本地命令

在工作区根目录运行以下命令。命令不联网，也不修改外部服务。

```sh
视频制作自动化/setup-local.sh  # 缺少 animation/node_modules 时按 package-lock.json 执行 npm ci
视频制作自动化/check.sh
视频制作自动化/build.sh
视频制作自动化/verify.sh
```

资产库数据库固定在 `资产库/.local/catalog.sqlite3`，登记源是 `资产库/清单.json`。资产脚本支持 `ASSET_LIBRARY_ROOT`，节目路径支持 `VIDEO_SHOWS_ROOT`，工作区支持 `VIDEO_WORKSPACE_ROOT`。

`setup-local.sh` 只在 HyperFrames 或 GSAP 缺失时准备动画依赖，使用 `animation/.npm` 缓存和 `npm ci --ignore-scripts --no-audit --no-fund`。`animation/node_modules`、npm 缓存、临时 HOME、帧缓存和审片输出均被 `.gitignore` 排除，不会进入本地 Git 提交。


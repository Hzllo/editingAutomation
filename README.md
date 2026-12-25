# 视频制作自动化

这是唯一需要克隆的 Git 仓库。先读[制作流程](docs/制作流程.md)。个人、单个 Agent 或多人协作共用同一份[制作单](templates/制作单模板.md)。进度、文件位置和验收结论都写入仓库外的节目目录。无需特定角色、客户端、插件或聊天历史。默认交付本地审片版。

## 开始与接手

- 新节目先初始化，再运行下方建单示例。用本期日期和议题替换示例名。
- 续作先打开本期制作单，核对版本、文件和上次验收记录，从未完成的步骤继续。换机器时还需接入原节目及对应版本的素材。仓库本身只包含规范、工具和样例源码，资产库和节目由初始化按当前场景在仓库外创建。

## 环境初始化

准备 Git、POSIX shell、uv 和 Node.js/npm。所有命令从本仓库根目录运行。默认使用相邻的 `../资产库` 和 `../节目`。自定义目录时，在首次初始化前显式导出三个变量，路径换成本机实际值。

```sh
export VIDEO_WORKSPACE_ROOT="$PWD/.."
export ASSET_LIBRARY_ROOT="$VIDEO_WORKSPACE_ROOT/资产库"
export VIDEO_SHOWS_ROOT="$VIDEO_WORKSPACE_ROOT/节目"
```

```sh
./setup-local.sh simple-init
./build.sh
```

两种初始化都会创建外部 `节目/`、`资产库/品牌/`、`原始素材/`、`生成素材/`、`模板/` 等目录。新库从空的 `清单.json`、`索引.md` 和 `.local/catalog.sqlite3` 开始，重复初始化保留已有登记。已有索引却缺清单时须先恢复原清单。脚本会拒绝把资产库或节目放进自动化仓库。

首次准备依赖可能需要网络。视频脚本使用仓库内 `.local/.venv`，外部 CLI、模型、F5-TTS 和动画依赖统一放在外部 `资产库/.local`。`full-init` 会下载 F5-TTS 模型、Vocos 和项目级 Blender CLI，模型不会写入用户全局缓存。动画依赖使用 `资产库/.local/animation/npm-cache` 缓存，依赖本体位于 `资产库/.local/animation/node_modules`。代码构建不需要生产素材，检查成功后仍需留意缺项提示。

F5-TTS 是默认人声合成入口，适合当前内部培训审片。参考音频、参考文本、目标文本文件和输出目录按顺序传入：

```sh
视频制作自动化/scripts/audio/f5-tts.sh \
  资产库/音频/人声预设/v01/reference-archive-v01/owner-v02.wav \
  '参考录音逐字稿' 旁白.txt 旁白输出
```

当前基础模型权重按 CC-BY-NC 使用，仅用于内部培训。

外部工具统一位于 `资产库/.local`。项目级技能统一位于 `.agents/skills/`，随仓库提交，不安装到 Agent 全局技能目录。动画依赖和缓存位于 `资产库/.local/animation`，仓库只保留 package 清单和动画源码。

## 新建制作单

```sh
show="${VIDEO_SHOWS_ROOT:-${VIDEO_WORKSPACE_ROOT:-..}/节目}/2026-01-01-示例议题"
mkdir "$show" && mkdir "$show/原片" "$show/工程" "$show/交付" && cp templates/制作单模板.md "$show/制作单.md"
```

目录已存在时停止新建，核对已有文件。各阶段的输出和返修规则见[制作流程](docs/制作流程.md)。

## 接入素材与验证

新资产按[资产管理规范](docs/资产管理规范.md)登记。续作接入原清单及登记文件。粗剪需要在 `资产库/.local/` 或 `VIDEO_LOCAL_TOOLS` 指定的目录中备齐 FFmpeg、ffprobe、whisper-cli 和 `ggml-small-q5_1.bin`。初始化不会生成这些文件。

```sh
./setup-local.sh full-init
./check.sh
```

- 初始化缺项时按提示检查搜索路径，完整模式缺项退出码为 2。资产检索和锁定见[资产管理规范](docs/资产管理规范.md)。
- `./build.sh full-init` 包含资产检查和单测。`./verify.sh` 还检查仓库结构、Git 跟踪文件和脚本路径。
- `./animation/render.sh` 只渲染[指定动画样例](docs/动画制作规范.md)。新节目使用自己的工程，按[审片验收规范](docs/审片验收规范.md)核对实际输出。仓库构建结果不能代替成片验收。

## 每期锁定与验收

建单后先按品牌、用途和画幅检索，优先复用或改参。新增可复用素材先入库，一次性素材在分镜说明原因。按[分镜和实际用料示例](docs/资产管理规范.md)准备文件，以下命令分阶段执行。

```sh
python_bin=./.local/.venv/bin/python
# 渲染前锁定已填好的分镜
"$python_bin" scripts/catalog.py lock "$show/工程/分镜-v01.json"
# 按实际加载的文件写完使用记录后，核对登记、版本和用料
"$python_bin" scripts/catalog.py audit "$show"
# 交付前复查资产，探测并完整解码同版 MP4
./check.sh program "$show"
```

验收默认读取制作单的当前版本。复查历史版本可追加 `--version v01`。验收只读，不补锁、不安装模型。人工核对品牌、字幕、声音和剪点后再填写审片结论。

## 仓库边界

只克隆并提交当前 `视频制作自动化` 目录。`setup-local.sh` 根据 `VIDEO_WORKSPACE_ROOT`、`ASSET_LIBRARY_ROOT` 和 `VIDEO_SHOWS_ROOT` 创建仓库外的资产库和节目目录。原片、成片、清单、节目工程和锁文件不属于仓库提交内容。若要续作已有节目，需要另外接入对应目录。

## 历史迁移映射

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

迁移映射中的 `视频制作/...` 仅是历史来源记录，旧目录已移入废纸篓，克隆后的仓库不需要恢复它。


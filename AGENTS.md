# 仓库协作约定

## AI 游戏开发手册

新增、修改、归类或整理《AI 游戏开发手册》时，先读取并遵循 [本地维护规则](.cursor/rules/ai-game-development-handbook.mdc)。

专题入口与篇目目录统一维护在 [docs/AI游戏开发/README.md](docs/AI游戏开发/README.md)，正文按六个主要部分分别维护。完整维护约定见[积累与维护](docs/AI游戏开发/06.积累与维护.md)，手册变更统一写入[更新记录](docs/AI游戏开发/CHANGELOG.md)。仓库 Markdown 是唯一维护来源，后续新增内容直接更新本地文件及相关引用，专题外旧路径入口 [docs/AI游戏开发手册.md](docs/AI游戏开发手册.md) 保留为导航。

## AI 资料入口

首页的 AI 相关资料统一链接到 [AI 研发与应用资料中心](docs/AI/README.md)，《AI游戏开发》是其中的重点资料。资料正文保留原有主归属，通过资料中心组织阅读路径。

新增或调整 AI 资料时更新资料中心的相关导航；首页 AI 入口的统计链接由 [目录生成脚本](tools/check/generate_catalog.py) 维护，调整后重新生成并检查，保持统一入口。

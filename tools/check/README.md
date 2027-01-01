# 文档质量与内容生成工具

本地与 CI 共用检查脚本。内部链接与生成工具只依赖 Python 3.11 标准库；文档检查配置见 [tools/config.yaml](../config.yaml)。

## 内容来源与统计口径

- `mds/` 文件与正文的标题、标签是内容清单来源，新增正文会自动纳入。
- [content_catalog.py](content_catalog.py) 中的 `PARENT_OVERRIDES` 只记录逻辑归属与历史编号不同的节点，保持旧路径稳定。
- [推荐阅读路径](../../mds/topics/推荐阅读路径.md) 是三条路径的清单来源，导航只提取其中的核心文档。
- 总文档数：`mds/` 下全部 Markdown；核心文档：六大能力域内文档，含目录页；其余为专题与说明。
- 代码集合数统计 `code/*/README.md`；案例与 AI 对话统计对应目录中除 README 外的 Markdown。

## 维护问题导航

1. 在[按遇到的问题查找](../../docs/按遇到的问题查找.md)中按相邻小节格式添加问题。二级标题是跳转目标。将同组问题放在一起，标题下用 `<!-- 检索：界面与联机 | 背包 重开 旧数据 -->` 标记分组与空格分隔的词组，引用行保留读者的自然描述。填写先查项、预计阅读时间、前置知识、正文小节、失败案例、工程专题、复现实验、验证环境和交付物。
2. 在每篇关联正文、案例和工程专题加回到具体问题的链接。一个页面可以对应多个问题。修改标题时一起更新这些锚点和 [路径回归](test_problem_routes.py) 中的代表性目标。
3. 运行 `python tools/check/generate_catalog.py` 同步问题索引、文档索引和交互式导航，再运行下方检查。问题单独计数，不增加核心文档数。同步更新浏览器测试中的问题数量和搜索用例，验证桌面与移动布局。
4. 每条路径至少在[查询集](problem_queries.json)中登记五种说法，覆盖同义词、连写和多线索组合。执行 `node --test tools/check/test_navigation_controls.cjs`，至少 100 条不同查询中，预期路径进入前三的比例须达到 90%，各问题也要有命中。保留失败查询作回归，不能靠删除难例提高命中率。

[搜索实现](../../nav/problem-search.js)先统一全半角、大小写与常见同义词。问题标题完全相同最优，精确检索词、标题片段、描述、词组片段和相关资料标题依次提供匹配依据。连写短语可按本条路径的检索词拆分，空格或标点分隔的线索须全部匹配。并列时按导读顺序展示。下方文档列表仍按原文档标题和筛选条件计算。查询集用于回归，页面不会读取答案。

## 修改正文后

[工程专题](../../docs/工程专题/README.md)按交付目标串联不同能力域，单元测试校验专题入口、跨域引用和正文回链。[Demo 工程验证](../../docs/工程实践/GGFramework工程验证.md)按问题分节，正文指向对应实验，实验返回原节点的「延伸实践」。GitHub 浏览器回归从首页实点客户端框架、UI、验证与返回路径。该检查不运行 Unity。

案例、AI 协作记录、GGFramework 实践和配套示例说明引用具体正文时，正文也要提供返回入口。单元测试接受指向示例目录或其 README 的链接，链接检查另行验证锚点。

```bash
python tools/check/generate_catalog.py
python tools/check/check_quality.py --write
```

正文标题下的 `article-nav` 由目录关系生成，按逻辑归属回到首页、能力域和上一级。新正文首次生成会自动插入标记。请将手写简介与实践链接放在生成区块以外，勿在标记内维护正文。

命令统一更新 `INDEX.md`、`KEYWORDS.md`、`nav/content-data.js`、能力域和二级目录、README 统计与阅读路径篇数。两个导航页共用 `content-data.js`。一级页的 `module-index` 包含完整子树，二级页的 `section-index` 只列直接子篇，两者都使用逻辑归属。新增有子篇的二级页时，在「目录」标题下预留一对 `BEGIN GENERATED:section-index` / `END GENERATED:section-index` HTML 注释。场景速查、配套实践和图谱放在生成区块之外，由编辑维护。

## 内容成熟度与质量检查

[内容成熟度报告](../../docs/内容成熟度.md)由 [check_quality.py](check_quality.py) 离线生成。先更新目录，再用 `--write` 刷新报告。只读模式 `--check` 检查内容与报告是否一致，`--check --json` 输出逐篇路径、配套目标、证据和问题行号。报告过期时将新报告和正文放在同一个 PR 中审查。

- **知识索引**按目录树的叶子节点统计，沿用逻辑上级。**工程指南**识别含有效内容的“适用条件、方案取舍、不适用场景、验证方法”标题、加粗字段或表格字段，目录链接和代码示意不计。该标记只检查结构，方案是否合理仍需评审。
- **实践配套**按正文直接链接的具体案例、AI 协作记录、代码样例路径和工程实践去重。同一目标的不同锚点只算一次。代码目录与其 README 使用同一路径计数，同时链接集合与子项目时只计具体入口。空白、仅含标题与待补充说明的配套页会报错。通用目录、正文内练习、运行记录索引和外站链接不计。建议把配套链接集中在“延伸实践”。
- **运行验证**仅登记有版本依据、运行结果与双向链接的实验。一个阶段可服务多个主题，失败和复测也保留。没有标记只表示未按此口径登记。四项允许重叠，不用于给作者排名。

### 正文可读性

[成熟度报告](../../docs/内容成熟度.md#正文可读性)按能力目录的叶子正文统计。执行 `python tools/check/readability.py` 可查看逐篇 JSON。修改正文后用 `python tools/check/check_quality.py --write` 刷新报告，CI 的 `--check` 只检查报告是否同步，不设表格数量或占比上限。

- **表格占比**　用 markdown-it-py 解析 Markdown 表格，按所有正文的行内文字总数计算。标题、表头、链接文字和行内代码计入，空白、链接地址、图片、围栏代码和 HTML 块不计入。中位数包含无表格正文。
- **复核线索**　单行表只计数据行。同篇按列顺序比较去掉空白和格式的表头，从第二次出现起计重复。相邻表之间只允许空行。连续三张表计两对。
- **目录**　检查“目录”标题到下个标题之间是否有页内链接。目标存在性由内部链接检查负责，六篇样板另用浏览器核对 GitHub 展示。
- **人工判断**　把原因和操作步骤写成段落或有序列表。读者需要逐项比较时可以保留相同表头。详见[正文如何使用表格](../../docs/文档命名规范.md#正文如何使用表格)。

### 管理交付材料

[工程专题](../../docs/工程专题/管理决策与交付.md)串联选型、验收、风险与交接。管理能力按交付物和演练分别核对。空白表与填写样例按表名去重，阻断与复验按正文和场景核对，项目签收另行登记。不要用代码运行层级给管理方法排序。

- 在 [management_evidence.py](management_evidence.py) 登记正文、表名、阶段和预期阻断原因。正文的「延伸实践」需直达对应的空表、样例、专题和[运行记录](../../docs/管理交付验证.md)中的具体场景，专题与运行记录都要链接回正文。
- [演练目录](../../code/gamedevmind/5.管理能力/5.3.6.项目管理综合/management_review)中的 Markdown 表格属于测试输入，字段、样例、候选文件或运行命令变化后要重新采集结果。先跑五个测试方法和演练脚本，再核对 Windows 与 CI 原始 JSON、归档摘要、阶段表、命名步骤和 Git 历史指纹。自动复测只更新最近的回归引用，保留原始观察。
- 项目签收只接收获准公开且已脱敏、经人工复核的记录。以正文编号在 `docs/工程实践/管理签收/<编号>.md` 维护一份当前记录，首行写 `# 项目签收` 并链接对应正文。每项独占一行，格式如 `**项目代号**　代号`，另填版本与范围、决策角色、独立复核角色、签收日期（YYYY-MM-DD）、依据编号、结论和后续观察。保留原工单在项目内，PR 评审人检查权限、原件与脱敏情况。脚本仅核对结构。拒绝放量也可以是有依据的决定，登记数不代表成功次数。

### 复核历史技术建议

[第二轮复核](../../docs/第二轮历史技术复核.md)登记九篇。每篇在原建议处纠偏，另填历史方案、复核日期与下次复核日期。台账中 `round` 为 2，`legacy`、`reviewed`、`next_review` 与正文一致。主要来源放 `source`，补充来源放 `references`。本轮合规按 30 天、网络标准按 180 天、其余按 90 天排期。版本或政策变化时提前复核，日期只在读过原文后更新。

[每周来源巡检](../../.github/workflows/version-source-health.yml)在 main 上检查两轮登记的网址，按北京时间提前 14 天提醒已排期的文章。可手动运行 `python tools/check/version_sources.py`。新域名先核实发布方再加到允许列表。非空响应不代表内容仍然有效，遇到跳转、拒访或超时先人工打开，核对版本与正文，再决定是否更换。PR 不访问外站。

第二轮的四组对照用同一命名步骤执行，核对 CI 压缩包摘要后，保留两份原始 JSON、对应提交和首次作业。用 [version_evidence.py](version_evidence.py) 核对原始结果和表格。自动复测只更新后续记录，不能把一份手写意图当作模型运行，也不能把多项断言算成独立作业。

在正文的「版本复核」二级章节写明 **适用版本**、**替代方案** 和 **验证边界**。保留旧名方便检索，同时修正其他章节里的冲突建议。将编号、版本字符串、对应官方来源和需要拦截的旧断言登记到 [version_reviews.json](version_reviews.json)。优先使用固定版本的说明，注明项目实际验证过的范围。

需要把复核项列为实验时，先按下方规则登记[历史技术复核记录](../../docs/历史技术复核.md)中的 CI 命名步骤和正文回链，再把 `exercise` 设为相应实验标题。已有其他主题的运行记录不会自动给本次复核计分。多篇共享一个实验只计一次。

`check_quality.py` 离线核对版本、原文链接、段落、旧建议和已登记作业。它无法判断外部资料是否改版，也不会自动识别所有同义表述。升级目标引擎、SDK、发行版或更改编译标志时，回看原文、重跑相关实验并更新复核日期与边界。

### 登记一项运行证据

1. 参考[工程验证](../../docs/工程实践/GGFramework工程验证.md#本次运行记录)，在记录章节写明日期（YYYY-MM-DD）、环境、工具版本、提交短号和阶段结果表。文中链接到完整提交。保留失败、重测方法和未覆盖项。
2. 在 [runtime_evidence.json](runtime_evidence.json) 登记记录文件 `source`、记录标题 `record`、环境 `environment`、版本 `version` 与 40 位提交 `revision`。在 `topics` 下按正文编号填写实验标题 `scope` 和阶段 `stage`。阶段表前两列分别填写反引号包裹的阶段名、实际结果。
3. 正文链接到实验标题，实验小节链接回正文。核实阶段确实覆盖所写行为。PR 离线核对登记与仓库内的记录。Unity 在 Demo 仓库执行，在线检查另行运行，实验结论仍需人工审读。

### 登记仓库 CI

[仓库 CI 运行验证](../../docs/仓库CI验证.md)按固定提交汇总已有测试。记录一次历史运行，不随每次推送更新。测试范围、依赖或结论变化时重新核对作业日志，更新证据并保留失败和复测背景。

1. 选定一次运行，核对提交、日期、工作流、作业结论和测试日志。注明系统镜像、工具版本、外部服务、必测项是否跳过及未覆盖范围。矩阵各平台分别列作业，避免把平台重复执行当作新增用例。
2. 登记 `kind` 为 `ci`，`run_id` 为运行编号，`revision` 为完整提交，`version` 填固定提交上的工作流名，`environment` 填 GitHub Actions。记录章节链接到该提交下的工作流文件。每项 `topics` 的 `jobs` 列出该阶段所有作业编号，结果表同一行链接对应运行下的各作业。
3. 本地记录默认 `kind` 为 `local`，沿用工具版本和源码提交。正文可同时关联两类证据，报告分组展示，运行验证总数按正文去重。`--json` 可查看每篇的来源与作业编号。

### 登记失败对照

[七组反向验证](../../docs/工程专题/失败案例与反向验证.md)在现有内容门禁内检查。错误侧必须命中特定症状，意外异常、只有修复侧通过、少跑一个正常分支都不算通过。案例依次写故障现象、复现条件、错误实现、诊断过程、根因证据、修复方案、修复前后对照、自动化回归、剩余风险，末尾保留图谱映射。

- 客户端从同一份 Unity 归档读取 NUnit 全名、错误观测、修复观测和八对 UI 计时。换版后同步固定源码、作业、专题计时和完整阶段表。UI 门禁看最终颜色和赋值次数，计时不设固定阈值。
- 服务端按相同提交实跑 Windows 和 CI。下载该次 `failure-controls` 归档，比对 SHA-256 和唯一的 JSON 成员。将记录与环境写入专题和 `runtime_evidence.json`。首次样本由 `measurement` 固定，滚动复测只更新当前 CI 登记。
- 运行 `python tools/check/failure_evidence.py --archive <zip路径>` 核对原包。修改判定时同时检查错误策略消失、修复侧退化、观测替换和计时缺失是否会被拒绝。最后重建成熟度报告并运行全部检查测试。

### 登记跨模块案例

在 Demo 运行记录的 `cross_cases` 中列出案例文件名（省略目录与扩展名）、标题、协作模块、正文编号、源码相对路径和阶段。用稳定的前缀 `prefix` 从固定提交的 `ci/unity-regression.json` 提取完整的 `required` 清单。案例需链接该提交下的验证代码和对应作业，与每篇正文双向互链。

在线复核会读取对应提交的契约，确认两端仍要求全部登记断言。离线检查逐端对照 `requiredEvidence` 与实际 `PASS` 行。缺一端、重复占用同一条断言、替换文本或只改总数都会失败。新增案例时保留反例和验证范围。多个案例共享阶段时只列出各自的断言子集，覆盖篇数按正文去重。

### 核对证据有效性

- 每组记录填写 `repository`、北京时间 `date`、`boundary` 和 `level`。规则与样例用 `example`，实际调用文件系统、数据库等组件用 `component`，Unity 编辑器与桌面 Player 用 `unity`。单项可覆盖组别。真机和生产列保留为空，接入前须补设备或部署身份及相应检查。
- CI 还要登记 `attempt`。PR 的 `revision` 是 GitHub 运行的 head SHA，不能当作合成合并提交。知识库 CI 的 `inputs` 填相关代码、测试目录或文件，共用同一作业时用 `step` 指明测试步骤。保留完整 Git 历史，用 `python tools/check/evidence.py 运行编号` 从登记提交读取代码与命令指纹 `inputs_sha256` 和运行环境指纹 `environment_sha256`。独立作业按编号顺序填写 `job_names`，共享作业填写唯一的 `step`，同一步骤不能重复出现。命令不会替换历史记录。
- PR 的质量门禁比较当前工作区和登记指纹，包含指定路径的非 Markdown 源文件、测试、夹具与对应执行步骤，忽略常见构建目录和换行差异。其他作业变化不影响这组指纹。指纹变化时，先在分支复跑相关测试，核对新提交下的作业与日志，再更新记录与报告。保留旧的失败背景。环境指纹另外比较工作流级默认值、作业镜像声明、矩阵、容器、服务和相关 setup 步骤。共享作业按实际命令筛选所用工具，新增无关工具不要求其他组重跑。固定标签下的镜像更新和外部依赖漂移仍需对照实测版本人工判断。
- Demo 记录同时固定工作流、锁文件和契约。把对应作业的脱敏 `results.json` 原样保存为 `docs/工程实践/验证记录/Unity-Demo.json`，文本摘要统一按 LF 计算。用下载 ZIP 的 SHA-256 比对 Actions 返回的 `digest`，保存产物编号、摘要和到期时间到 `artifact`。只保存已经检查过的公开结果，不提交原始日志、临时路径或账号信息。用每个主题下的 `witness` 登记阶段原文中的一条断言或构建产物路径。校验器比对 11 个阶段、结果表和这些依据，两轮播放与汇总分开处理。
- 同一个 Demo 作业的 `android.json` 保存为 `docs/工程实践/验证记录/Android-Demo.json`，按 LF 计算 `android_sha256`，复核样本增减后记录 `android_fixtures`（当前至少 84 个，含基础文件、热更新样本及跨组发布清单）。登记日期取 Android 检查结束时的北京时间。核对提交、Unity 版本、阶段先后、签名、包名、启动入口、ABI、IL2CPP 元数据、ToLua 库摘要（`toluaSha256`）与资源数量。在线复核还要求该作业的 Android 检查步骤成功。报告只在构建与回归主题下展示开发包，不能折算成真机篇数。
- 现有归档只接受 `deviceRun.result = NotRun`。有真机后另行审查设备型号与 API、APK 摘要、两轮不同的运行标识、完整断言、失败重试和清理记录，补充设备证据规则后再登记。不要直接修改构建报告或放宽校验器。
- [在线巡检](../../.github/workflows/evidence-health.yml)使用只读权限，合并到 main 后、每天北京时间 10:23（计划时间）以及手动触发时执行。PR 只运行离线断言和报告一致性检查。远端波动或到期不会阻止修复 PR 合并。

### 更新结算恢复实测

[服务端多进程与故障恢复实测](../../docs/工程专题/服务端多进程与故障恢复实测.md)的 [Linux 命令](../../code/gamedevmind/3.研发能力/3.2.1.服务端底层架构/settlement_recovery/README.md)使用新建的私有数据库和两个 Redis 实例。必需作业 Check Markdown Format 的 `Exercise PostgreSQL settlement and Redis recovery` 步骤构建镜像，断网运行并上传 `settlement-recovery`，保留 14 天。步骤失败时不要把空文件作为证据。

1. 固定已通过作业的提交，用干净检出在 WSL 独立复跑。保留两次 JSON 的原始字节，分别归档为 `docs/工程实践/验证记录/Settlement-WSL.json`、`Settlement-CI.json`。CI 原包摘要取自 GitHub，校验解包内容。不得复用一份记录。
2. 同步专题中的环境、日期、阶段和链接，更新 `runtime_evidence.json` 的两条记录、`measurement`、原包及文件 SHA-256、输入和运行环境指纹。若只做周期复测，保留原样本，使用下方自动复测流程追加记录。共享检查作业的工具版本与容器内部版本分开读。
3. 运行 `python tools/check/settlement_evidence.py --archive settlement-recovery.zip` 核对原包，再运行 `python tools/check/check_quality.py --write`。日常离线回归从归档重验投递号、交付次数、事务状态、冲突处理与回源版本。五篇文章共享一次组件作业，独立性按实际作业统计。

### 更新弱网实测

[弱网专题](../../docs/工程专题/多人游戏弱网、预测与状态恢复.md)同时保留固定时点双平台样本与最新回归记录。CI 在 Check Markdown Format 的 `Exercise multiplayer prediction over impaired UDP loopback` 步骤启动三个独立进程，上传 `weak-network`。例行复测只更新作业、指纹校验和复测日期，不覆盖原始表格。按组件集成登记，不计为公网、Unity 或移动真机。

1. 在 Windows 使用与 Linux Actions 一致的实验提交，设置 `$env:LAB_REVISION = git rev-parse HEAD`，按[实验说明](../../code/gamedevmind/3.研发能力/3.2.2.网游网络同步/weak_network/README.md)运行。选择当次 Actions 原始 ZIP，复核提交、作业、尝试次数、摘要、实际命令和两端时间。样本的日期按北京时间登记。
2. 两份原始 JSON 按 LF 保存为 `docs/工程实践/验证记录/UDP-Windows.json` 和 `UDP-Linux.json`。更新登记中的本机记录、CI 记录与固定样本字段 `measurement`，保留原包 SHA-256。新实验版本先单独提交代码并取得通过的作业，再登记本次输入与环境指纹。
3. 运行 `python tools/check/weak_evidence.py --archive output/weak.zip --write`，核对原包和 Linux 数据并重算两端表格及中断时间线。人工复核结论、反例和链接，再运行 `python tools/check/check_quality.py --write`。ZIP 过期后，已入库数据仍可离线重算。

### 更新 Windows Player 对照样本

[实测专题](../../docs/工程专题/Unity客户端性能与渲染实测.md)和[成熟度摘要](../../docs/内容成熟度.md#windows-player-性能实测)共用 Demo 的同一次主线运行。重跑时，失败诊断和成功结果可能同名。按成功作业的产物 ID 下载，核对尝试次数和 ZIP 摘要，再取同一包的 `results.json`、`performance.json`、`settlement.json`、`motion.json`、`pursuit.json`、`audio.json`、`lifecycle.json`、`leases.json`、`middleware.json`、`import.json`、`scopes.json`、`rename.json`、`delivery.json`、`coroutine-results.json` 和 `android.json`。每份报告在包内应恰好出现一次。

核对 `blocks` 的 32 段共 3,200 帧和 `transitions` 的 8 次进退场共 800 个绘制帧。每轮只取一次最长创建片段，不能将每帧创建量不同的方案混合算分位数。检查透明层回读的像素数和摘要，以及退场采样和最终清理两个时点。性能文件原样存入 `docs/工程实践/验证记录/Windows-Performance.json`。保留每帧数据、测量顺序和工作负载，不用手抄均值替代。

在 Demo 运行登记中填入新产物信息并更新已复核的公开报告后，运行 `python tools/check/player_performance.py --write`。首次登记会通过已登录的 GitHub CLI 获取指定产物，校验来源、原始 ZIP 摘要与全部报告，自动写入 `artifact.archive`。已有本地原包时可加 `--archive 文件路径`。提交登记时一并提交 `tools/check/archives/unity/` 下按运行编号、尝试次数和产物编号命名的 ZIP 和 JSON 清单，保留旧包。只归档已登记的公开报告包，拒绝额外成员。

运行 `python tools/check/unity_archive.py` 可离线检查历次原包和清单，当前批次还会逐项对照仓内报告。清单使用原始字节的 SHA-256，仅在对照检出文本时统一换行。质量检查和日常巡检都会复核仓内原件，Actions 下载过期不影响离线验证。

将性能文件的 SHA-256 登记为 `performance_sha256`，同批更新提交、作业、记录表和案例回链。下载 GitHub 原始 ZIP 并保留原始压缩字节，重新打包会改变摘要。执行 `python tools/check/player_performance.py --archive output/unity.zip --write` 核验原包及十七份文件，刷新 SVG 和专题中两处标记之间的结果。完成下列各专题的复核后，执行 `python tools/check/check_quality.py --write` 和全量检查。文字解读须人工对照当次结果，特别关注反向变化。自动门禁校验步骤、顺序、原始数据、工作量和像素，避免拿开发机的绝对耗时作跨机器门槛。

### 更新角色与镜头记录

从同一 ZIP 取 `motion.json` 到 [Unity-Motion.json](../../docs/工程实践/验证记录/Unity-Motion.json)。登记换行规范化为 LF 的 `motion_sha256`。按 [实测专题](../../docs/工程专题/Unity角色碰撞与镜头恢复实测.md)核对角色贴墙、球扫、两幅颜色掩码和清场。不要用模拟输入补全缺帧。

执行 `python tools/check/motion_evidence.py --write` 从两轮记录重算首轮表格与曲线。核对解释与图一致，再重新生成成熟度报告。在线巡检核对成功步骤，离线检查会拒绝不同提交、步骤、时间窗口或更换摘要后的错误轨迹。

### 更新游戏 AI 追击记录

把同一次成功作业的 `pursuit.json` 存为 [Unity-Pursuit.json](../../docs/工程实践/验证记录/Unity-Pursuit.json)，按 LF 字节登记 `pursuit_sha256`。核对追击步骤在角色与镜头之后，声音实验之前。执行 `python tools/check/pursuit_evidence.py --write` 更新[专题](../../docs/工程专题/Unity游戏AI寻路与目标恢复实测.md)的图表，再核对首轮绕行增量、作业与源码链接。重算表格不能代替原始 ZIP 核对。

### 更新声音并发与切场释放记录

将同一 ZIP 的 `audio.json` 保存为 [Unity-Audio.json](../../docs/工程实践/验证记录/Unity-Audio.json)，按 LF 字节登记 `audio_sha256`。在 Demo 本轮记录的 `2.1.4` 下绑定 `audio-voices`、同一作业号和 `Verify audio voice replacement, pause gates and scene teardown` 步骤。核对声音实验在追击完成后开始，结束时间不晚于 Android 构建完成。桌面回归中的 `optional-audio-playmode` 另有测试范围，不能替代本次 Player 记录。

执行 `python tools/check/audio_evidence.py --write` 重算[声音实测专题](../../docs/工程专题/Unity声音并发与切场释放实测.md)。逐轮检查声源池抢占、暂停期间游标、恢复播放、切场后借用声源的状态和最终残留。静音 PCM 只能用于观测播放行为，无法评价听感、设备输出或引擎全局并发上限。

### 更新场景生命周期记录

将同轮 `lifecycle.json` 保存为 [Unity-Lifecycle.json](../../docs/工程实践/验证记录/Unity-Lifecycle.json)，以 LF 字节登记 `lifecycle_sha256`。在 Demo 的 `4.1.3` 下登记 `lifecycle-rooms`、同一作业和 `Verify additive scene lifecycle, actor reuse and checkpoint restoration` 步骤。检查声音实验结束后才启动本次 Player，结束时间不晚于 Android 构建完成。

运行 `python tools/check/lifecycle_evidence.py` 重算[实测表](../../docs/工程专题/Unity场景生命周期与状态恢复实测.md)。核对六次加载卸载、闲置和再次租用后的旧命令、回访恢复及新局清档。同步更新作业与源码链接，执行 `python tools/check/check_quality.py --check`。原有逐帧交付测试独立保留，不能用来续期本次引擎验证。

### 更新共享资源与异步取消记录

将同一原始 ZIP 内的 `leases.json` 保存为 [Unity-Leases.json](../../docs/工程实践/验证记录/Unity-Leases.json)，用 LF 字节登记 `leases_sha256`。在 Demo 主题 `4.1.4` 下登记 `resource-leases`、同一作业和 `Verify shared resource leases, cancelled waits and late asset delivery`。检查时间在场景实验结束之后，且不晚于 Android 构建完成。

执行 `python tools/check/lease_evidence.py` 生成[两轮对照表](../../docs/工程专题/Unity共享资源与异步取消实测.md)，核对回调次数、迟到副本、第一位退出后的读取、最后归还和加载器卸载。同步更新源码与作业链接，运行 `python tools/check/check_quality.py --check`。单独执行图标归还样例无法更新 Player 运行证据。

### 更新插件初始化与回调隔离记录

将同轮 `middleware.json` 保存为 [Unity-Middleware.json](../../docs/工程实践/验证记录/Unity-Middleware.json)，按 LF 字节登记 `middleware_sha256`。在 Demo 的 `3.1.7` 下登记 `channel-host`、同一作业号和 `Verify channel initialization, callback isolation and Unity host teardown`。核对本次 Player 在资源实验之后启动，结束时间不晚于 Android 构建完成。

运行 `python tools/check/middleware_evidence.py` 重算[实测表](../../docs/工程专题/Unity插件初始化与回调隔离实测.md)。逐轮检查旧结果实际送达、初始化重试和重复退出，核对宿主销毁次数与插件释放次数。在线巡检还比对 Demo 的渠道包锁定提交与专题的源码依据。升级包时重新检查接口和会话实现，更新 [校验器](middleware_evidence.py) 与专题链接，再用同版本实跑续期。

### 更新资源导入与错误恢复记录

将同轮 `import.json` 按 LF 字节保存为 [Unity-Import.json](../../docs/工程实践/验证记录/Unity-Import.json)，登记 `import_sha256`。在 Demo 的 `4.2.2` 下登记 `editor-import`、同一作业号和 `Verify Unity texture import, rollback and prefab binding after Editor restart`。两次 Editor 启动合计一份报告，时间应在插件实验完成后、Android 构建完成前。

运行 `python tools/check/import_evidence.py` 重算[读回表](../../docs/工程专题/Unity资源导入与错误恢复实测.md)。确认恢复和重开均读到旧字节和红色，覆盖与重试均读到新字节和绿色，六次读回的目标 GUID 和引用一致。跨轮无需复用临时目录和 GUID。

### 更新实现替换与作用域隔离记录

保存同轮 `scopes.json` 为 [Unity-Scopes.json](../../docs/工程实践/验证记录/Unity-Scopes.json)，按 LF 字节登记 `scopes_sha256`。在 Demo 的 `4.3.1` 下登记 `client-scopes`、同一作业号和 `Verify interchangeable loaders, client scopes and teardown after a release fault`。在资源导入实验之后运行，结束时间不晚于 Android 报告完成时间。

运行 `python tools/check/scope_evidence.py` 按页面复算[响应表](../../docs/工程专题/Unity实现替换与作用域隔离实测.md)。分别核对两轮的版本拒绝、过期回调和清理错误，只有第二轮允许一次指定异常。逐端核对 `Shop batch` 的 8 条冒烟断言。按 `editor-smoke` 的 `smokeTiming` 校验阶段顺序、毫秒数与断言增量，确认这 8 条都归在 `shop` 阶段。升级计时格式时对照固定提交的 `tools/ci/verify_results.py`。在线巡检还比对 ClientRuntime 锁定来源和固定提交的契约。升级时同步核对 GameClient 与 ClientScope 代码、测试和专题中的固定链接。

### 更新批量改名记录

保存同轮 `rename.json` 为 [Unity-Rename.json](../../docs/工程实践/验证记录/Unity-Rename.json)，按 LF 字节登记 `rename_sha256`。在 Demo 的 `4.2.1` 下登记 `editor-rename`、同一作业号和 `Verify Editor batch rename, GUID bindings and recovery across restarts`。实验在作用域检查之后、Android 构建之前执行。

运行 `python tools/check/rename_evidence.py` 重算[改名实验表格](../../docs/工程专题/Unity批量改名与引用保持实测.md)。检查两个冲突均零移动，第三步中断后逐步逆向恢复，第一次重开后再互换，第二次重开后清理。逐槽比较原 GUID，不能只核对 GUID 集合。三次启动共享一个作业和同一实验目录，按一轮 CI 登记。

### 更新数字内容交付记录

从同一主线作业保存 `delivery.json` 为 [Unity-Delivery.json](../../docs/工程实践/验证记录/Unity-Delivery.json)，按 LF 字节登记 `delivery_sha256`。在 Demo 的 `4.1.1` 下登记 `editor-delivery`、同一作业号和 `Verify content dependencies, change impact and delivery acceptance after Editor restart`。在批量改名之后、Android 构建之前运行。

执行 `python tools/check/delivery_evidence.py` 重算[验收表](../../docs/工程专题/Unity资源依赖与交付验收实测.md)。从每一行的版本索引取回三个预制体、三个材质和三张图的摘要，按入口逐个比较。拒收时保留初版清单，修复后必须与重开结果一致。交付集合漏项不改变本机资源，仍需单独验收。

### 更新客户端启动恢复记录

同一主线作业在候选图复核后、Android 构建前启动 Windows Player。把 `boot.json` 归入 [Unity-Boot.json](../../docs/工程实践/验证记录/Unity-Boot.json)，登记 `boot_sha256` 和 `3.1.1` 的 `player-boot` 作业步骤。保留现有 Editor 启动断言。用 `python tools/check/boot_evidence.py` 复核五轮尝试的取得与释放顺序，更新[启动恢复专题](../../docs/工程专题/Unity客户端启动与退出恢复实测.md)及工程验证表，再运行 `python -m unittest discover -s tools/check -p test_boot_evidence.py`。旧归档仍按原清单核对，不能向历史包追加新文件。

### 更新候选图复核记录

从同一主线作业取 `candidate.json` 保存为 [Unity-Candidate.json](../../docs/工程实践/验证记录/Unity-Candidate.json)，按 LF 字节登记 `candidate_sha256`。在 Demo 的 `4.1.2` 下登记 `editor-candidate`、同一作业号和 `Verify candidate approval, Unity admission and isolated bundle delivery`。执行时间应在数字内容交付与 Android 检查之间。

执行 `python tools/check/candidate_evidence.py` 重算[观测表](../../docs/工程专题/Unity候选资源复核与交付隔离实测.md)。核对三次构建和两次 Editor 启动。严格区分只改图、只换来源和包内混入备注。脱敏记录只保留必要的判定字段与摘要，不提交私有制品或复核人信息。若调整固定图样，先独立复核 PNG 字节和解码像素，再更新校验常量和反例。

### 更新协程回退记录

用 `coroutine-results.json` 更新 [Unity-Coroutine.json](../../docs/工程实践/验证记录/Unity-Coroutine.json) 和 `coroutine_sha256`。核对 `Verify lobby preload and shop without CsAsync in a fresh clone`，同一提交独立检出，完整依赖回归结束后再运行六个阶段。对照[启动与交接](../../docs/工程专题/GGFramework完整业务流程与真机验证.md#实测与复现)检查 148 条完整启动断言和 142 条回退启动断言，两种配置均含 12 条启动更新检查，不合计为两轮 CI。

### 更新结算联调记录

保留同一份归档的 `settlement.json` 到 `docs/工程实践/验证记录/Unity-Settlement.json`。在 Demo 的既有运行上登记 `settlement_sha256`、作业号和联调步骤，不能把三个进程算成三轮 CI。使用 [独立校验器](receipt_evidence.py) 的 `table` 从原始记录生成[专题](../../docs/工程专题/Unity客户端与服务端结算联调.md)观测表，核对源码固定链接、Python 和 SQLite 版本。执行 `python tools/check/check_quality.py --check`，复算提交前后流水、旧回执和客户端显示，并约束联调在图形采样之后、Android 构建结束之前。仅运行 Python 测试不能续期 Windows Player 证据。

### 处理运行证据预警

先看[复测计划](../../docs/内容成熟度.md#运行证据复测计划)，再看 [Evidence health](https://github.com/gonglei007/GameDevMind/actions/workflows/evidence-health.yml) 最近一次运行的时间、摘要和注释。若今天应执行的巡检一直没有出现，检查定时工作流是否启用，在 main 手动触发。静态报告按登记日期生成，不随本机日期变化。

| 信号 | 处置 | 对巡检的影响 |
|---|---|---|
| 准备（剩余 30 至 15 天） | 核对工具链、可用 runner 和同日到期组数，给 Unity 单独留出时间 | 提醒，仍有效 |
| 临期（剩余 14 至 8 天） | 知识库开始按批复测，跟进候选 PR。Unity 由维护者复跑 | 提醒，仍有效 |
| 催办（剩余 7 至 1 天） | 确认前一批已合入，检查积压和最早到期日 | 进入人工队列，仍有效 |
| 到期未复测 | 到期日零时起，重新运行对应环境中的实验，核对命名步骤和反例 | 巡检失败，排除这条 CI 证据 |
| 本地记录达到 90 天 | 仍保留当时的环境和限制，按需重做本地实验 | 提醒，不抵扣 CI 到期项 |
| Unity 下载剩余不超过 7 天、已过期或不可下载 | 核对仓内脱敏归档和构建记录，保留期限取自实际产物 | 仅预警。标识或摘要冲突仍失败 |
| 远端不可确认或输入改变 | 先排查访问、限流及运行是否被清理，再核对提交、作业、Demo 主线及 Docs 锁快照 | 巡检失败。网络错误不代表历史测试失败 |

CI 以北京时间的登记日加 90 个自然日为到期日。例如 2026-12-20 的运行在 2027-02-18 进入准备期，03-06 启动复测，03-13 催办，03-20 到期。再次巡检只读旧记录，不延长有效期。按以下步骤更新。

1. 按作业链接找到原测试，在新提交或对应主线上复跑。保留旧结果和失败背景，核实新尝试、作业、步骤和输入。Unity 还要重新核对真实归档。不能用一次成功的检查器运行代替被验证的实验。
2. 在 [登记表](runtime_evidence.json) 更新对应章节的在用记录和正文表格，替换日期、提交、尝试、作业及相关指纹。过往记录可保留在文档历史章节，不要将同一实验的过期作业继续登记为在用证据。
3. 执行下列命令。最后一条需要完整 Git 历史及已登录的 GitHub CLI。提交报告和证据变更，通过 PR 合并后核对主线巡检。

```bash
python tools/check/check_quality.py --write
python tools/check/check_quality.py --check
python -m unittest discover -s tools/check -p "test_*.py"
python tools/check/check_evidence_health.py --history --json-out output/evidence-health.json
```

在线巡检写出 `evidence-health.json`，即使发现到期或远端异常也保存诊断结果，工作流保留 14 天。先查 `checked_at` 和 `history`，再按 `records` 查看每条记录的状态、主题和期限。按正文编号去重，`covered_topics` 有至少一条未到期且已核对的 CI 证据，`affected_topics` 关联到期或异常项，二者可能重叠。`uncovered_topics` 是受影响且没有其他可用 CI 证据的正文。其他实验通过不能抵消某项异常。

[集中到期风险](../../docs/内容成熟度.md#集中到期风险)按记录章节分组、按仓库和运行编号计算轮次、按正文编号去重。单日缺口只扣当天记录，累计缺口同时扣除更早批次。两种缺口都不能直接逐行相加。同一实验复测不会刷新原始样本日期。

在线巡检的 `evidence-health.json` 中，`concentration` 只使用已核对且仍有效的记录，`isolated` 和 `cumulative` 列出两种缺口的正文编号。现有异常和到期缺口另见 `uncovered_topics`。加 `--sources` 会复用版本来源白名单检查并汇总 `source_warnings`，拒访与跳转需人工核实，单独的来源预警不会使有效运行记录失效。只在可信的主线环境请求外部来源。

[分批复测排期](../../docs/内容成熟度.md#分批复测排期)从每组的启动日开始推算。在线 `plan` 从巡检当日或未来启动日推算，含待排查的异常和到期记录。每批列出实际来源与该批最早到期日，`late` 表示按最快节奏也无法在到期前发起。估算未扣除当日已运行的调度或等待审批的时间，查阅待审 PR 后再安排。Unity、本地记录均不占知识库名额。

### 自动复测与候选 PR

[自动复测工作流](../../.github/workflows/evidence-retest.yml)在北京时间每天 09:41 计划执行。仅允许本仓库 main。在[复测计划](../../docs/内容成熟度.md#运行证据复测计划)中挑选距离到期不超过 14 天或已到期的知识库 CI 记录，按最早到期排序，每批最多 3 组。没有临期项就退出。Unity 需要单独的授权 runner 和归档，移动设备需要独立审批与实测，本地历史记录只提醒。它们都不会由此工作流改写。

整个复测作业设置 `PYTHONDONTWRITEBYTECODE=1`，避免导入弱网和结算实验时在示例目录生成缓存。保留已跟踪修改和未跟踪文件检查。若工作区不干净，日志最多列出 25 条变更，先核查来源，禁止靠清理工作区掩盖变更。没有临期组时可在 main 取消预览验证正常退出，有临期组时取消预览会发布候选。

1. 在 [Evidence retest](https://github.com/gonglei007/GameDevMind/actions/workflows/evidence-retest.yml) 手动触发时默认预览。预览会在 main 调度一次完整 Format Check，试生成全部知识库组的候选并检查链接、报告，结果只留在临时工作区。取消预览才按到期策略写入。
2. 只有运行编号、工作流、仓库、提交、首次尝试、作业、步骤及指纹均符合要求，才更新台账和自动复测区块。共享作业从日志提取 runner 镜像、Python、C++、Java、R8、Node、Go、默认 .NET SDK 和实际回收实验运行时。一个 SDK 版本不能替代运行时证据。缺少日志、步骤跳过、输入变化或主线前进时停止，修正后重试。
3. 工作流只写 `codex/auto-evidence-renewal` 分支，创建或复用草稿 PR。相同基线的待审候选直接复用，补调未触发的必需工作流。主线前进后重新复测，更新分支只允许快进。遇到人工提交时先人工核对，不强推。不要手动修改自动生成区块。
4. 审核原始失败记录是否保留、实际版本和验收范围是否匹配，确认 17 项必需检查通过，再按正常 PR 流程合入。复测 PR 不会自动批准或合并。首批合入后下一次调度才能推进后续批次，集中到期时应及时处理待审 PR。手工登记也必须保留原实验边界。

[验证深度与证据独立性](../../docs/内容成熟度.md#验证深度与证据独立性)按正文取最高层级，按仓库与运行编号对 CI 去重。多组同轮复测仍只算一轮。单轮影响统计只模拟失去这一轮的后果，多轮同时失效请查巡检摘要。

### 如何处理检查结果

| 发现 | 处理方式 |
|---|---|
| 作用与做什么的说明重复，资料章节或配套入口为空 | 合并同表重复行，补齐材料或移除空栏 |
| 上级导航错误，案例与正文缺少互链 | 重新生成导航，在双方补充具体入口 |
| 正式声明“已运行验证”但无登记，或已登记的版本、回链、阶段结果不完整 | 补充证据或改为待执行方案，禁止把计划写成实测 |
| 报告过期 | 运行 `python tools/check/check_quality.py --write` 后检查差异 |
| `review-` 提醒 | 人工复核引用名和正文标题、近似作用行、自由表述的运行声明、时效性或绝对化建议。检查版本、平台和来源，合理的别名与引用可保留 |

前四类会阻断合并。最后一类是启发式提示，不能据此判定技术过时。GitHub Actions 的任务摘要展示问题位置，完整列表见该步骤日志。新增规则先用 [正反例](test_quality.py) 验证。

### 登记真机复测

在 [完整业务流程与真机验证](../../docs/工程专题/GGFramework完整业务流程与真机验证.md#真机复测)所固定的 Demo 上复测。以下命令只读报告，不连接手机。第二条沿用本机 Android 构建时的 `$out`。

```powershell
python tools/check/journey_evidence.py
python tools/check/journey_evidence.py --build "$out/public/android.json" --phone "$out/phone.json"
```

1. 第一条随内容门禁核对主线证据，第二条预检一对本地报告。人工确认实体 USB 设备、单次安装和两个进程，确认来源可追溯且不含设备序列号。报告字段和摘要无法证明物理来源。
2. 仅在复核通过后，将两份 UTF-8 报告原样存入 `docs/工程实践/验证记录/`，依次命名为 `Android-LocalBuild.json`、`Android-Phone.json`。在 `runtime_evidence.json` 对应的 Demo CI 记录下添加 `device_pair`，填入预检输出的 `build_sha256`、`phone_sha256`、北京时间日期 `date` 和人工确认的 `physical_usb` 布尔值。更新专题与工程验证中的待测说明，重新生成成熟度报告。只为 DevOps 增加一份本地设备证据。
3. 主线换版后必须重新核对提交和断言。没有新设备实跑时，保留旧版的 Git 历史，在同一 PR 撤下过期配对与两个本地文件，恢复待测说明。始终保留 CI 的 `Android-Demo.json` 原件和 `NotRun`。不得上传 APK 或私有日志。

## 提交前验证

```bash
python -m unittest discover -s tools/check -p 'test_*.py' -v
python tools/check/check_docs.py
python tools/check/check_links.py
python tools/check/check_images.py
python tools/check/generate_catalog.py --check
python tools/check/check_quality.py --check
node --test tools/check/test_navigation_urls.cjs
node --test tools/check/test_navigation_interactions.cjs
node --test tools/check/test_navigation_controls.cjs
```

- `check_docs.py`：UTF-8、叶子文档必填字段；缺图返回非零；展示格式问题仍为告警。
- `check_links.py`：离线检查内部文件、目录、Markdown 标题锚点及 HTML ID。覆盖根目录 Markdown，以及 `mds/`、`cases/`、`ai-cases/`、`code/`、`docs/`、`tools/`、`nav/`、`.github/` 的 Markdown/HTML；排除构建产物和依赖目录。代码围栏、行内代码、HTML 注释、脚本正文中的示例不作为链接。
- `check_images.py`：检查 Markdown 图片、HTML 图片及指向图片的普通链接；缺失图片阻断，未引用和大文件只报告，不自动删除或压缩。
- `generate_catalog.py --check`：只读验证生成结果；缺失或过期时返回非零，并提示重新生成。
- `test_navigation_urls.cjs`：使用 Node.js 22 内置测试模块，验证 GitHub Pages 上正文进入 GitHub 排版视图、代码目录进入 tree 视图，以及离线/本地导航的相对路径和 `C#` 等特殊文件名。在线阅读不依赖 Pages 直接渲染 `.md` 文件。
- `test_navigation_interactions.cjs`：以可控计时验证全景节点单击延迟折叠、双击取消折叠并只打开一次，以及视图重绘时取消待处理点击；避免第一次点击重建 DOM 后吞掉双击。
- `test_navigation_controls.cjs`：执行导航页实际脚本，验证搜索去除首尾空格、组合筛选、六个模块折叠后保留筛选、切换模块取消待处理点击，以及触屏拖动防误触、移动双指缩放锚点、单指续拖和居中缩放。使用最小 DOM 适配器验证状态与计算，不代替真实浏览器的布局和触屏实测。
- 同一控件回归还验证分类/学习路径重绘后保留焦点、节点键盘激活不受触屏误触标记影响、方向键和 Home/End 遍历当前模块，以及快捷键忽略 Ctrl/Meta/Alt、输入框、可编辑内容、输入法组合和已处理的事件。实际 Tab 顺序、Enter/空格的浏览器默认行为、焦点环、滚动后可见性和键盘打开文档由 Playwright 另行验证。
- [浏览器回归](browser/README.md)：Playwright Test 自动运行 README 的 GitHub 展示，以及当前 checkout 的搜索筛选、全景、手机触屏和键盘操作；失败保留截图、trace、视频与报告，已纳入 CI。
- 外部 URL 不在离线门禁范围内，需另行验证网络可达性。
- `template/` 是创作模板，`tmp/`、`.cursor/` 是工作资料，不作为发布内容扫描。

带 `#` 的文件名必须写成 `%23`（如 `C%23语言.md`）；路径编码与锚点用 `#` 分隔后，检查器才会正确定位。

[generate_keywords.py](generate_keywords.py) 仍可单独生成关键词索引，但提交前应运行统一生成命令。

## 导航键盘操作

- 两页都可以用 Tab / Shift+Tab 切换控件，Enter / 空格操作筛选按钮；分类和学习路径更新结果后保留按钮焦点。
- 全景节点采用一个 Tab 入口；↑/↓ 按当前可见节点移动，Home/End 到首尾节点；→ 展开或进入第一个子节点，← 折叠或返回父节点；Enter/空格切换展开状态。
- 从节点按 Tab 可到“打开文档”，Enter 在新页阅读，再按 Tab 可操作展开/折叠及缩放控件；Shift+Tab 可以返回节点。带焦点节点会移入可见区域，避开底部操作面板。
- 全景的 `+` / `=`、`-` 缩放，`0` / `R` 重置；浏览器组合键和编辑输入不触发全景快捷键。

## 案例回归

[房间结算与退场排障](../../docs/结算排障验证.md#复跑命令)在 Check Markdown Format 中复跑 C++17、.NET 10、Node 22、Go 和 Python 示例。Go 使用竞态检测。回环只绑定本机，文件实验使用临时目录。

[小地图演练](../../docs/小地图验证.md#复跑命令)使用 Python 标准库，覆盖 12 组 48 项测试。逐帧交付步骤还会输出六帧回放的摘要。

[跨区活动运营实验](../../docs/跨区活动验证.md#复跑命令)覆盖换日、通知降级与数据补算等十组规则。Linux 日志测试需要可读的 `/proc/self/fd`，其他平台关闭写端后改名。

[活动热修与发布决策](../../docs/活动热修验证.md#复跑命令)在 Check Markdown Format 中分九步执行。版本组需要 Git，使用独立临时仓库演练分支、标签和合并。其余组使用 Python 标准库及 SQLite，不会发布真实活动。

[技能资源交付](../../docs/技能资源交付验证.md#复跑命令)在 Check Markdown Format 中分九步执行。构建组另起 Python 子进程，在临时目录验证预览、错误码、重复构建与旧包保护。

[战斗交互回放](../../docs/战斗回放验证.md#复跑命令)在 Check Markdown Format 中分八步执行。任务结算组还会用两个临时数据库重跑相同输入，核对从进场到领奖的整组输出。

[服务器故障恢复回归](../../docs/服务器故障恢复验证.md#复跑命令)使用临时 SQLite 文件和本机 TCP。Format Check 将房间、榜单、邮件、网络和积压拆为五步执行，任一步失败均阻断合并。

[支付、恢复、跨服与验收](../../docs/交易与验收验证.md#复跑命令)共四组独立测试，使用 Python 标准库和隔离临时数据库。验收示例的阻断样本预期退出码为 1，CI 运行单元测试核对该行为。

[补发与配置导出](../../docs/补发与导出验证.md#如何复跑)使用两组独立的 Python 测试。按复跑说明安装工作簿依赖并分别执行。两组测试由必需作业 `Check Markdown Format` 直接运行，任一步失败都会阻断合并。

[循环引用案例](../../cases/memory-leak-slg.md) 有独立 C++17 生命周期验证程序。CI 在 Ubuntu 下启用 AddressSanitizer、LeakSanitizer 与 UndefinedBehaviorSanitizer；使用 CMake 时也可在示例目录构建后执行 `ctest --test-dir build --output-on-failure`。

[网络同步示例](../../code/gamedevmind/2.技术能力/2.2.1.网络与通信/network_sync/README.md) 还会逐帧比较确定性状态，验证输入确认、过期快照与停止输入后的预测收敛；CI 同样通过 CTest 和 sanitizers 运行。示例通过不代表真实弱网与容量指标已达标。

[客户端只读渲染审计](../../code/gamedevmind/3.研发能力/3.1.3.客户端优化/render_audit/README.md) 的 .NET 10 核心回归已纳入 CI，验证引用身份、候选过滤、排序和快照隔离。Unity 2022.3 编译与场景只读集成回归在本地独立项目执行；这些正确性检查不代表 URP 真机提速已达标。

## CI 门禁

[数据库示例](../../code/gamedevmind/2.技术能力/2.2.2.数据库/README.md) 的 SQLite 回归在 Windows/Linux 执行；MySQL 事务契约以独立 InnoDB 和 Go race 验证。缺少真实服务配置时，CI 必须失败；备份恢复、复制与容量不在该正确性门禁中。

[服务端优化回归](../../code/gamedevmind/3.研发能力/3.2.3.服务端优化/README.md) 包含 Go 快照并发/真实 MySQL-Redis 集成，以及 C++17 锁序夹具。Go race 检查与依赖集成在独立 CI 服务中运行，C++ 启用 ASan/UBSan 和 timeout；失败阻断，但不代表产品容量、故障切换或长期无死锁。

- [check-links.yml](../../.github/workflows/check-links.yml)：内部链接与锚点。
- [format-check.yml](../../.github/workflows/format-check.yml)：检查器回归、文档与图片、案例回归。
- [generate-index.yml](../../.github/workflows/generate-index.yml)：生成一致性。
- [browser-regression.yml](../../.github/workflows/browser-regression.yml)：真实浏览器交互与 GitHub README 展示。

上述失败均返回非零，不使用忽略错误继续通过的配置。main 已启用 17 项必需检查与管理员约束，内容更新必须通过 PR；完整清单、正反向验证和维护流程见 [CI 门禁与 main 分支维护](../../.github/CI_MAINTENANCE.md)。

## README 最近提交维护

[update_readme_pr.py](update_readme_pr.py) 供 [update-readme.yml](../../.github/workflows/update-readme.yml) 每小时及手动执行，默认本地仅预览，工作流通过 `--apply` 写入固定的 `codex/auto-readme-updates` 分支。

```bash
python tools/check/update_readme_pr.py
python -m unittest discover -s tools/check -p test_readme_pr.py -v
```

- 仅维护 README 中一对 `<!-- COMMIT-START -->` / `<!-- COMMIT-END -->` 标记之间的区块。当前首页没有这对标记，因此正常执行会报告无变化，不重新添加首页区块，也不创建 PR。若将来需要启用此区块，应先通过普通 PR 加入成对标记；单边、重复或反向标记直接报错。
- 从最新 `origin/main` 读取 README 和最后五条有效非合并提交，不使用本地工作区内容；忽略本自动化和旧版机器人生成的最近提交更新，避免合并更新 PR 后无限产生自我更新。生成无时间戳，转义提交标题，保留区块外文本与换行。
- main 内容无变化时不提交、不创建新 PR，也不主动关闭现有 PR。有变化时只使用固定更新分支，已有开放 PR 则复用；同一目标内容和 head 不重复创建提交、PR 或 CI 调度。
- main 更新后重新以最新 main 的树生成内容，旧更新 head 和最新 main 都作为父提交；仅快进更新固定分支，不强推、不丢弃分支历史。若发现该分支有其他文件或生成区块外的人工修改，报错并保留现场；准备更新时 main 已变化也报错，下一轮从最新 main 重试。
- 工作流并发组固定且不取消正在运行的任务。失败不会被当作“无变化”；API 部分失败后可复用已写入的 head/PR，只补调度该 head 缺失的工作流，已失败的 CI 不会每小时自动反复重跑。

机器人 PR 仍遵守 main 的 17 项必需检查。[GitHub 的工作流触发规则](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow#triggering-a-workflow-from-a-workflow)规定，`GITHUB_TOKEN` 产生的 PR 运行可能需要人工批准，不能假设会自动无人值守完成；`workflow_dispatch` 是可直接触发运行的例外。因此脚本主动向更新分支调度 `check-links.yml`、`format-check.yml`、`generate-index.yml`、`browser-regression.yml`，产生当前 head 对应的全部检查，不伪造成功状态，也不自动审批或合并 PR。

仅更新任务具有 `contents: write`、`pull-requests: write`、`actions: write`，checkout 不持久化凭据，不需要另存 PAT 或管理员令牌。仓库 Actions 设置需允许 GitHub Actions 创建 PR；权限不足时会明确失败，不降级为直推或绕过。

[test_readme_pr.py](test_readme_pr.py) 已随现有 `Check Markdown Format` 必需任务执行，覆盖无变化、标记异常、标题转义/换行、真实 Git 日志去除机器人反馈、创建与复用 PR、main 前进、拒绝人工修改、CI 部分调度恢复和工作流权限契约。GitHub 写操作由 API 边界夹具验证；当前无标记路径另可在合并后手动执行工作流，核对真实无变化退出。

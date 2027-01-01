# Unity 原始回归包复核

[运行登记](../runtime_evidence.json)指向当前批次。历史批次保留在 [unity](unity/) 下，每个 ZIP 都有同名 JSON 清单。文件名依次记录运行编号、尝试次数和产物编号。仓库根目录执行 `python tools/check/unity_archive.py`，可离线校验所有批次的 ZIP、逐文件 SHA-256、主报告仓库、提交和通过状态。仅当前批次与知识库的展示报告逐项比对。

## 热更新编辑器依赖变更前后

| Demo 提交 | GitHub 作业 | 原始包 | 摘要清单 | Docs 锁快照 |
|---|---|---|---|---|
| 94c6bdf | [52517245508 / 1](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52517245508/job/162487587449) | [93,750 字节](unity/52517245508-1-18148475467.zip) | [15 份报告](unity/52517245508-1-18148475467.json) | [c43d7f1](https://github.com/gonglei007/GGFramework-Docs/blob/c43d7f1de2169f71a95d6ac660b39994534ab0d7/architecture/demo-dependencies.json) |
| 88323bb | [52533552491 / 2](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52533552491/job/162622298062) | [93,039 字节](unity/52533552491-2-18163827953.zip) | [15 份报告](unity/52533552491-2-18163827953.json) | [62b941e](https://github.com/gonglei007/GGFramework-Docs/blob/62b941eb3c3257ddb0122187b5cda7ab3a2ad7eb/architecture/demo-dependencies.json) |
| ae276be | [52540374255 / 1](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52540374255/job/162588376405) | [93,412 字节](unity/52540374255-1-18160698177.zip) | [15 份报告](unity/52540374255-1-18160698177.json) | [62b941e](https://github.com/gonglei007/GGFramework-Docs/blob/62b941eb3c3257ddb0122187b5cda7ab3a2ad7eb/architecture/demo-dependencies.json) |

[首次和末次运行之间的 Demo 变更](https://github.com/gonglei007/GGFramework-Demo/compare/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d...ae276be642656d422e6a85f956dfc37b4954e959)显示，热更新编辑器包改为固定提交 878615d。前一轮锁文件 SHA-256 为 `4bb6aee6ed33ce7ef05b9c6ac70d065ae9369b357533112638d7e6e7578c3bb4`。后两轮与 Docs 快照所指的 Demo 89420f8 使用同一份锁，SHA-256 为 `4bc45ca9cbad77ec940b74b47cc810f4ac2f6133ddc6e8cc14af4eeb1fb632ad`。

Demo 88323bb 的[首次作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52533552491/job/162551501123)在移除 CsAsync 后的 `player-smoke` 阶段以退出码 1 结束，日志显示未超时，未给出失败断言。同一提交的第二次尝试和仅补充验证文档的 ae276be 都通过了 Windows 端的 11 个阶段、协程回退的 6 个阶段及 Android ARM64 IL2CPP 构建。首次失败原因尚未确定。Android 证据仅覆盖构建，未在设备上运行。

## 候选资源复核

Demo 7fe58d2 在[主线运行 52559539096 / 1](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52559539096/job/162653236359)中增加了 `candidate.json`。[94,244 字节原包](unity/52559539096-1-18167353424.zip)和[16 份报告的摘要](unity/52559539096-1-18167353424.json)保留了这次变更。前述三个包按各自的 15 份报告清单验证，不补写新文件。

## 客户端启动恢复

[Demo c5bf0b0 的主线运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52584985746/job/162711663184)保留了增加独立启动恢复实验之前的[原始包](unity/52584985746-1-18175193067.zip)和[16 份报告清单](unity/52584985746-1-18175193067.json)。后续的 [Windows Player 启动恢复实验](../../../docs/工程专题/Unity客户端启动与退出恢复实测.md)另存 `boot.json`，当前报告随[完整回归](../../../docs/工程实践/GGFramework工程验证.md#完整回归)登记。历史包只核对当时的报告，不能把旧的正常启动检查当作新增故障实验。

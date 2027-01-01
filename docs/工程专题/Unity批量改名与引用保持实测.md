# Unity 批量改名与引用保持实测

[工程专题](README.md) · [编辑器开发](../../mds/4.生产能力/4.2.1.编辑器开发.md#怎样确认互换后没有绑错材质) · [技能资源生产与交付](技能资源生产与交付.md) · [冲突案例](../../cases/rename-preview.md) · [运行记录](../工程实践/GGFramework工程验证.md#批量改名与引用保持)

**两个文件名还在，怎么判断材质有没有绑反？** 一个预制体有两个材质槽，开始时槽 0 用 A.mat，槽 1 用 B.mat。交换的是文件名。完成后，槽 0 应该跟着原来的材质去 B.mat，槽 1 去 A.mat。只数文件或只查空引用都会漏掉两槽互换的错误。

## 先确定改动对象

如果只改策划看到的逻辑名，先做[清单预览与撤销](../技能资源交付验证.md#改名预览)，保留稳定 ID 即可。这里要改 Unity 工程内的实际文件名。实验创建两个材质和一个占位材质 Held，保存带 MeshRenderer 的预制体。提前记录每份材质和预制体的 GUID，之后不重写材质槽。

| 提交前的请求 | 为什么拦截 | 检查什么 |
| --- | --- | --- |
| New、new | 同一批目标忽略大小写后重名 | 没有一次移动 |
| New、Held | 第二项占用批外资源 | 第一项未改，Held 仍是原 GUID |
| B、A | 两个目标都由本批让出 | 先暂存，腾空后再落位 |

两个临时名 T0、T1 也要检查文件、目录和 .meta 占用。每步通过 `AssetDatabase.MoveAsset` 移动，移动前确认源 GUID 和目标空闲，成功才登记逆操作。先 A → T0，再 B → T1，可避免直接覆盖 B。

## 失败后如何判断恢复成功

把故障放在 T0 → B 完成之后。此时原 A 已占用 B 的位置，原 B 还在 T1。若先把 T1 放回 B，就会再次遇到占用。实际恢复顺序是 **B → T0、T1 → B、T0 → A**。如果逆向目标被其他人占用，停止并保留现场，不强行覆盖。

2026-12-30 · Windows Editor · Unity 6000.7.0f1 · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) · [原始记录](../工程实践/验证记录/Unity-Rename.json)

| 进程 | 观测 | 原 A / 原 B | 累计移动 |
| --- | --- | --- | --- |
| 1 | 保存 | A / B | 0 |
| 1 | 重名 | A / B | 0 |
| 1 | 占用 | A / B | 0 |
| 1 | 中断 | B / T1 | 3 |
| 1 | 回滚 | A / B | 6 |
| 2 | 重开 | A / B | 6 |
| 2 | 互换 | B / A | 10 |
| 3 | 再开 | B / A | 10 |

表中省略 .mat，累计移动包含逆操作。每次都重新导入预制体，逐槽解析材质的 GUID。第 2 个进程先确认回滚已落盘，再完整执行四次移动。第 3 个进程重开同一工程，确认两个槽位跟着原资源走，临时名和对应 .meta 都不再存在，最后删除实验目录。

## 复现与排查

1. 按 [Demo 复现说明](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/editor-rename.md#复现)在独立检出运行三个进程。[实验源码](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/unity_project/Assets/FrameworkShowcase/Editor/RenameProbe.cs)只操作新建的随机目录。[运行校验器](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/tools/ci/rename_probe.py)逐次比对运行标识、目录 GUID 和前一进程已保存的记录。
2. 若冲突后移动数增加，先查整批预检是否在写入前结束。若中断后路径不对，按 `steps` 倒查最后一次成功移动。若路径正确但画面不对，逐行比对 `slot0 == left`、`slot1 == right` 和 `occupied == reserved`。不要先手工重绑，这会掩盖原始故障。
3. 在知识库运行 `python tools/check/rename_evidence.py` 从原始记录复算表格，再用 `python -m unittest discover -s tools/check -p test_rename_evidence.py` 验证错绑、漏回滚和串用作业会被拒绝。更新归档见[维护说明](../../tools/check/README.md#更新批量改名记录)。

## 验证边界

适用于同目录、主资源一对一的文件改名。测试的是可捕获的异常和正常退出后的重开。逆操作栈在内存中，不能据此承诺断电、进程强杀或多人并发下的恢复。若要支持崩溃恢复，需要在改动前持久化计划，重启后按 GUID 和实际路径逐项对账，再决定继续或回退。

字符串路径、外部索引、Addressables 地址和子资源标识需要另验。若文件名不变而内容被覆盖，改查[资源导入与错误恢复](Unity资源导入与错误恢复实测.md)中的字节、像素和预制体绑定。

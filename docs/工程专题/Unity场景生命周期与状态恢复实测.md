# Unity 场景生命周期与状态恢复实测

[工程专题](README.md) · [游戏引擎功能系统](../../mds/4.生产能力/4.1.3.引擎的基本功能系统.md#场景系统) · [小地图点选与切场验收](小地图点选与切场验收.md) · [运行记录](../工程实践/GGFramework工程验证.md#场景生命周期与状态恢复)

**回到 A 房间，为什么角色带着 B 的血量？** 先看两次离场保存的值。A 离场有 95 点，B 离场有 90 点。再次进入 A 时，95 表示正确恢复，90 提示读了最近一次离场值，100 提示走了新建分支。只看画面中角色能动，三种情况很难区分。

## 回访时读到了什么

2026-12-28 · Windows x64 Mono Development · Unity 6000.7.0f1 · D3D11。[主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52238716021/job/161543237589) · [逐次记录](../工程实践/验证记录/Unity-Lifecycle.json) · [场景脚本](https://github.com/gonglei007/GGFramework-Demo/blob/2f7206ed1f9b4910c24d08a093508dea06e01c24/unity_project/Assets/FrameworkShowcase/LifecyclePlayer.cs) · [角色脚本](https://github.com/gonglei007/GGFramework-Demo/blob/2f7206ed1f9b4910c24d08a093508dea06e01c24/unity_project/Assets/FrameworkShowcase/LifecycleActor.cs) · [Demo 校验器](https://github.com/gonglei007/GGFramework-Demo/blob/2f7206ed1f9b4910c24d08a093508dea06e01c24/tools/ci/lifecycle.py)

两个逻辑房间使用同一份 `PerformanceRoom` 模板，每次都重新加载。全程只创建一个角色。第 n 次入场后让角色向右移动 n 个单位，生命值减少 5n。这样每次保存的结果都可由入场值复算。

| 轮次 | 房间 | 租用序号 | 入场 (X, HP) | 离场 (X, HP) | 来源 |
| --- | --- | --- | --- | --- | --- |
| 1 | A | 1 | (0, 100) | (1, 95) | 初始值 |
| 1 | B | 2 | (0, 100) | (2, 90) | 初始值 |
| 1 | A | 3 | (1, 95) | (4, 80) | 回访恢复 |
| 2 | B | 4 | (0, 100) | (4, 80) | 初始值 |
| 2 | A | 5 | (0, 100) | (5, 75) | 初始值 |
| 2 | B | 6 | (4, 80) | (10, 50) | 回访恢复 |

读表时先看第 3 次和第 6 次。入场值应分别等于第 1 次和第 4 次的离场值。再看第 4 次，B 在上一轮离场时还剩 90 点生命，新一轮必须从 100 开始。这一行专门检查新局是否误接续旧局。

## 一次切场，三类责任

1. **宿主管理加载和卸载。** 等待 Additive 加载成功，选择新活动场景。退出时先处理角色，再让宿主成为活动场景，最后等待卸载完成。六条 `events` 均为 `LRHU`，对应加载回调、切到房间、切回宿主、卸载回调。每次加载多一个场景，卸载后回到基线，原房间根对象失效。这里的顺序来自脚本主动切换活动场景。
2. **存档保存值。** 宿主每轮创建一张按房间键索引的表。离场时把位置与生命序列化为 JSON，随后才归还角色。回访先反序列化并写入，再激活。若同一模板可创建多个房间，用场景名做键会覆盖另一间房的存档。
3. **对象池管理实例。** 角色禁用时退订广播，清掉坐标、生命和命中计数，移回宿主保管。再次租出时换一个序号。旧命令携带上次的序号，闲置时由禁用状态拦截，重新激活后由序号拦截。若回调在执行时才读取当前序号，就失去了判断依据。

六次激活各收到一次广播，六次回收后再广播均无响应。闲置时拒绝六次旧命令，重新租出后拒绝五次。第一次租出没有前任，首行的 `staleBlocked=false` 属于预期。遇到残留订阅，另看[窗口退出后仍收到刷新事件](../../cases/event-after-exit.md)。

`actorEvents` 中 A、S、X 分别代表 Awake、Start、OnDestroy，各一次。E 和 D 分别代表 OnEnable 与 OnDisable，各六次。把每次租用的初始化写进 Start 会漏掉后五次。清池后等待一帧，原角色已销毁，池计数与宿主播报事件的订阅数都为零。

## 怎样复跑和定位错误

- 按 [Demo 构建与复现步骤](https://github.com/gonglei007/GGFramework-Demo/blob/2f7206ed1f9b4910c24d08a093508dea06e01c24/documents/player-lifecycle.md#复现)重建同一提交的 Windows Player。在 Demo 根目录执行 `python tools/ci/lifecycle.py --output ./output/rooms-01`，每次换新目录。检查 `public/lifecycle.json`。没有报告时查 `lifecycle-private/player.log`。
- 若 `rootGone` 失败，分别查房间根引用、场景卸载和池对象存活。若 `created` 增大，查归还时角色的场景归属。若 `idleHits` 非零，查退订。回访数值错但 `sameInstance` 正常时，先查存档键和保存时机。
- 在知识库根目录执行 `python tools/check/lifecycle_evidence.py` 复算表格，再执行 `python -m unittest discover -s tools/check -p test_lifecycle_evidence.py`。反例会把别的房间的值写进入场记录，同时修正离场扣血，检查门禁能否识别串档。[同轮归档复核](../../tools/check/README.md#更新场景生命周期记录)还核对来源和步骤。

## 适用边界

适合单进程、串行切场、需要保留关卡局部状态的玩法。低频对象可直接销毁重建，保留同样的存档规则。频繁复用时才值得承担清理字段、管理订阅和租用序号的成本。

本次旧命令由脚本主动重放，状态只保存在内存中。没有验证并发加载取消、网络乱序、进程重启、磁盘存档迁移和移动设备。对象引用失效也不能证明所有纹理或原生内存已经释放。关注帧耗和资源变化时，另看[场景与渲染对照](Unity客户端性能与渲染实测.md)。

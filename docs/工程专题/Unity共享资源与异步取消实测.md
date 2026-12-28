# Unity 共享资源与异步取消实测

[工程专题](README.md) · [游戏引擎支撑与扩展系统](../../mds/4.生产能力/4.1.4.引擎的其它系统.md#共享图标何时可以卸载) · [小地图点选与切场验收](小地图点选与切场验收.md) · [运行记录](../工程实践/GGFramework工程验证.md#共享资源与异步取消)

**地图关了，任务栏还能显示同一份任务信息吗？** 如果关闭地图时直接销毁对象，任务栏会拿着失效的引用。如果为了保险永不释放，反复进出又会积累资源。要区分这两种故障，需要在第一位使用方退出后读一次数据，再检查最后一位退出后的对象。

[关闭地图后任务图标消失](../../cases/shared-icon.md)用图标演练归还规则。本次让地图和任务栏作为两个逻辑使用方，在 Windows Player 中共享一份文本配置。文本内容可以直接比对，也方便分开观察包内原件和运行时副本。

## 两种释放顺序

2026-12-28 · Windows x64 Mono Development · Unity 6000.7.0f1 · D3D11。[主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52288354041/job/161710122492) · [分组记录](../工程实践/验证记录/Unity-Leases.json) · [Player 脚本](https://github.com/gonglei007/GGFramework-Demo/blob/d47ff944a84cddf9b4278807b558399c0edbd0a3/unity_project/Assets/FrameworkShowcase/LeasePlayer.cs) · [Demo 校验器](https://github.com/gonglei007/GGFramework-Demo/blob/d47ff944a84cddf9b4278807b558399c0edbd0a3/tools/ci/leases.py)

| 先归还 | 异步读取 | 地图 / 任务栏回调 | 已取消 / 旧组回调 | 持有数 | 最终缓存 |
| --- | --- | --- | --- | --- | --- |
| 地图 | 2 | 1 / 1 | 0 / 0 | 2 → 1 → 0 | 0 |
| 任务栏 | 2 | 1 / 1 | 0 / 0 | 2 → 1 → 0 | 0 |

每轮的两次读取分别属于旧批次和新批次。新批次显式排入一项资源请求，地图、任务栏和一个临时使用方都等待这项请求。临时使用方在交付前取消，另外两方各获得一次回调，指向同一个运行时副本。这个结果不能用来推断任意两次加载都会自动合并。

**第一位使用方重复归还后**，等待一帧，持有数仍为 1。另一方从同一个对象读到[样例中的完整文本](https://github.com/gonglei007/GGFramework-Demo/blob/d47ff944a84cddf9b4278807b558399c0edbd0a3/unity_project/Assets/FrameworkShowcase/ResourceGroups/Fixtures/group-shared.txt)。**最后一位归还后**，等一帧再看，缓存条目和持有数归零，副本销毁。此时包内原件仍可读。释放加载器后，才观察到原件、主包和依赖包都失效。

## 如何稳定复现迟到结果

不要靠放慢电脑碰运气。让旧批次在读完后暂停交付，等同名新批次已经发布，再放行旧结果。两轮均应看到 `RCXNL`。

| 记录 | 实际动作 | 应排除的故障 |
| --- | --- | --- |
| R | 本地 AssetBundle 异步读完，暂存旧副本 | 只测了未发起的请求 |
| C | 清理旧组，重新使用相同组名和资源键 | 旧等待者被错误沿用 |
| X | 新读取已发起，单独取消一个等待者 | 连带取消仍需要结果的使用方 |
| N | 发布新副本，核对对象身份和两份持有 | 同名但实际交付了两份副本 |
| L | 交付迟到的旧副本，下一帧再查缓存 | 旧副本泄漏，或覆盖当前条目 |

这里主动延迟的是交付。实验观察到旧等待者和旧批次完成回调均为零，迟到副本被销毁，当前条目仍指向新副本。仅检查回调次数无法证明旧对象已清理。

## 选择谁来释放

- **只在当前调用内读值**时可以借用。需要跨帧保留时，每个使用方分别调用 `AcquireAsset` 并保管返回的句柄。获取和发起加载是两件事，当前例子用 `Add` 与 `Start` 启动批次。
- **单个视图关闭**时只释放自己的句柄。交付前调用 `Dispose` 撤销这次等待，交付后调用则归还这次持有。清整个组会影响组内其他使用方，适合整个作用域失效的情况。
- **运行时副本**交给 [ResourceGroups preview.5](https://github.com/gonglei007/GGFramework-GGResource/blob/0265c13c0452558528062a124bb1bd9d6a4c137c/GGResource/Packages/com.gonglei.ggframework.ggresource.groups/Runtime/ResourceGroups.cs)，本例显式设置 `ownsLoadedAssets: true`。复制增加了分配成本，换来清晰的销毁时点。直接借用导入资产时应让[包加载器](https://github.com/gonglei007/GGFramework-GGResource/blob/666856737c5a4653ebd8dcea181aae4edcd69c79/GGResource/Packages/com.gonglei.ggframework.ggresource.nativebundles/Runtime/NativeBundleLoader.cs)保管原件。其他加载路径见 [GGFramework 资源管理实践](../工程实践/GGFramework资源管理实践.md#异步加载与释放责任)。

## 复跑与定位

1. 按 [Demo 复现步骤](https://github.com/gonglei007/GGFramework-Demo/blob/d47ff944a84cddf9b4278807b558399c0edbd0a3/documents/player-leases.md#复现)构建示例包和 Win64 Player。在 Demo 根目录运行 `python tools/ci/leases.py --output ./output/leases-01`，每次使用新目录。失败先查 `leases-private/player.log`。
2. 查看 `public/leases.json`。取消后仍收到结果，先查 `pending`、`cancelled` 和 `obsolete`。若新视图拿到旧数据，查 `current` 与 `oldGone`。若第二位使用方读不到配置，查 `remaining`、`survivor` 和加载器释放时机。
3. 在知识库根目录运行 `python tools/check/lease_evidence.py` 重算表格。运行 `python -m unittest discover -s tools/check -p test_lease_evidence.py` 注入错误顺序、重复回调、过早销毁和缓存残留。按[归档核验步骤](../../tools/check/README.md#更新共享资源与异步取消记录)核对提交、作业、摘要和时间顺序。

**验证边界**　验证了本地包异步读取、主线程回调、逻辑取消和对象存活。未统计物理磁盘访问，也未测试中止远端下载、图集子资源、真实 UI 绘制、移动真机或 GPU 内存回落。若实际故障是切场后旧命令仍生效，另看[场景与角色复用实测](Unity场景生命周期与状态恢复实测.md)。

# GGFramework 工程验证

[工程专题](../工程专题/README.md) · [六篇实践导读](GGFramework.md) · [Demo 首页](https://github.com/gonglei007/GGFramework-Demo)

从一个可观察的问题出发，先预测结果，再用 Demo、源码和日志复核。GGFramework 由本知识库作者维护。以下步骤只对应表中指定的版本。

## 先选版本

| 要复现什么 | 固定依据 |
|---|---|
| 从登录到连续重玩 | [五条路径与逐条断言](../工程专题/GGFramework完整业务流程与真机验证.md)，区分后台模拟和系统行为 |
| 图没变但来源变了，旧审批还能用吗 | [候选资源复核与交付隔离](#候选资源复核与交付隔离)，核对内容、来源和真实包内文件 |
| 交付前确认哪些预制体受改稿影响 | [资源依赖与交付验收](#资源依赖与交付验收)，对照静态依赖、实际绑定与交付清单 |
| 改名后担心引用失效 | [批量改名与引用保持](#批量改名与引用保持)，检查冲突、回滚与重开后的引用 |
| 换会话后旧页面仍在响应 | [实现替换与作用域隔离](#实现替换与作用域隔离)，逐页核对订阅与清理顺序 |
| 换回旧图后预制体仍显示新图 | [资源导入与错误恢复](#资源导入与错误恢复)，核对源文件、导入结果和引用 |
| 重进后收到旧的登录结果 | [插件初始化与回调隔离](#插件初始化与回调隔离)，核对会话、操作与宿主退出 |
| 关闭地图后任务栏也丢失配置 | [共享资源与异步取消](#共享资源与异步取消)，核对等待者、持有数与迟到结果 |
| 回到旧房间后位置或血量不对 | [场景生命周期与状态恢复](#场景生命周期与状态恢复)，核对房间键和角色租用序号 |
| 提示音被打断或切场后无声 | [声音并发与切场释放](#声音并发与切场释放)，核对声部游标和片段归属 |
| NPC 失去目标后还在走 | [游戏 AI 寻路与目标恢复](#寻路与目标恢复)，核对路径与角色位移 |
| 顶墙时区分角色回退与镜头收近 | [角色碰撞与镜头恢复](#角色碰撞与镜头恢复)，对照两种物理查询与实际画面 |
| 断线后确认奖励是否到账 | [结算断线联调](#结算断线联调)，独立服务端进程与同一 Windows Player |
| 核对 Android 打包或接入手机 | [Android 构建与真机验证](#android-构建与真机验证)，ARM64 IL2CPP 开发包，设备待测 |
| 复核四类作用域和完整 CI | [完整回归](#完整回归)中的宿主提交，Unity 6000.7.0f1、Windows x64 Mono、Groups preview.5。下方保留 preview.4 的手工操作记录 |
| 原版九项任务与分批复测 | [Demo d20207c](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/README.md)，Unity 6000.7.0f1，Core v0.4.0-preview.3，见[依赖锁](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/unity_project/Packages/packages-lock.json) |
| 早期六篇专题的源码与手工操作 | [e2a7586、Core v0.3.0、Unity 6000.3.13f1](GGFramework.md#固定源码基线) |
| 首次六仓自动化与历史门禁 | [6fba3a3 及各仓独立提交](GGFramework自动化回归与CI.md)，保留原始测试数量和适用范围 |

直接打开 Demo 默认分支可能看到更新的菜单或依赖。下面的运行入口默认复现完整回归。重现分批复测时改用表中 d20207c。菜单操作和脚本断言分别列出，自动化通过不等于逐项手动点过。

## 运行入口

在新目录按下方命令检出并固定提交。手工体验时打开 unity_project，等待包解析完成，在非播放状态选择 **GGFramework → Demo → Build Sample Bundles**，再点 **Play Showcase**。先用离线入口进入大厅，联机任务返回启动页切换模式。联机示例使用本机回环服务。

```powershell
git clone https://github.com/gonglei007/GGFramework-Demo.git
Set-Location GGFramework-Demo
git checkout --detach 3bbbda9668a1ab2d7ac0aa769851d5afb8083b42
```

## 从持有到退出

这次手工验证使用 [Groups preview.4](https://github.com/gonglei007/GGFramework-GGResource/commit/23666d35260333ef1fb18737ce052e4328cac673) 和 ClientRuntime 0.1.3，见[当时的依赖锁](https://github.com/gonglei007/GGFramework-Demo/blob/5a9d83aa5654d0bc0da3f8dcfacd8d9a9db61ccd/unity_project/Packages/packages-lock.json)。此前[宿主升级](https://github.com/gonglei007/GGFramework-Demo/commit/1b265e7fcd4bd002af51fa4ddec47c1f2ae7c4f6)后，页面从 `SessionContext` 创建子作用域，房间通过 `stage.Context` 登记清理。借用上下文的代码只管理自己取得的资源。复现时对齐[当前实验依赖锁](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/unity_project/Packages/packages-lock.json)，不要混用旧版调用。

历史对照　[Groups preview.2](https://github.com/gonglei007/GGFramework-GGResource/commit/0050ea65f884653c3aaff5157ebef7075a422f11) 在 [48d57f3](https://github.com/gonglei007/GGFramework-Demo/blob/48d57f3297e301c47c0d4cf46ea1644a66630cb7/documents/resource-groups-showcase.md) 接入，锁解析为 `0050ea6`。[Docs 版本矩阵](https://github.com/gonglei007/GGFramework-Docs/blob/main/architecture/dependency-graph.md#demo-独立包与兼容代码)跟踪最后一次锁变更。[f5d3a9b](https://github.com/gonglei007/GGFramework-Demo/blob/f5d3a9b5ee4392d4401a6b55e33e6184e1395d17/documents/client-startup-showcase.md#四类资源作用域)增加四类资源作用域，沿用同一份锁。排查引用泄漏时，同时记录宿主提交、锁和场景。

1. **区分借用与持有**　在资源管理页连续获取同一配置两次，再各释放一次，计数应为 1 → 2 → 1 → 0。`FindAsset` 只借用，重复读取不会延长生命周期。`AcquireAsset` 取得独立句柄，持有方负责归还。旧式按名释放不能替代句柄归还。两个并发特效可以共用一份 Prefab 持有，实例数不能当作资源引用数。
2. **核对页面和窗口**　在“客户端运行期”看共享徽标，初始三份分别来自全局、当前账号和可见页面。进入背包、打开详情、返回主页，徽标仍为 3。旧页面卡片和所属窗口应清理，重复进入同页不能增加持有。
3. **模拟切场失败与取消**　进入训练场后徽标为 4。准备另一个场景时原场景与候选会短暂共存，计数为 5。失败或取消后回到 4，训练场卡片仍可读。同名重试成功也回到 4，但这次应释放旧卡片。先检查引用归零，再跨帧检查 Unity 对象销毁。
4. **换号并退出**　从背包退出账号并留在大厅，旧页面、窗口、场景和账号卡片清理，新会话共享同一枚徽标，计数回到 3。关闭大厅再检查最后一份持有。结合[作用域代码](https://github.com/gonglei007/GGFramework-Demo/blob/f5d3a9b5ee4392d4401a6b55e33e6184e1395d17/unity_project/Assets/FrameworkShowcase/ResourceGroups/FrameworkShowcase.ResourceScopes.cs)区分全局、账号、页面和场景四种归属。

**对照两次实跑**　[48d57f3 的作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/50616415738/job/156184301566)与 [f5d3a9b 的作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/50644853583/job/156277265093)均通过完整 11 阶段。Editor 和 Player 冒烟从 137、136 项增至 139、138 项，单轮退出从 43 项增至 44 项，启动各从 33 项增至 41 项。对比的是固定宿主的断言范围，无法据此判断性能改善或移动端兼容性。

## 按问题验证

以下九项的“固定版操作与依据”保留 d20207c。新版用相同观察对象对照[完整回归](#完整回归)中的阶段，资源取得和交接细节见[从持有到退出](#从持有到退出)。

- [状态与复用](#状态与复用) · [设计模式](../../mds/1.基础能力/1.2.1.设计模式.md)
- [资源引用](#资源引用) · [内存管理](../../mds/1.基础能力/1.1.6.内存管理.md)
- [启动与退出](#启动与退出) · [客户端底层通用系统](../../mds/3.研发能力/3.1.1.客户端底层通用系统.md)
- [取消与重连](#取消与重连) · [客户端网络系统](../../mds/3.研发能力/3.1.4.客户端网络系统.md)
- [页面与窗口](#页面与窗口) · [UI系统](../../mds/3.研发能力/3.1.6.UI系统.md)
- [特效租约](#特效租约) · [渲染与特效](../../mds/3.研发能力/3.1.5.渲染与特效.md)
- [身份切换](#身份切换) · [用户与帐号系统](../../mds/3.研发能力/3.3.5.用户与帐号系统.md)
- [本地版本回退](#本地版本回退) · [产品热更新](../../mds/6.运营能力/6.2.3.产品热更新.md)
- [构建与回归](#构建与回归) · [DevOps](../../mds/4.生产能力/4.3.3.DevOps.md)

### 状态与复用

金币为零时被拒绝，发布一次后重试。退订再发布，确认值不变。归还对象再借出，比较实例 ID。

**判断**　同一对象复用时需重置业务状态。还要验证重复退出后没有残留订阅。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/showcase-guide.md) · [返回设计模式](../../mds/1.基础能力/1.2.1.设计模式.md#延伸实践)

### 资源引用

资源管理页加载同一配置两次，再释放两次。引用应为 1 → 2 → 1 → 0。换到另一个组，检查独立持有的资源。

**判断**　引用归零说明对应缓存清理。真实峰值要用目标设备的内存快照验证。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/resource-groups-showcase.md) · [返回内存管理](../../mds/1.基础能力/1.1.6.内存管理.md#延伸实践)

### 启动与退出

[当前 Windows Player 的九次启动观测](#启动依赖与退出恢复)

启动时暂扣资源回调，取消后重试，再送达旧结果。进入大厅、切场、退出并重开，核对每个阶段的拥有者。

**判断**　失败的尝试清理自己的资源。旧回调不得覆盖新尝试，公共服务不应被误清。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/client-startup-showcase.md) · [返回客户端底层通用系统](../../mds/3.研发能力/3.1.1.客户端底层通用系统.md#延伸实践)

### 取消与重连

HTTP 页观察 503 的取消与重试。对照自动冒烟中的在途取消和旧 HTTP 超时。再让回环 WebSocket 断线并重连，核对会话与旧推送。

**判断**　503 是已收到的错误响应，超时是等待未完成。只读资料请求的恢复不能外推到支付重试。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/websocket-showcase.md) · [返回客户端网络系统](../../mds/3.研发能力/3.1.4.客户端网络系统.md#延伸实践)

### 页面与窗口

UI 导航进入背包并打开详情，返回主页。点击「启动加载并切页」，观察旧页面结果被丢弃。再从「开始体验」进入新版 GGUI 的独立 UGUI 场景。

**判断**　分别核对窗口归属、代次和输入。独立场景的验证范围见 [UGUI 操作说明](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/ugui-showcase.md)，不能据此声称全部旧界面已迁移。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/page-generation-showcase.md) · [返回UI系统](../../mds/3.研发能力/3.1.6.UI系统.md#延伸实践)

### 特效租约

播放命中火花，提前停止再播放，比较实例 ID。在播放中和加载中分别卸载特效场景。

**判断**　停止后可以入池，卸载后活动和闲置实例均应清理，预制体租约归还。旧停止命令不能干扰新播放。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/effects-showcase.md) · [返回渲染与特效](../../mds/3.研发能力/3.1.5.渲染与特效.md#延伸实践)

### 身份切换

先在用户页注入登录失败再重试。联机进入运行面板，选择「切换账号并返回启动」，检查房间和会话已释放，再让旧刷新响应返回。

**判断**　本机使用单个模拟帐号。验证会话失效与客户端保留范围，跨真实帐号的资产隔离、渠道授权与验单需另测。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/client-startup-showcase.md) · [返回用户与帐号系统](../../mds/3.研发能力/3.3.5.用户与帐号系统.md#延伸实践)

### 本地版本回退

生成 Bundle 后在资源管理页执行「验证热更切换与回退」。确认 v1 可读，激活 v2 并保留 v1，损坏 v3 被拒绝后仍读 v2，丢失 v2 时恢复读取 v1。

**判断**　这是回环 HTTP 与本地 Bundle 切换。不能替代生产签名、CDN 灰度、全量依赖原子提交、脚本与存档兼容测试。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/showcase-guide.md) · [返回产品热更新](../../mds/6.运营能力/6.2.3.产品热更新.md#延伸实践)

### 构建与回归

核对提交和依赖锁，从新输出目录运行下方脚本。逐项对照阶段、退出码、报告和关键断言，再检查 Player。

**判断**　Editor、Player、离线与联机需要分别记录。GameDevMind 的文档 CI 不会执行 Demo 的 Unity 作业。Android 开发包的校验只关联这项构建实践。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/showcase-verification.md) · [返回DevOps](../../mds/4.生产能力/4.3.3.DevOps.md#延伸实践)

## 失败对照

[五组 EditMode 对照与两组服务端复现](../工程专题/失败案例与反向验证.md)把错误实现保留在测试中，逐一核对症状与修复结果。五项 Unity 测试已计入 Edit Mode，总数不另加十条观测。

## 跨模块综合案例

从[固定版复现步骤](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/cross-module-regression.md)进入。先根据故障点选案例，再从[完整回归](#完整回归)取同一次运行的 Editor 与 Windows Player 记录。每端的 127 条都已包含在启动和冒烟结果中。

| 案例 | 最后一个要检查的状态 | 每端证据 |
|---|---|---|
| [重连补拉还没到，玩家已经换号](../../cases/reconnect-session-boundary.md) | 换号后本地会话离线，旧订阅归零，重复退出释放最后一份徽标 | startup · `Recovery boundary` 8 条 |
| [两次断线后，资料能重读，支付能重发吗](../../cases/refresh-replay-boundary.md) | 资料可重试，模拟支付各投递一次，恢复轮次不变 | startup · `Recovery faults` 10 条 |
| [热更候选失败后，旧表和 Lua 还能一起用吗](../../cases/hot-release-fallback.md) | 候选被拒绝后表仍可读，旧虚拟机仍能调用 | smoke · `Release` 109 条 |

**本地反例与复测**　独立副本首次启动遇到 100 秒看门狗超时，首次冒烟在 `Hit particles emit` 超时。未调整超时和断言，重跑后 Editor 启动 72 项、冒烟 152 项全部通过。另在临时副本将延迟回复错误地标为新连接，触发 `Late reply escaped: Logout`，恢复后启动 72 项再次通过。同步主线的 10 条重试等待断言与 2 条 Lua 检查后，换号释放了启动数据，紧接着验证关闭时发生空引用。改为单独加载大厅，先确认资源存活再关闭，本地复测通过启动 82 项和冒烟 154 项。以上为调试过程，未计入下表。

### 支付请求重放

对照 [6.3.2 支付与变现](../../mds/6.运营能力/6.3.2.帐号与支付.md)。回环服务分别返回 401 与 503，核对支付请求计数、刷新次数、资料读取次数、连接状态和积分。只约束客户端投递，真实渠道、验单与发货需单独验收。

### 配置与脚本激活

对照 [4.2.3 游戏数据文件](../../mds/4.生产能力/4.2.3.游戏数据文件.md)。拒绝表结构和取消激活后，从当前表目录读取 `1,20`，再验证现有 ToLua 会话中 `Grant(7)` 返回 14。另测表、Bundle 和 Lua 跨组升级、离线重开与整组回滚，未注入断电或并发读写。

## 复现自动化

使用 GitHub Actions 时按[一次性 runner 步骤](GGFramework自动化回归与CI.md#复核当前-demo)检查队列、运行编号和注销状态。本地独立执行时关闭该副本的编辑器，在 Demo 仓库根执行。替换为本机编辑器与 Python 路径，输出目录每次新建。需要已激活的 Windows 编辑器和对应的 Windows Mono 构建支持。脚本会构建资源与 Player，使用单独的干净检出运行。

```powershell
$results = Join-Path (Split-Path $PWD.Path -Parent) ("demo-results-" + [guid]::NewGuid())
./tools/ci/Invoke-UnityRegression.ps1 -RepositoryRoot $PWD -OutputRoot $results -UnityEditor 'E:/UnityEditors/6000.7.0f1/Editor/Unity.exe' -PythonExecutable (Get-Command python).Source
```

验证时始终使用同一提交的契约、执行器和校验器。以下链接仅对应 d20207c 的分批复测。核对 [11 阶段契约](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/ci/unity-regression.json)、[执行器](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/tools/ci/Invoke-UnityRegression.ps1)和[报告校验](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/tools/ci/verify_results.py)。用本次输出的 public/results.json 检查提交与阶段，失败时先看 public/failure.json 与本地日志。私有日志可能含本机路径与许可证信息，不直接上传。

## 完整回归

2026-12-30（北京时间结束），Windows x64 Mono，Unity 6000.7.0f1，系统 Microsoft Windows 10.0.26300。以 [Demo 3bbbda9](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/.github/workflows/unity-regression.yml) 运行[第 1 次尝试](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/attempts/1)。本机一次性 runner 连续通过 Windows 端的 11 个阶段，另在独立检出中完成[协程回退](验证记录/Unity-Coroutine.json)的 6 个阶段，再完成[性能与渲染对照](#性能与渲染对照)、[结算断线联调](#结算断线联调)、[角色碰撞与镜头恢复](#角色碰撞与镜头恢复)、[游戏 AI 寻路与目标恢复](#寻路与目标恢复)、[声音并发与切场释放](#声音并发与切场释放)、[场景生命周期与状态恢复](#场景生命周期与状态恢复)、[共享资源与异步取消](#共享资源与异步取消)、[插件初始化与回调隔离](#插件初始化与回调隔离)、[资源导入与错误恢复](#资源导入与错误恢复)、[实现替换与作用域隔离](#实现替换与作用域隔离)、[批量改名与引用保持](#批量改名与引用保持)、[资源依赖与交付验收](#资源依赖与交付验收)、[候选资源复核与交付隔离](#候选资源复核与交付隔离)和[启动依赖与退出恢复](#启动依赖与退出恢复)，随后通过 [Android 构建检查](#android-构建与真机验证)。[契约](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/ci/unity-regression.json) · [依赖锁](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/unity_project/Packages/packages-lock.json) · [脱敏结果](验证记录/Unity-Demo.json)

当前锁定 WebSocket preview.4、资源分组 preview.5、UGUI preview.6 和 Outbox preview.2。Editor 和 Player 冒烟均核对队列溢出、写入冲突、淘汰后的旧确认以及重启后的顺序恢复。表中只列本轮结果。

**依赖复核**　[Docs 固定快照](https://github.com/gonglei007/GGFramework-Docs/blob/61a06382c2b389015304153ed4a937309526be6a/architecture/demo-dependencies.json)列出 Demo 安装的 34 个框架包、33 条包间依赖。9 个内嵌内存包可按 `ownerRevision` 追溯维护仓提交。快照对应 [Demo 89420f8](https://github.com/gonglei007/GGFramework-Demo/commit/89420f8951748efe24b0e1f4fd99c6db1c5f7d93)。本轮回归使用 [Demo 3bbbda9](https://github.com/gonglei007/GGFramework-Demo/commit/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42)，两次提交的依赖锁文件逐字节一致。可比对快照的 `lockSha256` 与[运行登记](../../tools/check/runtime_evidence.json)中的 `lock_sha256`。本轮[原始归档](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/artifacts/18205113652)到期后，仍可从 Git 取回[原始 ZIP](../../tools/check/archives/unity/52651229398-1-18205113652.zip)和[逐文件摘要](../../tools/check/archives/unity/52651229398-1-18205113652.json)。在仓库根目录运行 `python tools/check/unity_archive.py`，可离线核验原包、17 份报告及运行登记。

**特效采样**　[命中火花检查](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/unity_project/Assets/FrameworkShowcase/Effects/ShowcaseSmoke.Effects.cs)在激活时读取粒子。只有系统已开始播放、模拟时间和粒子数仍为零时，才向前推进 1/60 秒。另一次复用让它自然播放，检查到期后的清空与回池。桌面编辑器的[进程配置](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/tools/ci/RegressionProcess.ps1)也已更新，复测使用该提交的启动脚本。

上一版 Demo 6ac62bb 的[首次主线运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51940768800/job/160591692237)在 `player-startup` 模拟释放失败后的大厅清理断言处退出，尚未执行追击。该断言合并检查特效、缓存、监听和对象池，诊断不足以定位子项。本机用同一份启动代码另跑 5 次，每次通过 90 项，未复现。未调整断言或超时。该提交的[第二次运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51940768800/attempts/2)通过。

| 阶段 | 结果 | 原作业 |
|---|---|---|
| `sample-bundles` | 产物已核验 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `core-editmode` | 338 项 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `optional-audio-playmode` | 15 项 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `editor-smoke` | 272 项 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `editor-lifecycle` | 两轮 44、44 项，另 3 项 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `editor-startup` | 148 项 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `windows-player-build` | 产物已核验 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `player-smoke` | 271 项 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `player-ugui` | 14 项 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `player-lifecycle` | 44 项 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `player-startup` | 148 项 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

Edit Mode 包含该宿主解析的测试集合。Editor 关闭 Domain Reload 连续播放两轮，报告另有末轮汇总和三项旧 Prefab 检查。Player 退出单独计数。这 11 个阶段对应 11 个主题，按具体断言或产物登记，同一阶段的总数只统计一次。手工操作用于复现，没有逐一点击验收。这 11 个阶段不含 Android 运行、WebGL、生产渠道或 CDN。

**故障对照**　与[引入故障对照前的主线](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51596115909)相比，引入失败对照时 Edit Mode 从 282 增至 287 项。本轮依赖已更新，总数见上方阶段表。新增[五组失败对照](../工程专题/失败案例与反向验证.md#客户端复现)要求错误侧复现、修复侧通过。

**连续重玩**　与[扩展启动检查之前的主线](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51513997657)相比，Editor 和 Player 的启动检查各从 82 项增加到 148 项。12 项检查启动更新的中断、续传、取消与交接，15 项检查共享调度与超时回收，12 项检查房间加载、回滚与共享持有，12 项检查大厅预加载、失败重试、取消与交接，6 项来自 CsAsync 启动和页面资源加载，1 项检查大厅退出时先解除订阅和资源持有，另 8 条按顺序核对[完整业务流程](../工程专题/GGFramework完整业务流程与真机验证.md)，计入本次启动结果。

**热更新**　相较[历史基线 preview.6](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51750101363)，宿主在 Editor 和 Player 各增加 25 条发布断言。最近 7 条核对离线救援、版本选择修复和 Lua 执行限制。GGHotUpdate 运行时与发布工具均为 [preview.10](https://github.com/gonglei007/GGFramework-GGResource/commit/fe774dcd30c834811e5b369133f3331c419489f3)，Transport 为 preview.6。覆盖撤回与隔离并存、日志写入失败、离线恢复、同内容续期、过期边缘数据、传输超时及登录取消。

**样例发布恢复**　[修复前的主线](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51501776954)在不同尝试中出现 Windows 构建产物缺失、Android 构建退出和资源打包失败。[第五次尝试](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51501776954/attempts/5)的本地日志指向 ReleasePublisher.ReplaceCurrent。不能据此断定所有失败同因。

[修复后的编辑器构建](https://github.com/gonglei007/GGFramework-Demo/blob/40d8ef0a3a8e936cd23ceb8ae27a4e9ea041192f/unity_project/Assets/FrameworkShowcase/Editor/BuildHotReleases.cs)只在隔离样例目录内重试。落盘前重新发布，落盘后重新校验并选中原版本，再比对当前描述。新增两项 EditMode 测试，覆盖提交前后中断、持续失败、重复版本及指针不符。[修复 PR 的作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51510386246/job/159190343111)通过了全部阶段。运行时本机日志分别记录到样例打包 1 次、Windows 构建 3 次、Android 构建 1 次重试。次数仅用于解释该次 PR 运行，未计入主线断言。与[上一份完整样本](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51272673775/job/158392691842)相比，Edit Mode 从 280 增至 282 项。服务端的[结算恢复实测](../工程专题/服务端多进程与故障恢复实测.md)独立运行，不能从 Unity 的打包结果推断到账正确性。

**历史基线**　[1f1ceba 的完整回归](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51209012676/job/158171391432)保留作对照。Windows 工作目录的盘符映射和 Android 构建入口调整后，使用 [d47d30d](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51245907960/job/158301906809) 的实际结果重新核对两个平台。[8de2f16 的 Windows 作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/50650825824/job/156291901711)用于对照。[I1-06 验收](https://github.com/gonglei007/GGFramework-Demo/blob/4416f0baf4b4e90646ffb2f69621fdee83a5c409/documents/showcase-verification.md#i1-06-资源生命周期验收)在四类作用域上补了两个问题。其一，同名背包重开时，旧请求的结果能否污染新页面。其二，场景切换提交后，被替换的旧对象能否活到最后一份持有归还，随后只销毁一次。前者由双端冒烟验证，后者用独立的 ClientFlow 和运行时对象计数，不能据此推断所有原生对象的销毁时刻。可与[补测提交的 Unity 作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/50647533782/job/156281596144)对照。

**保留失败与复测**　Demo PR #4 合入 I1-06 之前，`d3d4056` 的[首次尝试](https://github.com/gonglei007/GGFramework-Demo/actions/runs/50645962260/attempts/1)在构建示例包时缺少 `manifest.json`。项目的 UPM 日志记录了 GGAudio 拉取连接重置，包缓存也缺少该包。确认可访问后，[同一提交重新运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/50645962260/job/156280618180)通过。没有复用旧 Bundle 或减少断言。这次复测与下方 d20207c 的启动失败分别记录。

合入 I1-06 后，`8f409e0` 的[首次运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/50647961469/attempts/1)也缺少清单，UPM 显示 GGClient 连接重置。[第二次运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/50647961469/job/156287756049)完整通过。本页保留当时的失败原因和复测链接。

### 性能与渲染对照

[实测专题](../工程专题/Unity客户端性能与渲染实测.md) · [原始逐帧数据](验证记录/Windows-Performance.json)

同一作业另启带图形设备的 Windows Player。同一进程内每组交替比较四轮。前四组共 3,200 帧。[进退场](../工程专题/Unity客户端性能与渲染实测.md#从进场到退场)另做 8 次加法加载与卸载，记录 800 个透明绘制帧。五组只算一次 CI 运行。

| 阶段 | 结果 | 原作业 |
|---|---|---|
| `performance-pool` | 4 对，800 帧 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `performance-ui` | 4 对，800 帧 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `performance-effects` | 4 对，800 帧 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `performance-grid` | 4 对，800 帧 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `performance-room` | 4 对，800 帧 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

对应正文见[客户端3D场景开发](../../mds/3.研发能力/3.1.2.客户端3D场景开发.md)、[客户端优化](../../mds/3.研发能力/3.1.3.客户端优化.md)、[UI](../../mds/2.技术能力/2.1.3.UI.md)、[图形与渲染](../../mds/2.技术能力/2.1.1.图形与渲染.md)、[动画与特效](../../mds/2.技术能力/2.1.5.动画与特效.md)。

### 结算断线联调

[联调专题](../工程专题/Unity客户端与服务端结算联调.md) · [同一 Player 的 11 次观测](验证记录/Unity-Settlement.json) · [固定版本复跑步骤](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/settlement-recovery.md)

同一作业在图形对照后，用当前构建另启无图形 Player。只有服务端重启，客户端和账本文件保持不变。下列四行从不同角度核对同一份记录。只覆盖固定帐号、回环 TCP 和 SQLite，不涉及跨机部署、支付或真实大厅。

对应正文见[网络与通信](../../mds/2.技术能力/2.2.1.网络与通信.md)、[数据库](../../mds/2.技术能力/2.2.2.数据库.md)、[服务端基础功能](../../mds/3.研发能力/3.2.4.服务端基础功能.md)、[服务端业务架构](../../mds/3.研发能力/3.2.5.服务端业务架构.md)。

| 阶段 | 结果 | 原作业 |
|---|---|---|
| `receipt-connection` | 两次断线，三次连接 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `receipt-commit` | 三次重开，流水数 0、2、3 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `receipt-replay` | 两次重放，一次冲突 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `receipt-recovery` | 三笔入账，最终余额 21 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 角色碰撞与镜头恢复

[实测与复现](../工程专题/Unity角色碰撞与镜头恢复实测.md) · [120 步原始记录](验证记录/Unity-Motion.json) · [构建与运行](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/player-motion.md)

同一作业在结算验证后，另启 D3D11 Player。[物理](../../mds/2.技术能力/2.1.2.物理.md)核对胶囊顶墙和退离，[摄像机控制](../../mds/3.研发能力/3.3.1.摄像机控制.md)对照中心射线、球扫与离屏色块，[角色](../../mds/3.研发能力/3.3.2.角色.md)核对输入位移、碰撞后位置和重复建场。三项共用同一轮，不计作三次独立实测。未测动画、真机或真实关卡。

| 阶段 | 结果 | 原作业 |
|---|---|---|
| `motion-wall` | 两轮顶墙与退离 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `motion-camera` | 两轮共 240 次画面读回 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |
| `motion-actor` | 120 步移动与两次清场 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 寻路与目标恢复

[实测与复现](../工程专题/Unity游戏AI寻路与目标恢复实测.md) · [两轮原始轨迹](验证记录/Unity-Pursuit.json) · [构建与运行](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/player-pursuit.md) · [作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[游戏 AI 系统](../../mds/3.研发能力/3.3.4.游戏AI系统.md)使用同一个 D3D11 Player 单独启动导航实验，交换左右起点运行两轮。固定起终点的导航射线从畅通变为受阻，角色重算路径并实际绕开障碍。目标消失后停追，撤障并取得另一目标后沿原通道返回。感知由激活状态控制，结果不外推到视野判断、移动人群或真机。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `pursuit-ai` | 两轮绕障、停追与重新寻路 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 声音并发与切场释放

[实测与复现](../工程专题/Unity声音并发与切场释放实测.md) · [原始游标](验证记录/Unity-Audio.json) · [构建与运行](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/player-audio.md) · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[声音](../../mds/2.技术能力/2.1.4.声音.md#延伸实践)在追击实验后单独启动 Windows Player，调用 GGAudio 组件。两轮都用第三个请求替换首个声部，分别先暂停、先失焦，随后重叠加载两个场景再依次卸载。检查循环通道暂停和恢复、音效拒绝、临时片段销毁及新场景继续使用共享片段。使用静音 PCM，不验证听感、系统音频中断和设备延迟。此步骤与原有 PlayMode 测试共用作业，不增加独立 CI 次数。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `audio-voices` | 两轮抢占、暂停恢复与切场释放 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 场景生命周期与状态恢复

[实测与复现](../工程专题/Unity场景生命周期与状态恢复实测.md) · [逐次记录](验证记录/Unity-Lifecycle.json) · [构建与运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[游戏引擎功能系统](../../mds/4.生产能力/4.1.3.引擎的基本功能系统.md#延伸实践)在声音实验后另启 Windows Player。两轮按 A → B → A 和 B → A → B 访问房间。每次卸载后原根对象消失，复用的同一角色留在宿主中。两次回访分别恢复到 (1, 95) 和 (4, 80)，新一轮从初始值开始。清池后角色销毁，广播订阅清零。只验证单进程内同一场景模板的串行切换，未验证存盘重启或并行加载。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `lifecycle-rooms` | 六次卸载、同一角色复用与两次回访恢复 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 共享资源与异步取消

[实测与复现](../工程专题/Unity共享资源与异步取消实测.md) · [分组记录](验证记录/Unity-Leases.json) · [构建与运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[游戏引擎支撑与扩展系统](../../mds/4.生产能力/4.1.4.引擎的其它系统.md#延伸实践)在场景实验后另启 Windows Player。地图和任务栏共享本地包中的文本配置副本。两轮对调归还顺序，单独取消的等待者和已清理的旧组都没有收到回调。迟到副本销毁后新缓存仍然有效。先归还的句柄重复释放，另一方仍可读取。最后归还后销毁副本，释放加载器后原件与两个包失效。旧交付由脚本延迟，未验证物理读中断、实际图标渲染或显存回落。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `resource-leases` | 两轮异步取消、迟到交付与反向释放 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 插件初始化与回调隔离

[实测与复现](../工程专题/Unity插件初始化与回调隔离实测.md) · [逐轮记录](验证记录/Unity-Middleware.json) · [构建与运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[客户端中间件](../../mds/3.研发能力/3.1.7.客户端中间件.md#延伸实践)在资源实验后另启 Windows Player。分别在初始化中和登录中销毁宿主，等新会话进入同一状态再交付旧结果。两轮共处理 9 条排队通知。新会话各经历一次初始化失败和一次成功，登录各成功一次。四个宿主均销毁，插件各释放一次，队列清空。使用真实 GGUser 渠道会话和测试适配器，未验证厂商 SDK、服务端认证或操作系统退出流程。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `channel-host` | 两种退出时点、旧回调隔离与四个宿主释放 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 资源导入与错误恢复

[实测与复现](../工程专题/Unity资源导入与错误恢复实测.md) · [六次读回](验证记录/Unity-Import.json) · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[工具开发与应用](../../mds/4.生产能力/4.2.2.工具开发与应用.md#延伸实践)在两个 Windows Editor 进程中验证同一张目标纹理。首次拒收 8×4 候选图，再覆盖为 4×4 绿图，验收异常后恢复红图。重开确认红图仍在，重试发布绿图。六次预制体读回均指向原 GUID。只覆盖单文件和可捕获异常，未验证进程崩溃恢复。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `editor-import` | 两次启动、六次读回、一次回滚与一次重试 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 实现替换与作用域隔离

[实测与复现](../工程专题/Unity实现替换与作用域隔离实测.md) · [逐页记录](验证记录/Unity-Scopes.json) · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[快速开发框架](../../mds/4.生产能力/4.3.1.快速开发框架.md#延伸实践)使用同一个 Windows Player 双向替换内存流与文件流。每轮关闭左页后右页仍工作，更换会话后同名新页独立响应，停止后订阅和测试对象均归零。第二轮有一项清理主动抛错，其余资源仍按顺序释放。只验证同步读取与受控退出，不覆盖进程强杀。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `client-scopes` | 双向替换、三页隔离、正常与异常清理 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 批量改名与引用保持

[实测与复现](../工程专题/Unity批量改名与引用保持实测.md) · [移动与槽位记录](验证记录/Unity-Rename.json) · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[编辑器开发](../../mds/4.生产能力/4.2.1.编辑器开发.md#延伸实践)使用三个 Windows Editor 进程。重复目标和占用目标均未产生移动。第三步完成后注入异常，倒序恢复三步。重开后再互换两个材质文件名，第三次打开确认预制体的两个材质槽仍按原顺序引用两个 GUID。未测强杀或并发编辑。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `editor-rename` | 三次启动、两次冲突拦截、逆序恢复与互换 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 资源依赖与交付验收

[实测与复现](../工程专题/Unity资源依赖与交付验收实测.md) · [依赖与交付记录](验证记录/Unity-Delivery.json) · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[数字内容生产](../../mds/4.生产能力/4.1.1.数字内容生产.md#延伸实践)用三个预制体区分无关草稿、私有材质、共享贴图与导入参数变化。漏交共享图和错绑其他图均保留初版清单。修复后重开工程，三个入口的摘要仍与新版一致。只验静态依赖与临时验收文件，未向生产环境交付。

**交付复测记录**

- [PR 首次运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52443909596/job/162233655082)在冷导入期间中止，Bee 日志记录了 MovedFromExtractor 的内存不足异常。重试时在一次性 runner 启动环境设置 `DOTNET_PROCESSOR_COUNT=2`，没有减少验收条件。
- [合并后首次运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52454669080/job/162273484567)在协程回退阶段因 Unity 辅助进程退出超时中断，尚未执行交付实验。
- [第二次](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52454669080/job/162291333208)在导入时缺少 GGResource.Groups。再次运行前按依赖锁逐项核对了 10 个仓库的 26 个 Git 引用，仅在 runner 进程中配置本地镜像。[第三次](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52454669080/job/162297733938)通过。
- 主线随后增加房间预加载。[首次](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52465221726/job/162331032836)缺少 UGUI 包，[第二次](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52465221726/job/162338560527)在 Player 可选装饰缺失的组合断言上失败。同一程序独立复跑三次，均匹配全部 121 条启动断言。仅凭这三次无法定位根因，也不将其计入完整 CI。[同提交第三次全量运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52465221726/job/162349009743)通过。

下表使用加入内存包与共享调度后的主线作业。合并时和复跑时，三个预制体的变化范围与两次拒收结果一致。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `editor-delivery` | 三入口、九次观测、漏交与错绑拦截、重开复验 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 候选资源复核与交付隔离

[实测与复现](../工程专题/Unity候选资源复核与交付隔离实测.md) · [入库与交付记录](验证记录/Unity-Candidate.json) · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[AI 助力游戏生产](../../mds/4.生产能力/4.1.2.AI助力游戏生产.md#延伸实践)用两个固定 PNG 模拟候选稿。内容或来源任一变化都阻断旧审批。新版通过复核后故意混入备注，入库图变为 B，生效包仍保留 A。第二次启动 Editor 读回修正后的单图包，核对像素和 GUID，再清理临时资产。未调用生成模型或真实审核服务。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `editor-candidate` | 十次观测、三次构建、混入备注拒收、重开读回 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

### 启动依赖与退出恢复

[实测与复现](../工程专题/Unity客户端启动与退出恢复实测.md) · [九次观测](验证记录/Unity-Boot.json) · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)

[客户端底层通用系统](../../mds/3.研发能力/3.1.1.客户端底层通用系统.md#延伸实践)在独立 Windows Player 中复核配置拦截、大厅异常回滚、旧会话延迟返回和两种宿主退出。先读每次调用和释放顺序，再核对存活对象及广播响应。使用模拟会话，保留[原有启动与退出验证](#启动与退出)的适用范围。

| 阶段 | 结果 | 运行证据 |
|---|---|---|
| `player-boot` | 五次启动、两次迟到、两种退出、九次观测 | [作业 162958950378](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) |

## Android 构建与真机验证

**已验证到打包，尚无真机结果。** [同一作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378)在 Windows 阶段之后用 Unity 6000.7.0f1 独立检出 `3bbbda9`，生成 ARM64 IL2CPP 开发 APK。[构建记录](验证记录/Android-Demo.json)中 `deviceRun.result` 为 `NotRun`。没有可用测试手机，未安装、启动或测量移动端资源释放。真机还需运行回环资源包、热更与 Lua 补丁用例，核验拒绝候选、保留旧实例和重新加载。

- **构建检查**　[打包入口](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/unity_project/Assets/FrameworkShowcase/Editor/AndroidRegressionBuild.cs)重建 Android 资源并写入提交号。[检查脚本](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/tools/ci/android_regression.py)验证开发签名、独立包名、启动 Activity、唯一 ABI、四份 AArch64 原生库（核对 ToLua 的 11 个动态导出、`libggreward.so` 的 3 个导出及其所需 Lua 符号）、IL2CPP 元数据与 96 个资源样本（含表、Bundle、Lua、迁移和发布集合清单）。包大小和 SHA-256 以本次归档为准，本地重签或重建后要重新计算。
- **为什么还要上机**　[启动适配](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/unity_project/Assets/FrameworkShowcase/ShowcaseFiles.cs)先把包内资源提取到缓存目录，再交给回环服务和文件加载接口。构建成功无法说明设备上解包、版本回退、网络访问和场景切换都能工作。
- **补测方法**　用上方宿主提交，按 [开发包与 USB 复现步骤](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/android-regression.md)另跑 `Invoke-AndroidRegression.ps1`。准备一台单用户 ARM64 实体手机，确认已授权 USB 调试并且没有同名测试包。仅在本地显式使用 `--physical-usb`，核对安装包摘要，两轮之间强制停止并保留数据，结束卸载。
- **通过条件**　每轮独立标识、进程号、Unity 版本、成功标记与 148 条启动断言都要匹配。另查回环 Bundle、热更新和发布的 115 条断言，不能只看启动结果。重点观察前台恢复和断线重连是否共用一次刷新、离线积分能否去重补拉，以及取消后的旧回调、换号时的会话交接、场景切换及最后一份持有释放。拒绝或超时场景还要检查并发刷新能否合并，登录和支付请求会不会被自动重放。登记设备型号、系统 API、提交、实装 APK 摘要、两轮结果和清理情况。离线模拟不计入真机。回环服务模拟的登录与支付只用于验证请求行为。强制停止不能证明自然退出、系统杀进程、前后台恢复、支付渠道或发布包正常。ToLua 只按实机执行的回环补丁用例判断，参见[真机复测](../工程专题/GGFramework完整业务流程与真机验证.md#真机复测)。

<details>
<summary>追溯 Android 首次失败、契约变化与复测</summary>

- [共享资源 PR 首次作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52222080496/job/161490316658)已校验 APK，随后因隔离工程目录仍被占用而失败。该归档未用于续期。[清理脚本](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/tools/ci/AndroidCheckout.ps1)现在每隔 3 秒重试，最多 30 次。每次都重查目录归属，持续占用仍会失败。[回归用例](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/tools/ci/test_android_checkout.py)覆盖部分清理、持续占用、非法路径和 Windows 独占锁。

- [PR #5 首轮作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51081243445/job/157727173851)通过 Windows 端 11 个阶段，Android 独立导入时拉取 GGNetwork 和 GGUI 连接重置，20 个锁定的 Git 包缺 3 个。后续在两个平台的构建前[检查锁文件和包目录](https://github.com/gonglei007/GGFramework-Demo/blob/2e358e6d9c459e89c8763ac56dadbce2eab36f44/tools/ci/Initialize-DemoPackages.ps1)。只有缺包且日志记录了 Git 网络故障才重试导入，最多三次。编译、断言或产物检查失败仍会中止。
- [合并预检](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51085091714/job/157740064103)还发现 [I3-01](https://github.com/gonglei007/GGFramework-Demo/commit/47296372546d7825a0252a8b9f8ba48a555a7d85) 已把启动断言从 42 条扩展至 54 条，旧版离线测试写死了数量。同步主线后改用完整契约逐项匹配。
- 合并前主线又引入 [3 个本地预览包](https://github.com/gonglei007/GGFramework-Demo/commit/399c643141ff49fe3afc4f535ce57c6e4fbfeefb)，随后 [1eca736](https://github.com/gonglei007/GGFramework-Demo/commit/1eca736ca20e755ff4bca524fc6b0f151b74244c) 改用 3 个 UPM Git 标签并补充热更资源检查。GitHub 的同分支队列替换了 [合并提交 f58bd9e 的待执行作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51093931424)，[后续主线实跑](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51102824866/job/157812613142)通过了 11 个桌面阶段与 Android 打包。
- [I3-02 作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51102824866)对应的 [I3-02](https://github.com/gonglei007/GGFramework-Demo/commit/2e358e6d9c459e89c8763ac56dadbce2eab36f44) 的 Windows 依赖在第二次导入后到齐，随后才执行测试。Editor 和 Windows Player 各通过 64 条启动断言，含重复断线、并发刷新与请求重放边界。Android 只验证构建。

</details>

## 本次运行记录

**历史分批复测**　下表仅对应 d20207c。当前主线的 11 个连续阶段与 6 个协程回退阶段见[完整回归](#完整回归)。

2026-12-20，Windows x64（系统版本 10.0.26300），Unity 6000.7.0f1，独立检出 d20207c。首轮完整脚本在第 6 阶段停止。前 5 个阶段通过，随后单独复跑启动并分阶段执行构建和 Player 检查。下表按实际运行批次列出结果，不能作为一次连续通过 11 个阶段的记录。

| 阶段 | 结果 | 实际核对 |
|---|---|---|
| `sample-bundles` | 产物已核验 | 资源清单、共享依赖及故障样本的校验清单 |
| `core-editmode` | 280 项 | 按该项目解析的包集合统计，不只覆盖 Core |
| `optional-audio-playmode` | 15 项 | 音频播放与释放 |
| `editor-smoke` | 195 项 | 状态守卫、资源引用、回环通信、UI 归属、特效与热更 |
| `editor-lifecycle` | 两轮 44、44 项，另 3 项 | 关闭 Domain Reload 的两个播放退出周期，另核对 3 个旧 Prefab |
| `editor-startup` | 82 项 | 启动取消与重试、会话交接和恢复 |
| `windows-player-build` | 产物已核验 | Windows x64 Mono Player 构建 |
| `player-smoke` | 194 项 | 独立进程中的大厅冒烟 |
| `player-ugui` | 14 项 | 独立 UGUI 场景 |
| `player-lifecycle` | 44 项 | 退出、重开及资源释放 |
| `player-startup` | 82 项 | 启动交接与运行期恢复 |

**启动失败与复测**　首轮 [StartupShowcase.cs 第 370 行](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/unity_project/Assets/FrameworkShowcase/StartupShowcase.cs#L370) 的 `Startup activates and reads v2` 断言失败，进程退出码为 1。它同时检查启动状态与发布的数据版本。没有足够证据归因于网络、超时或损坏的资源。该故障与冒烟用例主动损坏 v3 是两件事。

**复测方法**　保留失败日志，沿用同一项目副本、固定提交与已构建的 Bundle。临时执行器每次选择原契约中的一个完整阶段，使用独立的新输出目录。未更改 Demo 源码、默认时间预算、断言或最低通过数量。前五阶段和复测阶段分别用固定版验证器校验。若要复现启动，在编辑器单独执行 **Run Startup Smoke Tests**，记录启动状态、活动版本及 `Logs/startup-results.txt`，再与 Player 对照。

**如何读退出报告**　cycle-1 和 cycle-2 是两轮实际播放。另有一份生命周期结果文件，不把它当成第三轮。两轮都核对专属缓存、事件退订、迟到结果、回环监听和 UI 根节点清理，保留其他拥有者的登记。同一会话重开后，金币订阅只有一份。

**证据范围**　这是固定提交的本机批处理记录。表中菜单供人工复现，未逐项手点。没有在这轮重跑早期六仓的全部独立测试，也没有覆盖移动真机、IL2CPP、真实渠道、生产流量或 CDN 灰度。依赖导入时有旧插件和弃用提示，表中通过仅表示本次契约满足。

[返回工程专题](../工程专题/README.md) · [对照历史运行记录](GGFrameworkUnity验证记录.md)

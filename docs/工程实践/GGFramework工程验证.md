# GGFramework 工程验证

[工程专题](../工程专题/README.md) · [六篇实践导读](GGFramework.md) · [Demo 首页](https://github.com/gonglei007/GGFramework-Demo)

从一个可观察的问题出发，先预测结果，再用 Demo、源码和日志复核。GGFramework 由本知识库作者维护。以下步骤只对应表中指定的版本。

## 先选版本

| 要复现什么 | 固定依据 |
|---|---|
| 本页九项验证任务 | [Demo d20207c](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/README.md)，Unity 6000.7.0f1，Core v0.4.0-preview.3，见[依赖锁](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/unity_project/Packages/packages-lock.json) |
| 早期六篇专题的源码与手工操作 | [e2a7586、Core v0.3.0、Unity 6000.3.13f1](GGFramework.md#固定源码基线) |
| 首次六仓自动化与历史门禁 | [6fba3a3 及各仓独立提交](GGFramework自动化回归与CI.md)，保留原始测试数量和适用范围 |

直接打开 Demo 默认分支可能看到更新的菜单或依赖。重现本页请先固定完整提交。菜单操作和脚本断言分别列出，自动化通过不等于逐项手动点过。

## 运行入口

在新目录按下方命令检出并固定提交。手工体验时打开 unity_project，等待包解析完成，在非播放状态选择 **GGFramework → Demo → Build Sample Bundles**，再点 **Play Showcase**。先用离线入口进入大厅，联机任务返回启动页切换模式。联机示例使用本机回环服务。

```powershell
git clone https://github.com/gonglei007/GGFramework-Demo.git
Set-Location GGFramework-Demo
git checkout --detach d20207c02c1436338ed3f36ba75e47ed475c0b20
```

## 按问题验证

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

**判断**　Editor、Player、离线与联机需要分别记录。GameDevMind 的文档 CI 不会执行 Demo 的 Unity 作业。

[固定版操作与依据](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/documents/showcase-verification.md) · [返回DevOps](../../mds/4.生产能力/4.3.3.DevOps.md#延伸实践)

## 复现自动化

关闭该副本的编辑器，在 Demo 仓库根执行。替换为本机编辑器与 Python 路径，输出目录每次新建。需要已激活的 Windows 编辑器和对应的 Windows Mono 构建支持。脚本会构建资源与 Player，使用单独的干净检出运行。

```powershell
$results = Join-Path (Split-Path $PWD.Path -Parent) ("demo-results-" + [guid]::NewGuid())
./tools/ci/Invoke-UnityRegression.ps1 -RepositoryRoot $PWD -OutputRoot $results -UnityEditor 'E:/UnityEditors/6000.7.0f1/Editor/Unity.exe' -PythonExecutable (Get-Command python).Source
```

核对 [11 阶段契约](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/ci/unity-regression.json)、[执行器](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/tools/ci/Invoke-UnityRegression.ps1)和[报告校验](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/tools/ci/verify_results.py)。用本次输出的 public/results.json 检查提交与阶段，失败时先看 public/failure.json 与本地日志。私有日志可能含本机路径与许可证信息，不直接上传。

## 本次运行记录

2026-12-20，Windows x64（系统版本 10.0.26300），Unity 6000.7.0f1，独立检出 d20207c。首轮完整脚本在第 6 阶段停止。前 5 个阶段通过，随后单独复跑启动并分阶段执行构建和 Player 检查。下表按实际运行批次列出结果，不能作为一次连续通过 11 个阶段的记录。

| 阶段 | 结果 | 实际核对 |
|---|---|---|
| `sample-bundles` | 产物已核验 | 资源清单、共享依赖及故障样本的校验清单 |
| `core-editmode` | 215/215 | 按该项目解析的包集合统计，不只覆盖 Core |
| `optional-audio-playmode` | 15/15 | 音频播放与释放 |
| `editor-smoke` | 119 项 | 状态守卫、资源引用、回环通信、UI 归属、特效与热更 |
| `editor-lifecycle` | 每轮 42 项 | 关闭 Domain Reload 的两个播放退出周期，另核对 3 个旧 Prefab |
| `editor-startup` | 首轮失败，复测 33 项 | 启动取消与重试、会话交接和恢复 |
| `windows-player-build` | 产物已核验 | Windows x64 Mono Player 构建 |
| `player-smoke` | 118 项 | 独立进程中的大厅冒烟 |
| `player-ugui` | 14 项 | 独立 UGUI 场景 |
| `player-lifecycle` | 42 项 | 退出、重开及资源释放 |
| `player-startup` | 33 项 | 启动交接与运行期恢复 |

**启动失败与复测**　首轮 [StartupShowcase.cs 第 370 行](https://github.com/gonglei007/GGFramework-Demo/blob/d20207c02c1436338ed3f36ba75e47ed475c0b20/unity_project/Assets/FrameworkShowcase/StartupShowcase.cs#L370) 的 `Startup activates and reads v2` 断言失败，进程退出码为 1。它同时检查启动状态与发布的数据版本。没有足够证据归因于网络、超时或损坏的资源。该故障与冒烟用例主动损坏 v3 是两件事。

**复测方法**　保留失败日志，沿用同一项目副本、固定提交与已构建的 Bundle。临时执行器每次选择原契约中的一个完整阶段，使用独立的新输出目录。未更改 Demo 源码、默认时间预算、断言或最低通过数量。前五阶段和复测阶段分别用固定版验证器校验。若要复现启动，在编辑器单独执行 **Run Startup Smoke Tests**，记录启动状态、活动版本及 `Logs/startup-results.txt`，再与 Player 对照。

**如何读退出报告**　cycle-1 和 cycle-2 是两轮实际播放。另有一份生命周期结果文件，不把它当成第三轮。两轮都核对专属缓存、事件退订、迟到结果、回环监听和 UI 根节点清理，保留其他拥有者的登记。同一会话重开后，金币订阅只有一份。

**证据范围**　这是固定提交的本机批处理记录。表中菜单供人工复现，未逐项手点。没有在这轮重跑早期六仓的全部独立测试，也没有覆盖移动真机、IL2CPP、真实渠道、生产流量或 CDN 灰度。依赖导入时有旧插件和弃用提示，表中通过仅表示本次契约满足。

[返回工程专题](../工程专题/README.md) · [对照历史运行记录](GGFrameworkUnity验证记录.md)

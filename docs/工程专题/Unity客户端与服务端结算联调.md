# Unity 客户端与服务端结算联调

[工程专题](README.md) · [服务器重启后重复发奖](../按遇到的问题查找.md#服务器重启后重复发奖) · [作业与验证范围](../工程实践/GGFramework工程验证.md#结算断线联调)

**领奖后掉线，应该再发一份吗？** 先保留原领取号，界面显示“结果待确认”。实验中有两次断线，客户端都没收到回执。第一次重开库时没有流水，第二次重开时奖励已经到账。单看客户端超时无法区分这两种情况。

## 按现象定位

| 现场 | 先看什么 | 恢复动作 |
|---|---|---|
| 领取 m1 后掉线，余额仍是 0 | 服务端退出 41，插入后没有提交，重开库仍是空表 | 重连查快照，用 m1 重新申请，产生一笔 10 分流水 |
| 领取 m2 后掉线，界面显示 10 | 服务端退出 42，提交成功后没回包，重开库已有两行 | 先同步版本 2、余额 17。重投 m2 只取原回执 |
| 若旧 m1 回执让余额从 17 退到 10 | 回执描述版本 1，界面已展示版本 2 | 保留领取结果，拒绝用更旧的余额覆盖当前值 |
| 同一 m2 从蓝场改成红场 | 同键的业务内容不同 | 拒绝冲突。核对原始请求，不能改用新号强行补发 |
| 最终余额正确，但投诉中途跳变 | 检查每一步的版本和 Text 组件值 | 逐步重放。若只查最终的 21 分，会漏掉中途回退 |

前三个问题分别涉及[网络与通信](../../mds/2.技术能力/2.2.1.网络与通信.md)、[数据库提交](../../mds/2.技术能力/2.2.2.数据库.md#四种写入的确认点)和[客户端网络系统](../../mds/3.研发能力/3.1.4.客户端网络系统.md)。遇到第二笔真实流水时，先查[领取防重](../../mds/3.研发能力/3.2.4.服务端基础功能.md#附件领取如何防重)，再看[跨区身份错误案例](../../cases/cross-region-rewards.md)。

## 一次请求走过哪些进程

同一个 Windows Player 先后建立三条回环 TCP 连接。每一代服务端只接一条连接。每次退出后，控制器都先重开同一个 SQLite 文件，按版本读出全部回执，然后才允许下一代服务端启动。控制器用独立临时目录发布端口，客户端没有重启。

1. 服务端按场次决定分值，红、蓝、金分别为 10、7、4。查询旧领取号和插入新回执在同一写事务内执行。每笔记录携带提交后的绝对余额。
2. 前两次退出都直接终止服务端进程。第一次留给 SQLite 回滚未提交的写入。第二次只有客户端不知道结果。重连查快照后，仍用原键重投，验证重试会得到旧结果。
3. 主动重取 m1 模拟过期结果再次到达，随后用错误场次重投 m2。最后提交新领取号 m3，检查正常领取没有被防重逻辑一起挡住。

## 主线观测

2026-12-30 · Windows x64 Mono Development · Unity 6000.7.0f1 · Python 3.13.3 · SQLite 3.49.1。[主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) · [原始记录](../工程实践/验证记录/Unity-Settlement.json) · [客户端](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/unity_project/Assets/FrameworkShowcase/SettlementPlayer.cs) · [服务端与控制器](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/tools/ci/settlement.py)

`unknown` 表示请求发出后未读到回执。回执列中斜线左边是版本，右边是该次回执里的余额。重投 m1 时，回执中的 10 和显示的 17 应同时成立。

| 进程 | 请求 | 回执 | 显示版本 | 余额文本 |
|---:|---|---|---:|---:|
| 1 | `snapshot` | snapshot v0 / 0 | 0 | 0 |
| 1 | `award m1 red` | unknown | 0 | 0 |
| 2 | `snapshot` | snapshot v0 / 0 | 0 | 0 |
| 2 | `award m1 red` | applied v1 / 10 | 1 | 10 |
| 2 | `award m2 blue` | unknown | 1 | 10 |
| 3 | `snapshot` | snapshot v2 / 17 | 2 | 17 |
| 3 | `award m2 blue` | replay v2 / 17 | 2 | 17 |
| 3 | `award m1 red` | replay v1 / 10 | 2 | 17 |
| 3 | `award m2 red` | conflict | 2 | 17 |
| 3 | `award m3 gold` | applied v3 / 21 | 3 | 21 |
| 3 | `snapshot` | snapshot v3 / 21 | 3 | 21 |

三次退出后，账本行数依次为 0、2、3。最后一笔快照是版本 3、余额 21。两次重放和一次冲突都没有增加流水。每个进程的有序明细在 `checkpoints`，客户端接收值与显示值在 `events`。

## 怎样复跑和否决结果

1. 按[固定提交的构建说明](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/settlement-recovery.md)重建 Windows Mono Development Player。用全新输出目录执行 `python tools/ci/settlement.py --output output/settlement-01`。只跑 Python 客户端可检查故障脚本，不能算 Unity 实跑。
2. 同一提交重跑时，失败诊断和成功归档可能同名。用 `gh api repos/gonglei007/GGFramework-Demo/actions/artifacts/18205113652/zip > output/unity.zip` 下载本轮原始 ZIP（使用 Bash 或 PowerShell 7.4 以上，事先创建 output 目录）。在知识库运行 `python tools/check/player_performance.py --archive output/unity.zip`，比对压缩包与十七份记录。安装仓库检查依赖后运行 `python tools/check/check_quality.py --check`，核对提交、作业步骤和时间顺序。
3. 在知识库运行 `python -m unittest discover -s tools/check -p test_receipt_evidence.py`。测试只改内存副本，分别模拟中途回退、账本少一行、错误退出码、错用其他作业和观测顺序错乱。即使更新文件摘要，仍须拒绝这些结果。

## 运行中断与复测

本轮 Demo 的一次性 runner 默认等待 120 分钟，给 GitHub 上限为 115 分钟的 Unity 作业留出收尾时间。首次接入时，[完整作业超时](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51855275472/attempts/1)和[冷导入超时](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51855275472/attempts/2)分别中断了两次运行。调整时间上限后从头复跑。

合并后的[第 1 次](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51869150169/attempts/1)和[第 3 次](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51869150169/attempts/3)触发 Editor 冒烟测试 100 秒上限，[第 2 次](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51869150169/attempts/2)在 Git 拉取重试后冷导入超时。这三次都没有执行结算步骤。[合并提交的第 4 次](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51869150169/job/160414264144)在原冒烟阈值下通过。当前观测表和十七份运行记录统一取自上方主线作业，包含角色、镜头、NPC 追击、声音、场景回访、共享资源、插件回调、资源导入、作用域隔离、批量改名、数字内容交付、候选图复核、启动恢复与协程回退实验。

## 适用条件与限制

- 适合单帐号、单写入者、有稳定领取号和单调版本的余额查询。客户端拿到绝对快照才能跳过中间版本。增量消息缺号时，应先补齐缺口或取快照。
- 这里为演示直接按领取号查重。生产系统还需校验帐号、场次和发奖资格，限制同一业务换号重复领取。余额相同不能证明某一笔已提交，应按领取号查账。参见[确认丢失后的处理](../../mds/3.研发能力/3.2.5.服务端业务架构.md#确认丢失后的处理)。
- 本轮是独立实验入口，核对 Unity Text 的值，没有绘制画面，也没有接入正式大厅、渠道支付或 Android 设备。断开来自进程退出，旧回执来自主动重取，未模拟公网乱序、系统切网和跨机主从切换。
- [PostgreSQL 与 Redis 的多进程实验](服务端多进程与故障恢复实测.md)另测消息接管和缓存失效。两组实验使用不同服务端，不能合并宣称已由 Unity 跑通生产集群。

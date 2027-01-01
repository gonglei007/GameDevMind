# 仓库 CI 运行验证

[内容成熟度报告](内容成熟度.md#运行证据) · [证据维护规则](../tools/check/README.md#登记一项运行证据)

## 本次回归记录

2026-12-20，GitHub Actions 在 main 提交 [eff34a4](https://github.com/gonglei007/GameDevMind/blob/eff34a4bff0b0b4c8ec1cad982f4405574e57382/.github/workflows/format-check.yml) 上执行 [Format Check 运行记录（第 1 次尝试）](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/attempts/1)。下表按主题归纳 12 个工程作业，点击作业可核对步骤与日志。固定提交的工作流保留了完整命令。本页记录该次结果，后续分支的状态见[最新运行](https://github.com/gonglei007/GameDevMind/actions/workflows/format-check.yml)。

- Linux 使用 `ubuntu-26.04` 镜像，Windows 使用 `windows-2025-vs2026` 镜像。两端的 Python 作业均指定 3.11。
- Linux 的同步构建识别到 GNU C++ 15.2.0，渲染审计使用 .NET SDK 10.0.405，Go 回归使用 1.27.2。数据库镜像按工作流标签记录，不推断具体补丁版本。

| 阶段 | 日志结果 | 作业 |
|---|---|---|
| `ownership` | 退出、断线和弱引用通过 | [Linux](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028442) |
| `protocol` | 每平台 13 + 3 项通过 | [Linux](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028588) · [Windows](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028751) |
| `transactions` | SQLite 每平台 8 项，MySQL 契约通过 | [SQLite-Linux](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028708) · [SQLite-Windows](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028634) · [MySQL](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028728) |
| `render-audit` | 引用、排除条件与快照通过 | [Linux](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028679) |
| `lifecycle` | 每平台 10 + 5 项通过 | [Linux](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028628) · [Windows](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028599) |
| `sync` | CTest 2/2 通过 | [Linux](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028607) |
| `server` | 快照 5 项与锁序回归通过 | [快照](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028562) · [锁序](https://github.com/gonglei007/GameDevMind/actions/runs/50592737811/job/156110028672) |

## 复核方法

从仓库根目录检出上述提交，在独立环境按固定工作流中对应的作业运行。Python 测试用 `python -m unittest discover -s <目录> -p 'test_*.py' -v`。需要 MySQL 或 Redis 时使用隔离的测试服务，保持工作流中的必测开关开启，确认集成测试没有跳过。下方给出每组应观察的结果。

### 公会与成员所有权

[公会回归](../code/gamedevmind/1.基础能力/1.1.2.C++语言/smart_pointer/guild_cycle_regression.cpp)用 C++17 编译，开启 ASan、UBSan 和泄漏检测。比较正常离会、断线后形成循环引用和弱引用三条路径。保留环是受控的反例，检查最终对象释放。范围限于示例中的所有权关系，不能推断进程没有其他泄漏。

[返回 C++语言](../mds/1.基础能力/1.1.2.C++语言.md#延伸实践)

### 消息与回环通信

分别运行[消息协议](../code/artile-sample-code/02-technical/05-networking/)和[本机 Socket](../code/artile-sample-code/01-foundation/06-os-network/)的 Python 测试。前 13 项检查编码、分帧、写入预算、心跳和输入确认等逻辑，后 3 项使用本机 TCP、UDP 和异常数据报。公网延迟、丢包分布和跨运营商连接质量需另测。

[返回网络与通信](../mds/2.技术能力/2.2.1.网络与通信.md#延伸实践)

### 数据库事务

两个平台都执行 [SQLite 测试](../code/artile-sample-code/02-technical/06-database/)，核对迁移、版本冲突、奖励和排名。另在 Linux 上对 [MySQL 事务契约](../code/gamedevmind/2.技术能力/2.2.2.数据库/transaction_contract/)运行 Go 测试，使用 MySQL 8.0 检查请求重放、回滚、并发、两种隔离级别下的读视图和取消。未执行生产回档、跨库发货或容量测试。

[返回数据库](../mds/2.技术能力/2.2.2.数据库.md#延伸实践)

### 渲染引用审计

以 Release 配置运行[渲染审计项目](../code/gamedevmind/3.研发能力/3.1.3.客户端优化/render_audit/)。核对引用身份、不可共享项排除、输出顺序和快照稳定性。输入是测试快照，作业没有启动 Unity 或采集真机帧时间，不能由此估算合批收益。

[返回客户端优化](../mds/3.研发能力/3.1.3.客户端优化.md#延伸实践)

### 连接与迟到响应

每个平台分两步运行。[客户端网络](../code/gamedevmind/3.研发能力/3.1.4.客户端网络系统/client_network/)的 10 项测试覆盖取消、重试预算和回调交付等行为。[延迟通道模拟](../code/artile-sample-code/03-rd/03-sync/)另有 5 项，核对输入消费和远端插值等逻辑。该组没有连接渠道服，也没有启动 Unity。GGFramework 中的回环实验另见[取消与重连](工程实践/GGFramework工程验证.md#取消与重连)。

[返回客户端网络系统](../mds/3.研发能力/3.1.4.客户端网络系统.md#延伸实践)

### 确定性与状态校正

用 CMake 构建[两个本地程序](../code/gamedevmind/2.技术能力/2.2.1.网络与通信/network_sync/)，运行 CTest。`lockstep_consistency` 检查相同输入下的状态一致性，`state_sync_reconciliation` 检查权威状态校正。未覆盖真实丢包、跨平台物理一致性或在线人数上限。

[返回网游网络同步](../mds/3.研发能力/3.2.2.网游网络同步.md#延伸实践)

### 排行榜与锁序

[排行榜快照](../code/gamedevmind/3.研发能力/3.2.3.服务端优化/leaderboard_snapshot/)运行 Go 竞态检测，5 项中包含 MySQL 8.0 与 Redis 7.4 的集成测试。检查排序与游标、过期、并发未命中和异常发布。[锁序回归](../code/gamedevmind/3.研发能力/3.2.3.服务端优化/lock_order/)使用 C++17 和 sanitizers，先验证 ABBA 循环等待条件，再核对修复路径的进展与成员关系。未测线上吞吐，也不证明其他加锁路径没有死锁。

[返回服务端优化](../mds/3.研发能力/3.2.3.服务端优化.md#延伸实践)

# Unity 客户端启动与退出恢复实测

[工程专题](README.md) · [客户端底层通用系统](../../mds/3.研发能力/3.1.1.客户端底层通用系统.md#为什么取消后仍有对象返回) · [页面关闭案例](../../cases/closed-page-load.md) · [运行记录](../工程实践/GGFramework工程验证.md#启动依赖与退出恢复)

**玩家点了重试，旧登录请求晚到了一帧。谁来释放它带回的对象？** 如果回调只判断大厅是否打开，旧会话也可能订阅新大厅的事件。这个实验让旧结果在新大厅就绪后才返回。观察哪两个对象响应广播，就能区分重试成功和旧会话重新接管。

## 先确定谁负责释放

| 时间点 | 持有者与操作 | 失败时怎么查 |
|---|---|---|
| 读取配置 | 启动器检查本地文件的版本，再创建配置句柄 | 配置失败时，调用序列中不应出现会话和大厅 |
| 创建大厅 | 已登记的资源交给启动流程，尚未登记的临时对象由创建方释放 | 分开查临时对象和已登记对象，防止重复释放或漏掉一半 |
| 转交与退出 | 启动成功只交出一次会话和大厅，临时配置先释放。宿主销毁时归还接管的对象 | 退出后再广播，等待帧末销毁完成，再数对象和订阅 |

适用于有明确先后顺序、能在主线程交接资源的启动链。串行步骤容易定位失败，代价是后一步必须等待。独立的可选项可以并行，但要单独定义失败、取消和超时的处理方式。循环依赖、跨宿主共享缓存和服务端已提交的交易，需要各自的生命周期或补偿策略，不能靠本例的逆序释放解决。

## 九次观测

2026-12-30 · Windows x64 Mono Development · Unity 6000.7.0f1 · D3D11 · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) · [脱敏报告](../工程实践/验证记录/Unity-Boot.json)

| 尝试与观测 | 完成阶段 | 本次释放 | 存活 / 订阅 |
|---|---:|---|---:|
| 1 · 配置版本错误 | 0/3 | 无 | 0 / 0 |
| 2 · 大厅创建后异常 | 2/3 | 2.lobby → 2.session → 2.config | 0 / 0 |
| 3 · 等待会话 | 1/3 | 无 | 1 / 0 |
| 3 · 主动取消 | 1/3 | 3.config | 0 / 0 |
| 4 · 重试成功 | 3/3 | 4.config | 2 / 2 |
| 3 · 旧会话返回 | 1/3 | 3.session | 2 / 2 |
| 4 · 销毁已启动宿主 | 3/3 | 4.lobby → 4.session | 0 / 0 |
| 5 · 新宿主等待会话 | 1/3 | 无 | 1 / 0 |
| 5 · 销毁后返回 | 1/3 | 5.config → 5.session | 0 / 0 |

编号表示尝试，按实际发生顺序排列。第三次尝试先取消，第四次成功后才放行第三次的异步返回。`config`、`session`、`lobby` 分别代表配置、会话和大厅。释放列只记录两次采样之间的调用，存活数只统计实验创建的资源对象，未包含宿主和观察器。

### 如何区分回滚与迟到

- **第二次尝试**　在大厅对象创建后、交给启动流程前注入异常。大厅先自行清理，已登记的会话和配置再逆序释放。只查最终数量会漏掉依赖顺序错误，报告还要检查 `released`。
- **第三、四次尝试**　取消时会话仍在等待，能立即释放的只有配置。重试成功后连续请求两次交接，只有一次成功。旧会话恢复执行时，旧上下文拒收并释放它。`late` 行的 `Cancelled` 属于第三次尝试，`responses` 仍应为 `4.session,4.lobby`。
- **两种退出**　第一次销毁已接管资源的宿主，第二次销毁仍在等待会话的宿主。后者退出后还要主动放行结果。只在退出瞬间拍快照，无法发现迟到回调重新订阅的问题。

## 复现与反例

1. 按 [Demo 复现说明](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/player-boot.md#复现)构建并启动独立 Player。保留新输出目录中的 `public/boot.json`。[实验源码](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/unity_project/Assets/FrameworkShowcase/ClientBootRecoveryPlayer.cs)使用 [StartupFlow](https://github.com/gonglei007/GGFramework-GGClient/blob/7c3f47e9ca44938930c9030b869ed7c4409cc77c/ClientStartup/Runtime/StartupFlow.cs) 管理各轮尝试，成功后通过 [StartupHandoff](https://github.com/gonglei007/GGFramework-GGClient/blob/7c3f47e9ca44938930c9030b869ed7c4409cc77c/ClientStartup/Runtime/StartupHandoff.cs) 接管。
2. 对照 [Demo 校验器](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/tools/ci/boot.py) 检查 `entered`、`released` 和 `responses`。将报告副本中 `late` 的响应者换成第三次的会话，即使对象总数不变也应失败。
3. 在知识库根目录运行 `python tools/check/boot_evidence.py` 重算表格，运行 `python -m unittest discover -s tools/check -p test_boot_evidence.py` 检查错误顺序、旧订阅、重复交接和跨批次记录。原始归档复核见[维护说明](../../tools/check/README.md#更新客户端启动恢复记录)。

## 验证边界

使用真实 Windows Player、Unity 对象、宿主销毁回调和锁定的启动包。配置是临时文件，会话由可控等待模拟，大厅是带事件响应的测试对象。该入口与[完整登录和大厅链路](GGFramework完整业务流程与真机验证.md#登录进入大厅)分别执行。实验没有模拟真实网络超时、账号切换、操作系统强杀或设备内存压力。对象归零不能推断进程内存或显存已经回落。

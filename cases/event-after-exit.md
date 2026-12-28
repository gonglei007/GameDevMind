# 窗口退出后仍收到刷新事件

按问题查找　[游戏越玩越卡](../docs/按遇到的问题查找.md#游戏越玩越卡) · [关闭界面后仍然收到事件](../docs/按遇到的问题查找.md#关闭界面后仍然收到事件)

[失败案例与反向验证](../docs/工程专题/失败案例与反向验证.md) · [Unity 测试](https://github.com/gonglei007/GGFramework-Demo/blob/9ca10209afc5823552e29404c2c4fc3217e913cf/unity_project/Assets/FrameworkShowcase/Tests/Editor/FailureControlTests.cs) · `EventAfterExit`

## 故障现象

已离开界面却仍收到事件。

对象回池后也可能收到旧事件。见[场景生命周期实测](../docs/工程专题/Unity场景生命周期与状态恢复实测.md)，在闲置时和重新租出后各触发一次旧命令，区分漏退订与租用序号失效。

## 复现条件

同一发布者保留两个订阅，先广播一次，退出其中一个，再广播一次。

## 错误实现

窗口退出时只清理可见内容，遗漏 `publisher.RemoveListener(screen.Refresh)`。发布者仍能沿委托找到订阅者。

## 诊断过程

先确认两名监听者都能收到第一条消息。离开时只更改一个订阅，再看第二条消息分别到了谁。

## 根因证据

退出者收到第二条消息，同时另一个监听者两次都收到。发布者确实仍有通向退出者的调用路径。

另外复核[托管对象可达性](../docs/历史技术复核.md#托管对象可达性)。2026-12-25 在 Windows 使用 .NET SDK 10.0.401、运行时 10.0.12，针对[同一提交的面板实验](https://github.com/gonglei007/GameDevMind/blob/7600fae30f4f6f3b9075905ec6e35617e870e36e/code/gamedevmind/2.技术能力/2.1.7.平台开发/version_probes/reachability/Program.cs)运行以下命令。

```sh
dotnet run --configuration Release --project 'code/gamedevmind/2.技术能力/2.1.7.平台开发/version_probes/reachability/Reachability.csproj'
```

输出为 `cycle collected, rooted cycle retained, unsubscribed cycle collected`。两个互相引用的面板失去外部根后可回收。静态事件仍持有订阅时，两者继续存活，退订后弱引用目标消失。这个实验检查可达性，前面的 Unity 实验检查退出后的行为。

## 修复方案

把订阅和解除放在同一所有者下。按原方法解除，保留其他订阅。使用匿名委托时应保存注册时的实例，避免重新构造一个不同的闭包。

## 修复前后对照

| 观察量 | 错误侧 | 修复侧 |
|---|---|---|
| 退出后的回调次数 | 1 | 0 |

## 自动化回归

同时断言存活者收到两次，防止用清空整个事件列表得到假通过。

[复现命令与原始证据](../docs/工程专题/失败案例与反向验证.md#客户端复现)

## 剩余风险

通过 `UnityEvent` 观测残留调用。局部变量仍引用对象，不能据此计算泄漏字节或断言 GC 的回收时机。

## 图谱知识点映射

[内存管理](../mds/1.基础能力/1.1.6.内存管理.md) · [全部案例](README.md)

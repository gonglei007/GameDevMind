# Unity 插件初始化与回调隔离实测

[工程专题](README.md) · [客户端中间件](../../mds/3.研发能力/3.1.7.客户端中间件.md#重进战斗如何隔离插件回调) · [战斗交互与回放](战斗交互与回放.md) · [运行记录](../工程实践/GGFramework工程验证.md#插件初始化与回调隔离)

**两个宿主都在等登录，凭什么判断回调属于谁？** 玩家关掉旧界面又打开新界面。此时两次操作的状态都可能是 `LoggingIn`。如果回调到达时才去查当前会话，旧身份可能短暂进入新界面，随后又被正确结果覆盖。只看最后显示的帐号就会漏掉这次错误。

[重进战斗收到旧回调](../../cases/plugin-restart.md)讨论可选插件失败时如何降级。这里选用必须明确成功才能登录的渠道会话。两者都要隔离过期结果，失败后的业务选择不同。

## 两次退出，分别把什么留在队列里

2026-12-29 · Windows x64 Mono Development · Unity 6000.7.0f1 · D3D11。[主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52433274530/job/162198159174) · [原始记录](../工程实践/验证记录/Unity-Middleware.json) · [Player 剧本](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/unity_project/Assets/FrameworkShowcase/MiddlewarePlayer.cs) · [宿主与适配器](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/unity_project/Assets/FrameworkShowcase/MiddlewareHost.cs) · [校验器](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/tools/ci/middleware.py)

| 退出时点 | 投递 / 处理 | 新会话初始化 / 登录 | 宿主销毁 / 插件释放 | 队列剩余 |
| --- | --- | --- | --- | --- |
| 初始化中 | 4 / 4 | 2 / 1 | 2 / 2 | 0 |
| 登录中 | 5 / 5 | 2 / 1 | 2 / 2 | 0 |

- **初始化中退出。** 旧会话首次调用 `Login()`，先进入初始化。工作线程把成功通知放入队列。销毁旧宿主，新宿主开始初始化后才取出通知。新会话仍忙，事件列表为空。
- **登录中退出。** 先多交付一条初始化成功通知，让旧会话进入登录。旧登录结果入队后销毁宿主。等新会话也开始登录，再交付旧身份。新会话仍在等待，身份为空。

每轮另外还有三条排队通知，依次是有效登录结果、重复登录结果、退出后才处理的结果。表中只统计经队列交付的通知。新会话的初始化失败、旧尝试重放和重试成功由主线程直接调用，未算入工作线程投递数。

## 怎样分开验证三种过期结果

| 风险 | 故意改变交付顺序 | 中途必须看到什么 |
| --- | --- | --- |
| 旧宿主影响新宿主 | 旧通知留到新宿主进入相同状态后交付 | 旧会话仍关闭，新会话没有提前完成 |
| 同一宿主里旧尝试抢先完成 | 第一次初始化失败，重试时再让第一次返回成功 | 仍在初始化，只有一次失败事件，尚未调用渠道登录 |
| 当前操作重复完成 | 成功后改用另一身份再次回调 | 接受的身份对象未被替换，成功事件只出现一次 |

两轮新会话都按 `InitializationFailed → Initialized → LoginSucceeded` 发生状态通知。初始化期间再次请求初始化或登录会被拒绝。第一次失败后会话回到未初始化，再调用一次 `Login()` 才会重新初始化并继续登录。这里没有自动重发业务请求。

## 哪一层负责隔离

1. **插件适配器负责线程交接。** [IChannelSdk](https://github.com/gonglei007/GGFramework-GGUser/blob/a5af63f08d8e0991881077d2596774a21e53c51e/GGUser/Packages/com.gonglei.ggframework.gguser.channels/Runtime/IChannelSdk.cs)要求在会话所属线程交付。测试用 `Task.Run` 将捕获的原始委托放进并发队列，Player 驱动在主线程取出执行。单纯切回主线程仍可能交付过期结果。
2. **会话负责检查操作归属。** [ChannelSdkSession](https://github.com/gonglei007/GGFramework-GGUser/blob/a5af63f08d8e0991881077d2596774a21e53c51e/GGUser/Packages/com.gonglei.ggframework.gguser.channels/Runtime/ChannelSdkSession.cs)把完成委托绑定到发起时的操作。只有 `operation.Complete()` 成功才应用结果。适配器若丢失原委托，转而把旧结果交给新操作，就绕开了这项保护。
3. **宿主负责退出。** Unity 销毁对象时，宿主在 `OnDestroy` 里退订并释放会话。下一帧检查宿主已销毁、会话关闭、无身份、无在途操作。随后再执行队列里留下的通知，重复释放会话，检查插件只释放一次、回调字段清空、队列归零。若插件必须跨场景存活，应该将会话交给常驻宿主管理，页面只释放自身订阅。

## 复跑与定位

- 按 [Demo 复现说明](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/documents/player-middleware.md#复现)重建相同提交的 Win64 Player。在 Demo 根目录执行 `python tools/ci/middleware.py --output ./output/middleware-01`，每次换新目录。没有报告时查看 `middleware-private/player.log`。
- 打开 `public/middleware.json`。旧帐号闪现先查 `lateIsolated` 和 `events`。重试后登录执行两次，查 `retryIsolated`、`starts` 和 `logins`。退出后仍有通知，先比较 `posted` 和 `pumped`，再查 `closed`、`disposed` 与 `detached`。
- 在知识库执行 `python tools/check/middleware_evidence.py` 重算上表。运行 `python -m unittest discover -s tools/check -p test_middleware_evidence.py` 验证错误顺序、身份替换和释放异常能被拒收。[更新证据](../../tools/check/README.md#更新插件初始化与回调隔离记录)时还要核对渠道包版本、源码和同轮作业。

**验证边界**　实跑使用 [Demo 依赖锁](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/unity_project/Packages/packages-lock.json)中的 GGUser Channels preview.2，渠道实现是可控测试适配器。验证了 Windows Player 中宿主销毁与重建，没有验证厂商原生线程停机、系统杀进程、真实渠道登录、服务端鉴权、支付或移动真机。旧版接口和验单责任见 [GGFramework 用户与 SDK 接入实践](../工程实践/GGFramework用户与SDK接入实践.md#三条路径与版本边界)。

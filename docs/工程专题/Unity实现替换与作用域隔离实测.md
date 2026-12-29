# Unity 实现替换与作用域隔离实测

[工程专题](README.md) · [快速开发框架](../../mds/4.生产能力/4.3.1.快速开发框架.md#换实现后谁负责清理旧页面) · [技能资源生产与交付](技能资源生产与交付.md) · [运行记录](../工程实践/GGFramework工程验证.md#实现替换与作用域隔离)

**换了读取实现，为什么还要测退出？** 技能预览页从内存取数，进入游戏后从文件取数。两边都读出了同一个图标。此时换帐号再打开同名页面，如果旧页的订阅没有解除，下一次事件就可能落在旧页上。订阅总数即便是 1，也不一定是正确的那一个。

[换加载器后读错版本](../../cases/loader-contract.md)检验技能包的版本、格式与引用。本实验缩小输入范围，重点检查同样的解析逻辑能否跨来源使用，谁负责关流、解绑和销毁对象。

## 最少需要替换什么

两个读取器都通过 `Open()` 提供输入流。一个返回只读内存流，一个打开临时文件。业务代码统一读取三行内容，检查版本、技能 ID 和图标名，完成或抛错时都关闭流。每轮结束还要独占重开文件并删除它。

| 顺序 | 首次读取 → 换会话后 | 预期版本 v2 | 要求 v1 | 清理异常 |
| --- | --- | --- | --- | --- |
| 第一轮 | 内存 → 文件 | 均为 `fire/flame` | 两次拒绝 | 0 |
| 第二轮 | 文件 → 内存 | 均为 `fire/flame` | 两次拒绝 | 1 个预设异常 |

每轮两种来源各打开两次。第一次取有效值，第二次故意要求不匹配的版本，不能从上一次的缓存返回成功。实验在会话边界显式传入另一个读取器，没有替换进行中的任务。

## 如何判断事件交给了谁

2026-12-29 · Windows x64 Mono Development · Unity 6000.7.0f1 · D3D11 · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52433274530/job/162198159174) · [原始记录](../工程实践/验证记录/Unity-Scopes.json) · [Player 源码](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/unity_project/Assets/FrameworkShowcase/ScopesPlayer.cs) · [校验器](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/tools/ci/scopes.py)

旧会话打开左右两页。每到一个观测点就广播一次，右列记录三个页面各自累计响应的次数。销毁操作后等一帧再数测试对象。两轮各自核对，结果相同。

| 采样时点 | 订阅 / 对象 | 旧左 · 旧右 · 新左 |
| --- | --- | --- |
| 打开两页 | 2 / 2 | 1 · 1 · 0 |
| 关闭左页 | 1 / 1 | 1 · 2 · 0 |
| 替换会话 | 1 / 1 | 1 · 2 · 1 |
| 停止客户端 | 0 / 0 | 1 · 2 · 1 |

- **关页。** 连续关闭左页两次。旧左的响应停在 1，右页继续收到第二次广播。若两个页面都停止响应，先查是否错误释放了共同的父作用域。
- **换会话。** 保留模块，退掉旧会话，重新打开同名左页。此时只有新左增加一次。若把这次响应错误地加给旧左，三个页面合计仍是 4，逐页核对才能发现问题。
- **停止。** 连续调用两次 `Stop()`，再发一次广播。所有计数保持不变，订阅数和仍存活的测试对象数都为 0。

后三次广播前还分别直接重放旧左、旧右和新左的过期回调。解除订阅只阻止后续广播，已拿到委托的调用者仍可触发它。页面用创建时的令牌拒绝这三次交付。因而要同时看 `ignored` 和逐页响应。

## 谁负责释放

[GameClient](https://github.com/gonglei007/GGFramework-GGClient/blob/284b9b17d03226c0cd9bedf2b5a51b06eb379ca0/ClientRuntime/Runtime/GameClient.cs) 管理模块和会话。页面借用 `SessionContext`，只释放自己通过 `CreateChild` 创建的 [ClientScope](https://github.com/gonglei007/GGFramework-GGClient/blob/284b9b17d03226c0cd9bedf2b5a51b06eb379ca0/ClientRuntime/Runtime/ClientScope.cs)。页面把自身登记给子作用域，清理时退订并请求 Unity 销毁对象。

两轮的清理顺序都是 `left,right,guard,left,module`。前两个名称分别对应关页和换会话。停止时先让作用域树的令牌失效，随后逆序执行清理。新左页最后登记的 `guard` 最先执行，检查模块、会话和页面均已失效。第二轮在这里抛出指定异常，仍要释放新左和模块，最后由调用者收到聚合错误。

**验收时要区分错误来源。** 第一轮必须无错。第二轮只接受指定的一个错误，还要验证客户端已停止、会话和根引用已清空。不能把捕获任意异常当成测试成功。

## 用商店异步加载交叉检查

[商店图标批次](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/unity_project/Assets/FrameworkShowcase/FrameworkShowcase.Shop.cs)用另一种方式隔离过期结果。取消时先清空当前批次，再取消等待并清理持有的图标。回调要验证批次身份。这里使用 Demo 自己的批次对象，不能把它算成 `ClientScope` 的第二份独立实现。

在[双端冒烟源码](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/unity_project/Assets/FrameworkShowcase/ShowcaseSmoke.Shop.cs)和[逐项记录](../工程实践/验证记录/Unity-Demo.json)中查找 `Shop batch `。Editor 和 Windows Player 各核对 8 条断言。重点看两个时点。

- **部分成功后取消**　前两个图标已到，另两个正在等待。取消后已交付的副本销毁，两个迟到结果被忽略，排队项没有继续启动，持有数回到 0。
- **退出后立刻重开**　旧批次还有两项在途。新目录应完成自己的加载，旧结果不能混入，重开后的有效图标仍由新批次持有。

**如何核对计时**　在 `editor-smoke` 下找到 `smokeTiming` 的 `shop` 行。用 `checks - delta` 和 `checks` 作为断言数组的起止下标，包含起点、不含终点。图标批次的 8 条断言都要落在这个区间内。区间还包含配置与资源持有检查。当前阶段总数和耗时见[成熟度报告](../内容成熟度.md#unity-实现替换与作用域隔离)。

这组检查与上面的同步读取实验共享一次 CI 作业。它覆盖商店的异步请求和取消，未比较卸载 CsAsync 后的协程回退行为。

## 复现和边界

按 [Demo 复现说明](https://github.com/gonglei007/GGFramework-Demo/blob/626811a14fff12a709982918d541bb13d22b5555/documents/player-scopes.md#复现) 构建对应提交的 Windows Player。在 Demo 根目录执行 `python tools/ci/scopes.py --output ./output/scopes-01`，每次选新目录。先看 `scopes-private/player.log`，两轮都通过才发布 `public/scopes.json`。

在知识库执行 `python tools/check/scope_evidence.py` 重算表格。执行 `python -m unittest discover -s tools/check -p test_scope_evidence.py` 验证错误页面响应、资源残留和顺序错误都能被拦截。更换运行记录时按[登记说明](../../tools/check/README.md#更新实现替换与作用域隔离记录)同步版本、作业和原始报告。

**一次失败怎样处理**　[PR 首次作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52319384665/job/161811410459)在 `core-editmode` 阶段以退出码 `-1073741819` 结束，Windows 记录了 Unity 进程访问冲突，尚未执行本实验。[同提交重新运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52319384665/job/161832056377)通过，未调整门禁。根因未确定。[合并提交](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52334140997/job/161868314761)随后独立通过。上表来自增加 Editor 分阶段计时后的同轮主线复测。

**适用条件**　小型同步读取、主线程生命周期、相互独立的页面订阅。来源变化时调用方能明确指定版本和关闭责任。若多个页面共享同一底层句柄，需要另行设计引用计数或租约。

**验证边界**　使用锁定的 ClientRuntime 0.1.3 和真实 GameObject，事件源与三行数据是测试夹具。`displayed` 记录测试对象名称，未验证屏幕显示。过期回调按确定顺序交付，未覆盖线程竞争、移动系统强杀、真实资源包或流式取消。

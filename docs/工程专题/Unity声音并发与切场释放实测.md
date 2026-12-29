# Unity 声音并发与切场释放实测

[工程专题](README.md) · [声音](../../mds/2.技术能力/2.1.4.声音.md#延伸实践) · [小地图点选与切场验收](小地图点选与切场验收.md) · [运行记录](../工程实践/GGFramework工程验证.md#声音并发与切场释放)

**一声警报被后来的脚步声打断，音效计数却始终是 2。** 查声部数量只能知道池是否已满。要查清谁被替换，还得跟踪原来的两个播放组件各自绑定了哪个片段，播放位置是否继续前进。

## 先按症状选对照

| 现象 | 先保留什么 | 怎样判定 |
|---|---|---|
| 第三声出现时第一声消失 | 两个 AudioSource 引用、片段标识、播放位置 | 先放 A、B，再放 C。若原来的两个组件由 AB 变成 CB，且 B 的游标继续前进，先检查业务池轮转 |
| 从暂停界面回来，声音提前响了 | 应用暂停标志与焦点标志，分别记下每次变化 | 失焦期间取消暂停，或暂停期间恢复焦点，都应继续阻止新音效请求 |
| 背景声回来了，却从头开始 | 暂停前、暂停后、解除最后一个条件当下和稍后的采样位置 | 解除当下不应回到零，下一次观测还要看到游标继续前进 |
| 切场后新场景突然无声 | 旧宿主声源数、两类片段的存活状态、新场景播放位置 | 旧场景先释放通道再卸载。确认临时片段已销毁，共享片段仍在，新声源的游标继续前进 |

如果声部没有被替换，但声音叠加时破裂，转到 [PCM 削波案例](../../cases/cue-clipping.md)看混音前后的峰值。静音片段实验无法检验失真。

## 两轮实测

2026-12-29 · Windows x64 Mono Development · Unity 6000.7.0f1 · D3D11。使用 Demo 锁定的 [GGAudio preview.2](https://github.com/gonglei007/GGFramework-GGAudio/blob/b9d35f696c182fa3a6f1f41c163b35527d47e766/Runtime/AudioChannels.cs)。[主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52517245508/job/162487587449) · [原始记录](../工程实践/验证记录/Unity-Audio.json) · [Player 脚本](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/unity_project/Assets/FrameworkShowcase/AudioProbePlayer.cs) · [校验器](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/tools/ci/audio.py)

![两轮背景声播放位置，暂停期间持平，解除全部限制后继续前进](../../images/benchmarks/audio-cursors.svg)

横轴按观测顺序等距排列，不能从斜率推算速度。浅色带标出仍有至少一个暂停条件成立的三次采样。第一轮先暂停再失焦，先取消暂停再恢复焦点。第二轮先失焦再暂停，先恢复焦点再取消暂停。每轮都在两个条件同时成立和只剩一个条件时各请求一次音效。

表中游标均以片段采样点计。暂停观测窗从第一次读取暂停游标算到只剩一个条件时的采样，不含触发暂停后等待首次采样的约 0.15 秒。B 和 C 指前后播放的音效片段。最右列单独跟踪新场景对 C 的借用，比较旧场景释放之前和卸载之后的播放位置。

<!-- audio:start -->
片段采样率 24000 Hz，Player 报告的输出采样率 48000 Hz。加载场景数从 1 回到 1。

| 轮次 | B 抢占前 → 后 | C 接管后 | 暂停观测窗（秒） | 解除最后条件 → 稍后 | 切场前 → 后 |
|---|---:|---:|---:|---:|---:|
| 先暂停 | 8192 → 14336 | 6144 | 0.501 | 14336 → 19968 | 5120 → 10240 |
| 先失焦 | 8192 → 14336 | 6144 | 0.501 | 14336 → 20480 | 5120 → 10240 |

两轮的临时片段均随播放器销毁，调用方持有的四个片段在旧场景卸载后仍存活。两次切换共卸载四个场景，最终检查的对象引用均已失效。
<!-- audio:end -->

## 关键操作为什么要分开

1. **先固定声部身份。** `AudioChannels(owner, 2)` 只有两个音效声部，另有一个循环通道。第三个请求按轮转顺序停止第一个声部并绑定 C。实验在第三声之前按片段找到原组件，之后沿用同一引用。如果每次重新查找正在播的片段，容易漏掉错误替换。
2. **暂停、停止、拒绝是三个结果。** 本例暂停循环通道，已开始的音效则停止，新的音效请求返回失败。恢复后只让循环通道续播。校验既看 `isPlaying`，也比对 `timeSamples`。只测最终能否播出，会漏掉暂停期间短暂误播或从头重播。
3. **先释放宿主，再卸载场景。** 两个场景各自创建通道，短暂同时播放 C。在旧场景仍加载时重复调用旧通道的 `Dispose()`，检查后续播放请求被拒绝。等一帧再查声源数，避免场景卸载顺带销毁对象，掩盖宿主忘记释放的问题。
4. **最后由所有者销毁片段。** [OwnedClipPlayback](https://github.com/gonglei007/GGFramework-GGAudio/blob/b9d35f696c182fa3a6f1f41c163b35527d47e766/Runtime/OwnedClipPlayback.cs) 接管一个独立临时片段。AudioChannels 借用 A、B、C 和循环片段。调用方等新场景也结束后才销毁这四个片段。把共享的 C 交给临时播放器会让两个场景的生命周期相互干扰。

## 为什么有记录还会判失败

开发机第一次运行已写出两个场景切换过程，但进程未在 150 秒内正常退出，启动器按超时拒绝发布。本机在原时限下重新启动，约 27 秒后正常退出。没有定位首次超时的根因。

CI 也有过依赖下载中断、runner 失联，以及 PlayMode 前 Unity Data Store 初始化失败的情况。后一种错误先查 `Logs/Editor-UDS.log`，确认测试是否真正开始。[启动脚本](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/tools/ci/Invoke-UnityRegression.ps1)会等同一工程的服务退出再打开下一阶段。[PR 作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/51985104924/job/160974532833)和[合并后首次运行](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52067179073/job/161003684938)都曾在 Editor 冒烟的粒子发射检查超时。两次都没有启动本专题的 Player，不能据此判断声音功能。后续主线改为在激活时检查短促的粒子发射，并单独核对自然回收。见[完整回归](../工程实践/GGFramework工程验证.md#完整回归)。

这里的图表只取上方通过的主线作业，未拼入本地两次样本。复核时同时检查进程返回值、运行标识与归档时间，避免把旧文件当成本次成功。

## 方案取舍与复现

- **普通高频反馈**　接受旧声被截断时，固定池轮转成本可控。若警报或对白必须完整播放，先预留独立声部或比较重要性再决定是否接纳。这里没有验证优先级调度，也没有测 Unity 全局声部耗尽。
- **切换场景时仍需持续播放**　跨场景片段的所有者应活得比借用者久。本例验证两个场景先重叠再分离。它没有测资源包卸载、流式解码、无缝衔接或长期内存趋势。
- **复跑**　按 [Demo 操作步骤](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/documents/player-audio.md#如何实跑)构建当前提交的 Windows Player，在新的输出目录运行 `python tools/ci/audio.py --output ./output/audio-01`。先看 `public/audio.json`，再按[原始归档核对方法](Unity客户端与服务端结算联调.md#怎样复跑和否决结果)比对同轮十五份报告。
- **故障注入**　在知识库根目录运行 `python -m unittest discover -s tools/check -p test_audio_evidence.py`。测试只改内存副本，模拟抢错声部、暂停漂移、提前销毁共享片段及退出残留。

实验直接调用暂停、焦点接口，使用现场创建的静音 PCM。它验证 Windows Player 中组件和游标的变化，未覆盖系统后台事件投递、耳机切换、移动真机、扬声器输出、听感和端到端延迟。

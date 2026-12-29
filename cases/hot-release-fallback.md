# 热更候选失败后，旧表和 Lua 还能一起用吗

按问题查找　[热更新后无法进入游戏](../docs/按遇到的问题查找.md#热更新后无法进入游戏)

[案例目录](README.md) · [跨模块综合案例](../docs/工程实践/GGFramework工程验证.md#跨模块综合案例)

**复现**　Unity 6000.7.0f1，Windows。按 [Demo 步骤](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/documents/cross-module-regression.md#热更新中的旧版本可用性)构建示例包后，运行 **Run Smoke Tests**。对照[断言源码](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/unity_project/Assets/FrameworkShowcase/HotUpdate/ReleaseExercise.cs)。

## 背景

活动表和奖励脚本分别存放在 `table` 与 `asset` 两组目录。GGHotUpdate 负责候选安装，GGLua 管理补丁会话，ToLua 实际执行奖励函数。要验证的是候选被拒绝后，当前版本还能否被业务读取和调用。

## 症状

面板仍显示 v2，但当前目录可能已被污染，或者旧 Lua 实例过早释放。只检查安装函数返回失败，无法发现这两类损坏。

## 排查过程

1. 先用不兼容版本请求，确认未安装。再装表格 v1，读取 `items.csv` 的 `1,10`。给 v2 提供损坏的压缩包，要求回退到差异下载，复用一个文件、下载一个文件，读到 `1,20`。
2. 分别激活资源 v1 和 v2。用同一输入调用 `Grant(7)`，返回值应从 7 变为 14。检查废弃文件仅留在旧目录，再验证同版本跳过及等长损坏文件的拒绝与修复。
3. 分别让 Lua 文件摘要错误、语法错误。前者不进入解释器，后者在候选实例中失败。后者须保留原实例且仍能返回 14。
4. 重新打开已安装的 v2，用新实例执行同一函数，再注入表格内容检查主动拒绝和激活前取消。记录被拒绝的是哪一步，避免把“下载失败”和“已切换又回滚”混为一谈。

## 根因分析

安装目录、当前版本指针和进程内实例各有生命周期。指针没变不保证文件内容完好，文件能读也不保证虚拟机仍能调用。失败路径比成功路径更容易提前释放旧实例。

## 解决方案

保留最后一次可用的两组目录，候选通过检查再发布。拒绝后用 `ReadActive()` 重新取得两组指针，比对表格 v2 和修复后的资源目录。从当前表目录重新打开文件，再通过重开后保留的补丁会话调用奖励函数。任一目录变化、表值丢失、Lua 调用报错或返回 7 都应失败。

## 效果

回归在连续失败后同时读到 `1,20` 和返回值 14。14 条发布断言还包含不兼容版本拒绝与旧清单迁移。表值与脚本返回值是两个独立观测点，脚本没有用这行表数据计算奖励。

[主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52517245508/job/162487587449) · [归档](../docs/工程实践/验证记录/Unity-Demo.json)　检索 `PASS: Release`，在 `editor-smoke` 和 `player-smoke` 各核对 109 条，其中 6 条验证受保护登录逐轮只到达一次。

- 原有单组 14 条、下载 23 条、发布集合 31 条、保护与受保护启动 10 条。
- preview.7 增加 7 条核对撤回与隔离并存、日志写入失败、离线恢复、相同内容续期、过期边缘数据、传输超时和登录取消。
- preview.8 再增加 5 条，分别核对两次撤回写入失败后的保护、撤回意图写入受阻时重读主日志、离线前的授权、无效业务数据下的健康回退版本和 50 个文件共用一次镜像切换。
- preview.9 增加 6 条，覆盖重复 404 后的镜像冷却、灰度未命中和暂停时的稳定首装、灰度命中后的业务结果、离线救援遵守撤回、连续启动失败后保留健康版本，以及提交选择前拒绝 Lua 运行错误。
- preview.10 增加 7 条。先看隔离后第三次启动是否恢复随包基线、稳定版本续期是否保留虚拟机。再检查选择记录损坏、旧版本损坏且另一份暂时不可读时的恢复。最后分别让候选脚本超过指令限制、超过堆内存限制、返回小数奖励，观察候选是否被拒绝。

### 表、Bundle 和 Lua 一起切换时

[发布集合实验](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/unity_project/Assets/FrameworkShowcase/HotUpdate/ReleaseExercise.Sets.cs)把三组放在同一版本下。切到 v2 时同时核对表值 20、Bundle 文本末尾的版本 v2 和奖励 14。逐个拒绝损坏的表、Bundle、脚本、语法错误的 Lua，再取消一次候选，确认原版本仍可用。离线重开后整体回退，核对三项都回到 v1 的 10、v1 和 7。独立检查等长损坏时也能恢复上一组。

### 下载和版本选择记录损坏时

先中断一组传输，再继续请求。用返回的字节区间与最终内容复核断点，服务忽略 Range 时应安全重下。若另一组失败，允许复用已经验证的文件，不能切到半套资源。最后破坏当前选择记录，检查能否从已提交的备份恢复。两份记录都坏时，普通下载流程需要重新获取，不能从目录名猜测有效版本。若启用了随包救援，另测用经过验证的随包内容修复选择记录，确认允许的最低序号没有下降。把传输进度、版本选择和表值分别记录，才能区分下载成功与切换成功。

### 服务端要求回滚时

在[下载实验](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/unity_project/Assets/FrameworkShowcase/HotUpdate/ReleaseExercise.Downloads.cs)里分开观察慢速但持续传输、长时间停滞和整个会话超时。再看[恢复实验](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/unity_project/Assets/FrameworkShowcase/HotUpdate/ReleaseExercise.Recovery.cs)。持久化被阻断时，不能向服务端确认回滚。写入成功后连续两次离线重开，确认仍使用回滚版本。只检查当前内存里的表值会漏掉后一种失败。

### 撤回后怎样验证重启

在[发布保护实验](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/unity_project/Assets/FrameworkShowcase/HotUpdate/ReleaseExercise.Protection.cs)中，先确认撤回的版本不能再被手工回退选中。破坏安全副本后离线重启，检查已撤回的版本仍不可用。另跑启动失败场景，第一次未确认可重试，重复失败后应隔离失败版本并恢复健康版本。这些是本地样本的恢复行为，线上灰度策略还需独立验证。

## 经验教训

适合分组下载、进程内切换补丁的桌面样例。内容校验通过注入拒绝来测，未遍历真实表结构。离线重开覆盖了正常退出后的恢复。仍需在写入、指针切换和清理时分别模拟断电及并发读取，才能评价崩溃一致性。本例未测 CDN 或移动原生插件。

## 图谱知识点映射

- [4.2.3 游戏数据文件](../mds/4.生产能力/4.2.3.游戏数据文件.md)
- [6.2.3 产品热更新](../mds/6.运营能力/6.2.3.产品热更新.md)

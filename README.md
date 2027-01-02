<div align="center">

<p>
  <img src="./images/brand/gamedevmind-logo-v1.png" width="300" alt="GameDevMind Logo">
</p>

<a id="游戏开发--技术图谱"></a>

# 游戏开发图谱

**GameDevMind** · 面向游戏程序员和技术负责人的开源知识库<br>
用可运行的示例复现问题，用回归测试验证修复

<p>
  <a href="https://github.com/gonglei007/GameDevMind/stargazers"><img src="https://img.shields.io/github/stars/gonglei007/GameDevMind.svg" alt="GitHub Stars"></a>
  · <a href="README.en.md"><strong>English</strong></a>
  · <a href="LICENSE.md">MIT</a>
</p>

[动手实验](#动手实验) · [能力图谱](#六大核心能力域) · [工程实践](#ggframework-工程实践) · [AI 研发](#ai-研发与应用) · [社区案例](#其他项目如何使用-gamedevmind) · [交流](#参与与联系)

<!-- BEGIN GENERATED:content-stats -->
[124 篇文档](INDEX.md#统计口径) · 2 类示例 · 88 个案例
<!-- END GENERATED:content-stats -->

</div>

## 动手实验

**[进入交互实验室 →](https://gonglei007.github.io/GameDevMind/nav/labs.html)**　18 个浏览器实验，按问题搜索，改参数看结果。

### [雾港寻路](https://gonglei007.github.io/GameDevMind/code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/path.html) · 为什么绕路反而更省？

看「同图跑到底」。BFS 直穿泥地，走两步花费 5 + 1 = 6。Dijkstra 和 A* 绕行四步，只花 4。把「进入泥地」调到 2，直路的代价就降到 3。对照[搜索源码](code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/search.js)和[回归测试](code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/check_path.cjs)核算每一步。

### [移动同步](code/artile-sample-code/03-rd/03-sync/README.md) · 终点一致，途中还会回弹吗？

在仓库根目录用 Python 3.11 或更高版本运行双人移动模拟，只需标准库。

```bash
python code/artile-sample-code/03-rd/03-sync/net_sync.py
```

两名玩家各发送 31 条输入，单向模拟延迟为 100 毫秒。队列清空后，输出中每名玩家的 `client` 和 `server` 坐标应一致。要判断途中有没有跳变，还得对照[角色回弹案例](cases/network-reconciliation.md)和[本机 UDP 弱网实验](code/gamedevmind/3.研发能力/3.2.2.网游网络同步/weak_network/README.md)逐次检查校正量。

### [结算故障](code/gamedevmind/3.研发能力/3.2.1.服务端底层架构/settlement_recovery/README.md) · 进程退出后，奖励还能再发吗？

同一条 Redis 消息还在等确认，钱包里却可能是 0 分，也可能是 10 分。沿着[两次退出的时间线](docs/工程专题/服务端多进程与故障恢复实测.md#事务中断)，查 PostgreSQL 中的回执，判断该重试还是直接确认消息。

> [!TIP]
> **GGFramework · Unity 实践**
>
> 同一资源加载两次，应该释放几次？网络请求失败后，如何恢复？
>
> **[查看六篇实践 →](#ggframework-工程实践)** · [运行 Demo](docs/工程实践/GGFramework.md#运行一次完整体验)

## 从这里开始

**[按遇到的问题查找](docs/按遇到的问题查找.md)**

- **入门**　[新人入门](mds/topics/推荐阅读路径.md#路径-a新人入门线) · [阅读说明](mds/阅读说明.md)
- **进阶**　[研发实战](mds/topics/推荐阅读路径.md#路径-b研发实战线) · [上线运营](mds/topics/推荐阅读路径.md#路径-c上线运营线)
- **查找**　[文档索引](INDEX.md) · [关键词索引](KEYWORDS.md)
- **方案**　[工程专题](docs/工程专题/README.md) · [技术决策](docs/工程专题/技术负责人决策指南.md)
- **动手**　[代码示例](code/README.md) · [案例诊断](cases/README.md)
- **AI 研发**　[AI 资料中心](docs/AI/README.md)

## 六大核心能力域

[交互式导航](https://gonglei007.github.io/GameDevMind/nav/) · [交互式知识全景](https://gonglei007.github.io/GameDevMind/nav/panorama.html)

<table width="100%" align="center">
  <tr>
    <td width="50%" valign="top" align="center">
      <p><a href="mds/1.基础能力/1.基础能力.md"><img src="./images/subjects/isometric-v2/01-foundations.png" width="240" alt="基础能力"></a></p>
      <p><strong><a href="mds/1.基础能力/1.基础能力.md">1. 基础能力</a></strong></p>
      <p>语言与算法</p>
    </td>
    <td width="50%" valign="top" align="center">
      <p><a href="mds/2.技术能力/2.技术能力.md"><img src="./images/subjects/isometric-v2/02-technical.png" width="240" alt="技术能力"></a></p>
      <p><strong><a href="mds/2.技术能力/2.技术能力.md">2. 技术能力</a></strong></p>
      <p>渲染与网络</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <p><a href="mds/3.研发能力/3.研发能力.md"><img src="./images/subjects/isometric-v2/03-development.png" width="240" alt="研发能力"></a></p>
      <p><strong><a href="mds/3.研发能力/3.研发能力.md">3. 研发能力</a></strong></p>
      <p>架构与玩法</p>
    </td>
    <td width="50%" valign="top" align="center">
      <p><a href="mds/4.生产能力/4.生产能力.md"><img src="./images/subjects/isometric-v2/04-production.png" width="240" alt="生产能力"></a></p>
      <p><strong><a href="mds/4.生产能力/4.生产能力.md">4. 生产能力</a></strong></p>
      <p>管线与工具</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top" align="center">
      <p><a href="mds/5.管理能力/5.管理能力.md"><img src="./images/subjects/isometric-v2/05-management.png" width="240" alt="管理能力"></a></p>
      <p><strong><a href="mds/5.管理能力/5.管理能力.md">5. 管理能力</a></strong></p>
      <p>团队与项目</p>
    </td>
    <td width="50%" valign="top" align="center">
      <p><a href="mds/6.运营能力/6.运营能力.md"><img src="./images/subjects/isometric-v2/06-operations.png" width="240" alt="运营能力"></a></p>
      <p><strong><a href="mds/6.运营能力/6.运营能力.md">6. 运营能力</a></strong></p>
      <p>发布与运维</p>
    </td>
  </tr>
</table>

<a id="知识全景"></a>

[高清图谱总览](exports/0.总览.png) · [知识分层说明](docs/知识结构分层规范.md)

<details>
<summary><strong>展开知识全景预览</strong></summary>

[![游戏开发技术图谱全景预览](overview/overview-h.png)](https://gonglei007.github.io/GameDevMind/nav/panorama.html)

</details>

<a id="可立即使用的资源"></a><a id="ggframework-工程实践"></a>
<a id="ggframework把知识点放进真实工程"></a>

## GGFramework · Unity 模块化游戏框架

在本知识库作者维护的 Unity Demo 中，试着重复加载同一资源、取消网络重试或关闭窗口，再对照源码追踪各模块的处理过程。

<p align="center">
  <a href="https://github.com/gonglei007/GGFramework-Docs#readme"><img src="./images/brand/ggframework-cover.webp" width="640" alt="GGFramework · Unity 模块化游戏框架"></a>
</p>
<p align="center">
  <strong><a href="https://github.com/gonglei007/GGFramework-Docs#readme">项目总览 →</a></strong> · <a href="https://github.com/gonglei007/GGFramework-Demo#readme">Demo 源码</a>
</p>

**[实践导读](docs/工程实践/GGFramework.md)** · **[运行步骤](docs/工程实践/GGFramework.md#运行一次完整体验)** · [验证记录](docs/工程实践/GGFrameworkUnity验证记录.md)

- [Core 基础能力](docs/工程实践/GGFrameworkCore基础能力实践.md) · [资源管理](docs/工程实践/GGFramework资源管理实践.md)
- [客户端网络](docs/工程实践/GGFramework客户端网络实践.md) · [UI 管理](docs/工程实践/GGFrameworkUI管理实践.md)
- [用户与 SDK](docs/工程实践/GGFramework用户与SDK接入实践.md) · [Lua 与热更新](docs/工程实践/GGFrameworkLua与热更新实践.md)

六篇实践固定在 Demo `e2a7586`（Unity 6000.3.13f1、Core v0.3.0）。复现请按导读检出该提交，体验当前版本请看项目总览。<br>
[自动化回归与 CI 复现](docs/工程实践/GGFramework自动化回归与CI.md)涵盖重复播放、退出流程与资源释放。

<a id="精选-ai-协作记录"></a>

## AI 研发与应用

<p align="center">
  <a href="docs/AI/README.md"><img src="./images/subjects/isometric-v2/07-ai-development.png" width="220" alt="AI 游戏开发：人工决策、AI 执行与验证"></a>
</p>

《AI游戏开发》六篇实践手册介绍如何拆分任务、与 AI 协作和验证结果。资料中心还收录了工程模板与应用专题。

<!-- BEGIN GENERATED:ai-stats -->
**[进入资料中心 →](docs/AI/README.md)** · 5 条 AI 协作记录
<!-- END GENERATED:ai-stats -->

<a id="精选代码示例"></a><a id="精选实战案例"></a>

## 代码示例与诊断练习

<details>
<summary><strong>展开精选示例与案例</strong></summary>

**代码示例**

- [内存池](code/gamedevmind/1.基础能力/1.1.2.C++语言/memory_pool/) · 比较分配策略与开销
- [客户端网络生命周期](code/gamedevmind/3.研发能力/3.1.4.客户端网络系统/client_network/) · 隔离旧回调，验证取消与重连
- [四叉树](code/gamedevmind/1.基础能力/1.2.2.数据结构/quadtree/) · 用空间分区筛选碰撞候选对象
- [帧同步 vs 状态同步](code/gamedevmind/2.技术能力/2.2.1.网络与通信/network_sync/) · 对比锁步与预测校正

**案例诊断**

- [SLG 循环引用](cases/memory-leak-slg.md) · 检查强弱引用与对象生命周期
- [MOBA 角色回弹复核](cases/network-reconciliation.md) · 追踪输入确认、重放与显示校正
- [开放世界卡顿复核](cases/drawcall-optimization.md) · 排查材质、合批与 UI 开销

</details>

<a id="延伸专题"></a>

[职业路径](mds/topics/游戏程序员职业发展路径.md) · [SLG 研运](mds/游戏研运资产样例-SLG手游（2D）.md) · [常见问题](mds/topics/常见问题.md)

## 其他项目如何使用 GameDevMind

### 开发流程与工具复现

- **Cats & Owl’s Diary** 将 GameDevMind 的开发方法写进了[项目专用的 Codex Skill](https://github.com/willzhan1983/Cats-Owl-s-Diary/blob/fb98d65e9ea23e5a3a958c81bacf73246a0fc4ca/.codex/skills/kids-html5-game-development/SKILL.md?plain=1#L8-L21)，涵盖小步修改、测试与素材管理。[项目规则](https://github.com/willzhan1983/Cats-Owl-s-Diary/blob/fb98d65e9ea23e5a3a958c81bacf73246a0fc4ca/AGENTS.md?plain=1#L1-L9)要求所有游戏开发任务参考这份指南，相关改动已在 [PR #85](https://github.com/willzhan1983/Cats-Owl-s-Diary/pull/85) 合并。
- **GameDevMind-mini** 用 Python [复现了目录生成、关键词检索和交互导航](https://github.com/SDD520-cpu/GameDevMind-mini/blob/eca426a08ed25dff5e0eb8c286a1b010e0264e02/README.md?plain=1#L69-L79)。开发者用 16 篇自编文档演示[索引生成器](https://github.com/SDD520-cpu/GameDevMind-mini/blob/eca426a08ed25dff5e0eb8c286a1b010e0264e02/gdm/indexer.py)，并编写了 [19 个单元测试](https://github.com/SDD520-cpu/GameDevMind-mini/blob/eca426a08ed25dff5e0eb8c286a1b010e0264e02/tests/test_gdm.py)。

### 技术选型与设计参考

- **NBC-3D-Networked-Battle** 在[开放世界调研](https://github.com/FridayNoob/NBC-3D-Networked-Battle/blob/e9321566120a48750a369331418c9f1e1930039b/Docs/%E6%96%B0%E9%A1%B9%E7%9B%AE%E6%96%87%E6%A1%A3/%E5%BC%80%E6%94%BE%E4%B8%96%E7%95%8C%E6%96%B9%E5%90%91%E8%B0%83%E7%A0%94.md?plain=1#L17-L20)中引用《网游网络同步》，比较状态同步、帧同步与兴趣区域管理（AOI）的取舍。项目随后[用九宫格计算玩家可见范围](https://github.com/FridayNoob/NBC-3D-Networked-Battle/commit/8de1a037716bc90069d96baa4895bf90593fc666)。
- **Croupier** 在[游戏运营后台调研](https://github.com/cuihairu/croupier/blob/9bbb2f798112c53bfbd5baf928bd47dceb692169/docs/research/commercial-backend-survey.md?plain=1#L139-L145)中参考了 GameDevMind 的 SLG 手游样例，梳理管理员权限、操作日志与高风险操作的二次确认。这份调研为[插件设计](https://github.com/cuihairu/croupier/commit/892335d4869f5805acd6b455d88bc388bfdcd2e6)提供了依据。
- **claude-vibecoding** 在[西班牙语调研文档](https://github.com/Emaleo0522/claude-vibecoding/blob/fd10c35dde6ebe3b766fd2db5ffd44203d84ad43/docs/game-dev-improvements.md?plain=1#L301-L314)中列出了从 GameDevMind 借鉴的六大知识领域和问题排查清单。开发者参考多个开源项目，[扩充了游戏设计文档并更新了编程助手的指令](https://github.com/Emaleo0522/claude-vibecoding/commit/a1108e0424fff068eeb8c39eaa87718d47f8a1aa)。

<a id="参与与交流"></a>
<a id="联系我们"></a>

## 参与与联系

发现一个反例？请在 [Issue](https://github.com/gonglei007/GameDevMind/issues) 中附上运行环境、最小输入、预期结果和实际输出。提交修复时，欢迎把能复现旧行为的测试一并放进 PR。

维护者可以从[检查清单](.github/workflows/README.md)找到对应的测试命令，在 [GitHub Actions](https://github.com/gonglei007/GameDevMind/actions) 查看运行记录。例如 [PR #163](https://github.com/gonglei007/GameDevMind/pull/163) 用同一组教学数据核对交互图表和 Python 回放结果。

**参与**　[贡献指南](CONTRIBUTING.md) · [更新记录](HISTORY.md) · [英文资料仓库](https://github.com/gonglei007/GameDevMind-EN)

**交流**　[讨论区](https://github.com/gonglei007/GameDevMind/discussions) · [QQ 群 242500383](https://qm.qq.com/cgi-bin/qm/qr?k=fy4Z65nE-5Jd1ay8FkJpDc9iPJyW3d38&jump_from=webapi)

**专栏**　[知乎《游戏开发图谱》](https://www.zhihu.com/column/c_2015116242835482449)

**咨询**　[顶游社](https://www.gltop.com?from=gamedevmind) · [gonglei@gltop.com](mailto:gonglei@gltop.com)

<details>
<summary><strong>贡献者与鸣谢</strong></summary>

感谢所有贡献内容、代码和建议的开发者：

[公雷](https://github.com/gonglei007) · [Atom](https://github.com/gameatom) · [管仲才](https://github.com/guanzhongcai) · [王栋](https://github.com/wangdng) · [KK](https://github.com/manchurio) · [陈运雄](https://github.com/chenyunxion) · [彭静](https://github.com/goddie) · [宋博](https://github.com/ax-jason) · [Hardy LYU](https://github.com/Colythme) · ……

特别鸣谢：

<a href="https://vika.cn?from=gamedevmind"><img src="./images/partners/GameDevMind_Baner/GameDevMind_Baner.001.png" height="100" alt="Vika"></a>
<a href="https://www.gltop.com?from=gamedevmind"><img src="./images/partners/GameDevMind_Baner/GameDevMind_Baner.004.png" height="100" alt="顶游社"></a>

</details>

<div align="center">

<img src="./images/brand/gamedevmind-logo-v1.png" width="240" alt="GameDevMind logo">

# GameDevMind

**Game engineering for programmers and technical leads**<br>
Reproduce a bug, inspect the code and test a fix.

[简体中文](README.md) · [Interactive map](https://gonglei007.github.io/GameDevMind/nav/) · [Examples](code/README.md) · [Case studies](cases/README.md) · [MIT](LICENSE.md)

</div>

GameDevMind is an open collection of game development experiments, diagnostic exercises and engineering guides. Each experiment below gives you a prediction to check against a running program. Most detailed guides and browser controls are in Chinese. The steps here include the labels and expected results you'll need.

## Try three experiments

### When is a four-step detour cheaper than a two-step shortcut?

Open the [harbor pathfinding lab](https://gonglei007.github.io/GameDevMind/code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/path.html) in a browser. The board starts with one muddy tile between the guard and the goal.

1. Under **同图跑到底** (compare routes), look at the **步数** (steps) and **代价** (cost) columns. Breadth-first search takes two steps and pays 5 + 1 = 6. Dijkstra and A* take four steps and pay 4.
2. Move **进入泥地** (mud entry cost) from 5 to 2. The direct route now costs 3. Which algorithms change their route?
3. Press **复位** (reset). Compare the [search implementation](code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/search.js) with the [independent distance checks](code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/check_path.cjs).

### Can a player snap back even if the final positions match?

From the repository root, run the two-player simulation with Python 3.11 or later. It uses only the standard library.

```bash
python code/artile-sample-code/03-rd/03-sync/net_sync.py
```

The model delays messages by 100 ms in each direction. One player reverses direction before stopping. The client applies each server correction and replays inputs the server has yet to acknowledge.

Look for `all 31 inputs acknowledged per player` and `all channels drained`. Each player's final `client` and `server` coordinates should agree. A player can still see a sudden correction along the way. Follow the [snapback case study](cases/network-reconciliation.md) and the [UDP loopback experiment](code/gamedevmind/3.研发能力/3.2.2.网游网络同步/weak_network/README.md) to inspect individual corrections.

Run the [simulation tests](code/artile-sample-code/03-rd/03-sync/test_net_sync.py) after changing how inputs are acknowledged or replayed.

```bash
python -m unittest discover -s code/artile-sample-code/03-rd/03-sync -v
```

### Should a worker grant the reward again after a crash?

The [settlement lab](code/gamedevmind/3.研发能力/3.2.1.服务端底层架构/settlement_recovery/README.md) runs PostgreSQL and Redis in an isolated Linux container. Crash the worker on either side of a database commit. The same Redis message remains pending in both runs.

| Where the worker exits | Committed points | Receipts | Safe recovery in this experiment |
| --- | ---: | ---: | --- |
| After updating the wallet, before committing | 0 | 0 | Retry with the same operation key |
| After committing, before acknowledging the message | 10 | 1 | Read the receipt and acknowledge without adding points |

The [event timeline](docs/工程专题/服务端多进程与故障恢复实测.md#事务中断) shows how a second database connection checks the committed state. The example covers one wallet and two rewards. It tests recovery behavior under controlled faults.

## Follow a problem into a Unity project

If two systems load the same asset, which one releases it? Start with the [resource ownership walkthrough](docs/工程实践/GGFramework资源管理实践.md) and trace the calls in the separate [GGFramework Demo](https://github.com/gonglei007/GGFramework-Demo#readme). The [setup guide](docs/工程实践/GGFramework.md#运行一次完整体验) pins the walkthroughs to Demo commit `e2a7586` and Unity 6000.3.13f1.

The other walkthroughs cover [core services](docs/工程实践/GGFrameworkCore基础能力实践.md), [network retries](docs/工程实践/GGFramework客户端网络实践.md), [UI lifetime](docs/工程实践/GGFrameworkUI管理实践.md), [accounts and SDKs](docs/工程实践/GGFramework用户与SDK接入实践.md) and [Lua updates](docs/工程实践/GGFrameworkLua与热更新实践.md). See the [Unity run records](docs/工程实践/GGFrameworkUnity验证记录.md) for the tested versions and [regression guide](docs/工程实践/GGFramework自动化回归与CI.md) for reproduction steps.

## Explore the knowledge map

Start with the [symptom index](docs/按遇到的问题查找.md) if you are debugging a specific problem. For a broader view, browse the [document index](INDEX.md) or one of six areas.

| Area | What you can investigate |
| --- | --- |
| [Foundations](mds/1.基础能力/1.基础能力.md) | Memory ownership, data structures and algorithms |
| [Game technology](mds/2.技术能力/2.技术能力.md) | Rendering, network protocols and databases |
| [Game systems](mds/3.研发能力/3.研发能力.md) | Client and server architecture, movement and gameplay AI |
| [Production](mds/4.生产能力/4.生产能力.md) | Asset pipelines, tooling and builds |
| [Management](mds/5.管理能力/5.管理能力.md) | Team responsibilities and project decisions |
| [Live operations](mds/6.运营能力/6.运营能力.md) | Releases, updates and production support |

For more, see the [C++, C#, Go and Python examples](code/gamedevmind/README.md), [AI-assisted development guides](docs/AI/README.md) and [separate English collection](https://github.com/gonglei007/GameDevMind-EN).

## Verify a change or contribute

The [workflow guide](.github/workflows/README.md) describes what runs in CI. Check [GitHub Actions](https://github.com/gonglei007/GameDevMind/actions) for individual runs. For example, [PR #163](https://github.com/gonglei007/GameDevMind/pull/163) checks interactive retention charts against a Python replay using the same sample accounts.

Found a counterexample? [Open an issue](https://github.com/gonglei007/GameDevMind/issues) with your environment, the smallest input that reproduces it, and the expected and actual output. A regression test that fails before the fix helps reviewers reproduce the problem.

[Contribution guide](CONTRIBUTING.md) · [Discussions](https://github.com/gonglei007/GameDevMind/discussions) · [Change history](HISTORY.md) · [Contributors](README.md#参与与联系)

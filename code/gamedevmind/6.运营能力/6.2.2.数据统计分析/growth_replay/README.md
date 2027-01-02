# 回访从四人到七人，新版能全量吗？

[在线实验](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay/cohort.html) · [两类玩家各自变差总体怎么还会变好](../../../../../mds/6.运营能力/6.2.2.数据统计分析.md#两类玩家各自变差总体怎么还会变好) · [重放两版新手引导](../../../../../docs/工程专题/游戏数据分析与用户增长.md#重放两版新手引导)

参考 Red Blob Games [Grids and Graphs](https://www.redblobgames.com/pathfinding/grids/graphs.html) 开头在网格与图之间切换的演示。这里保留同一批帐号，先数人，再画出他们在不同来源占比下的回访率。三个视图各自调参。「重置实验」恢复全部初值。

## 先跟踪一个帐号

1. [名册](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay/cohort.html#people)从全部入组者出发。点「仅有展示记录」，B7 离开分母，B 的回访由 7/10 变成 6/6。这两份结果都取第 72 小时补算数据。
2. [截点](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay/cohort.html#time)按全部入组者计算。依次点 51、52、54。第 52 小时才读到 B7 的登录，第 54 小时才读到 B1 的退款。保留第 48 小时初报，核对两次修订各改变了哪一列。
3. [来源](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay/cohort.html#mix)从第 72 小时的分层率出发。把自然来源占比设为 50%，B 比 A 低 18.75 个百分点。勾选「假设 B9 次日也回访」，再用 66% 和 67% 两个按钮找交点。这个假设只在实验里改变 B9 的回访标记，不改原始名册或其它视图。

## 在本地核对

进入本目录，使用 Python 3.11+ 标准库和 Node.js 22。最后一条命令启动本地预览，访问[本地实验](http://127.0.0.1:8000/cohort.html)。

```sh
python -B -m unittest test_growth -v
python -B growth.py --check cohort-replay.json
node check_cohort.cjs
python -m http.server 8000 --bind 127.0.0.1
```

- [Python 回放](growth.py)中 `account_rows` 从分配名册开始，按发生和入库时间检查事件，再按订单核账。`summarize` 按帐号汇总。`standardized` 使用共同权重，缺少某来源时返回空值。加 `--out growth.json` 写入新文件可查看事件 `login-B7`、`r1` 和 `late-day`，以及初报与补算的帐号明细。
- [固定读数](cohort-replay.json)的 `people` 依次记录来源、首日展示、次日回访。`visible` 是 A、B 展示子集的回访率。`timeline` 的每行依次为截点、B 组回访人数、正向收款、扣退款后金额、付费人数，金额单位为分。`mix` 依次为自然来源占比（百分数）、A 与 B 的回访率（小数）。
- [网页模型](cohort-model.js)单独计算读数，先比对整份固定结果。其余权重标为调参推演，B9 反例始终标为假设。[Python 测试](test_growth.py)另行注入一次第 26 小时的登录来核对该反例。
- [图解检查](check_cohort.cjs)覆盖两种分母、25 个截点、两种假设下各 101 个权重，并核对[绘图函数](cohort-art.js)生成的四张 SVG。调整教学输入时用 `python growth.py --save-checks candidate.json` 另存并审查差异，替换固定读数后再运行 `node check_cohort.cjs --write`。另见[浏览器回归](../../../../../tools/check/browser/README.md)。

所有帐号、事件和金额均为构造数据。回放验证统计逻辑，未接入生产系统，也没有实际随机分流、显著性或新版稳定性证据。

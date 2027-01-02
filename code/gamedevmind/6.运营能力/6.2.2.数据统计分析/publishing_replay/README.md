# 点击翻倍，预算给谁？

[交互试投](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay/bid.html) · [两条广告都认领同一次首开怎么办](../../../../../mds/6.运营能力/6.2.2.数据统计分析.md#两条广告都认领同一次首开怎么办) · [重放两条素材的试投](../../../../../docs/工程专题/游戏发行与市场推广.md#重放两条素材的试投)

借鉴 Red Blob Games [Introduction to the A* Algorithm 的 Breadth First Search 演示](https://www.redblobgames.com/pathfinding/a-star/introduction.html#breadth-first-search)中逐步揭示搜索前沿的办法。这里每步只增加一小时可见的回传，先预测哪条点击会改变归属，再核对全账有没有多出一笔钱。

## 读图与复位

四个视图独立调参。「重置实验」恢复所有初值。网页先核对整份[固定读数](bid-replay.json)。匹配当前条件才显示回放一致，其他组合仅为推演。只改首开率并不会自动推算新用户付费。

- [首胜](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay/bid.html#funnel)默认 A 首开率 10%。试 25% 和 26%，看每人首胜媒体费何时低于 B。各行刻度不同，只在行内比较。
- [归因](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay/bid.html#route)默认截点 55、归因窗 24 小时。依次选 55、56。把窗缩到 7 小时，回到 55，验证 i41 及其 98 元贡献进入未归因。图中前两格为扣投入后的余额，未归因格只有贡献。按 A、B、未归因顺序合计，始终有 91 个首开，余额合计 −300 元。
- [回收](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay/bid.html#cost)默认 B、600 元。点「算打平点」应到 660 元。换 A 后再算应到 240 元。按旧账固定贡献与制作费，仅改变假设支出。
- [增量](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay/bid.html#lift)是独立假设试验。默认 500 人保留组贡献 225 元。人均值不变时把人数翻倍，增量仍为 630 元。以每 500 人 180 元代入，增量余额为零。

## 重跑与核对

在此目录用 Python 3.11+ 标准库和 Node.js 22 执行。最后一条命令启动本地预览，访问[本地页面](http://127.0.0.1:8000/bid.html)。

```sh
python -B -m unittest test_publishing -v
python -B publishing.py --check bid-replay.json
node check_bid.cjs
python -m http.server 8000 --bind 127.0.0.1
```

[Python 脚本](publishing.py)的 `fixture` 构造教学明细。`report` 调用 `attribute` 分组并汇总完整七日账单，`economics` 和 `holdout` 分别计算试投和增量。加上 `--out publishing.json` 写入一个新文件，可查 `data.clicks` 中 `earlier` 和 `ci41`、`first` 和 `revised` 的归属与各组完整账单。[测试](test_publishing.py)另查同刻冲突、重传和不完整账单。

`checks` 只收录网页用到的读数。漏斗按展示、点击、首开、首胜、每人首胜媒体费排列。七组归因截点与窗口中，`other` 是未归因贡献。四组成本和四组保留组对照分别存放。[网页模型](bid-model.js)预先剥离 i41 再分配，依赖其他可归因点击都在首开前两小时发生。因此滑块最短为两小时。修改样例时用 `python publishing.py --save-checks candidate.json` 另存新文件，复核差异再替换固定读数。

[图解回归](check_bid.cjs)遍历各视图的可调参数，另逐项比对 Python 固定记录，检查[绘图函数](bid-art.js)与正文四张图一致。更新图解用 `node check_bid.cjs --write`。另见[浏览器检查](../../../../../tools/check/browser/README.md)。实验没有接入广告平台、购买流量或测量真实增量。

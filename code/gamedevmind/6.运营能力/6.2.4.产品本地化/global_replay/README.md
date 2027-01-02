# 东京收场，柏林还剩多久？

[在线实验](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay/relay.html#clock) · [切成日语就该显示日元吗](../../../../../mds/6.运营能力/6.2.4.产品本地化.md#切成日语就该显示日元吗) · [重放德国和日本的活动日](../../../../../docs/工程专题/游戏出海与全球化运营.md#重放德国和日本的活动日)

借鉴 Red Blob Games 的 [Introduction to the A* Algorithm 中的 Breadth First Search 演示](https://www.redblobgames.com/pathfinding/a-star/introduction.html#breadth-first-search)。原文逐步显示搜索前沿。本例把步进的对象换成两地共用的 UTC 时刻和订单事件，停在规则给出不同答案的地方。

## 只改一个条件

- [报价](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay/relay.html#shop)从日语、德国商店、欧洲区 r1 开始。选择「日本商店」，文案不变，价格从 EUR 4.99 变成 JPY 800。再换到「r2 日本」，活动日才改变。角色选择仅用于比较两份日历。
- [活动日](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay/relay.html#clock)从 10 月 25 日 15:00 UTC 开始。选择「22:30」，看绿条是否还在竖线右侧。保持观察时刻，选「春季 3 月 29 日」，橙线和绿条谁先结束？用方向键移动半小时，或点「00:30」「01:30」比较当地钟面。
- [停售](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay/relay.html#sale)从等待查单开始。连续点四次「下一步」，核对停售、确认、重投、交易冲突。只有确认时增加一次发货。「上一步」重看早先快照，不会撤销任何实际交易。

各页独立调参。「重置实验」恢复全部初值。回放无法读取或有一项不符时，页面只显示推演提示。

## 在本地对照

在本目录使用 Python 3.11+、IANA 时区库和 Node.js 22。没有系统时区库时在当前 Python 环境安装 `tzdata`。最后一条启动预览，访问[本地页面](http://127.0.0.1:8000/relay.html)。

```sh
python -B -m unittest test_regions -v
python -B -X utf8 regions.py --check relay-replay.json
node check_relay.cjs
python -m http.server 8000 --bind 127.0.0.1
```

1. [Python 回放](regions.py)用 `zoneinfo` 换算日历，SQLite 临时库执行订单和领奖事务，中途关闭连接再打开。[固定记录](relay-replay.json)中 `quotes` 覆盖两个商店的三种译文，`steps` 每行依次为处理结果、订单数、发货行数、金币合计。
2. `samples` 按日期和归属区存储，从前日 14:00 UTC 到次日 00:00 UTC，每半小时一格，共 69 格。每条为带偏移的当地时刻和窗口标记，1 表示在本期内。数组下标 65 对应当日 22:30 UTC。春秋样例在柏林分别为 0 和 1。[Python 测试](test_regions.py)另以不同角色逐格试领秋季样本。春季仅核对日历。
3. [网页模型](relay-model.js)独立计算样本日的偏移、窗口、报价和订单结果，逐项核对整份记录。固定加 24 小时是对照方案。浏览器没有执行 SQLite，样例偏移规则不能外推到其他日期或时区。
4. [图解检查](check_relay.cjs)核对 276 个各地时刻、12 种界面组合、五步交易和[绘图函数](relay-art.js)生成的四张 SVG。修改样例时先用 `python -X utf8 regions.py --out candidate.json` 写入新文件，复核差异后更新固定记录，再执行 `node check_relay.cjs --write` 重绘。[浏览器回归](../../../../../tools/check/browser/README.md)覆盖触控、键盘、复位和证据失配。

商店、价格、查单、审批和角色都是教学输入。未接入真实支付渠道，也未验证跨服并发、真实设备排版、退款和地区合规。

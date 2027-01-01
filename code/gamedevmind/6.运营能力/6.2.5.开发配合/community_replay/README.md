# 八条帖子，该给谁补徽章？

[打开交互实验](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay/badge.html) · [只查工单会漏掉谁](../../../../../mds/6.运营能力/6.2.5.开发配合.md#只查工单会漏掉谁) · [重放公会远征争议](../../../../../docs/工程专题/游戏社区运营与玩家服务.md#重放公会远征争议)

参考 Red Blob Games 的 [Grids and Graphs](https://www.redblobgames.com/pathfinding/grids/graphs.html) 中切换同一组对象的观察方式。这里固定一次虚构的远征争议，分别改变归单规则、观察时刻和核账范围。三幅图独立调参，改错归单规则不会污染后两幅图。

## 三个可以推翻的猜想

1. [帖子翻倍，工单也翻倍？](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay/badge.html#route) 把转发数从 1 调到 5，帖子从 4 条变成 8 条。五次私下联系没变。再换归单规则，观察 c3 和 c5 的终点。
2. [等首答归零就能下班？](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay/badge.html#clock) 在第 15 分钟看单 3，按方向键前后移动一分钟。第 25 分钟剩一张支付单，第 30 分钟又多一张重开的远征单。首次答复的历史仍保留，重开后要有新的人工答复才能再结案。
3. [总数正确就能宣布恢复？](https://gonglei007.github.io/GameDevMind/code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay/badge.html#audit) 展开全部应得，依次核对缺记录、记录补齐、显示确认。再单独选择「总数相等」，找出互相抵消的两行。勾选快照不完整，观察公开摘要能说到哪一步。

## 怎样复现

进入本目录。Python 3.11+ 使用标准库，Node.js 22 可直接运行图解检查。最后一条命令启动本地预览，在浏览器打开 [本地实验](http://127.0.0.1:8000/badge.html)。

```sh
python -B -m unittest test_service -v
python -B -X utf8 service.py --check badge-replay.json
node check_badge.cjs
python -m http.server 8000 --bind 127.0.0.1
```

- [Python 回放](service.py)实际创建 SQLite 临时库、写入联系、分派与答复、断开后重连、结案再重开。[测试](test_service.py)另查同号异值和非法状态转换。[固定结果](badge-replay.json)保留前五次联系的归属、十分钟时限下第 14、15、16、25、30 分钟的队列、三次核账及公开摘要。错额和快照不全是两次独立输入。
- [浏览器模型](badge-model.js)独立计算。页面先比对整份固定结果，仅对参数相符的视图标记一致。报单子集、改动时限等只有推演。快照不全的固定输入取自第三次核对。页面不在浏览器执行 SQL。
- [图解检查](check_badge.cjs)遍历 286 种时刻与时限组合、1,024 种逐人状态组合，对照[绘图函数](badge-art.js)和正文四张 SVG。变更样例时先运行 `python -X utf8 service.py --out candidate.json` 写入未占用的文件，复核差异后更新固定结果，再用 `node check_badge.cjs --write` 重绘。浏览器检查见[运行说明](../../../../../tools/check/browser/README.md)。

原帖关联、已核实的角色、人工首答和外部发放快照由样例提供。核账按同一截止点的一种奖励，每人一行。并发处理、多奖励、跨区时差和真实玩家感受未验证。演练不会发放奖励或发布公告。

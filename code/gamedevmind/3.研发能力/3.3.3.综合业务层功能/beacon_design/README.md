# 雾港点灯 · 一格油能改变几条路线

[在线实验](https://gonglei007.github.io/GameDevMind/code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/beacon_design/budget.html) · [从航线推导](../../../../../mds/3.研发能力/3.3.3.综合业务层功能.md#五格油能拿几格绕路) · [玩法改稿](../../../../../docs/工程专题/游戏策划与核心玩法设计.md#同一条规则怎样做出三关) · [实测对照](../../../../../docs/工程专题/游戏策划与核心玩法设计.md#返港和搁浅怎样核对)

## 两张图看同一局

参考 Red Blob Games 的 [Introduction to the A* Algorithm](https://www.redblobgames.com/pathfinding/a-star/introduction.html) 里边调地图边观察路径的方法。这里把一份计划画成航线和按油耗排列的路线图。小关卡直接枚举，未用 A*。

- **先选后算。** D 直航，L 点灯。点灯总价包含一格航行费用。海湾连续点两盏再退一步。试着把第二次改成直航，看看零油发生在哪一步。
- **改表时保留走法。** 调出发油量、暗礁灯分、过关线，或在海湾和岬角间换序。只有出发油量会移动油量线。切进或离开两段的码头会重置。退一步只回到上次尝试前，不改参数。
- **把解法摊开。** 展开路线图，试走线下的计划。重放在第一次搁浅或拒绝时停住。再加油可重放整份计划，手动改走则从已走完的航段接续。格内计划灯分包含想点的全部灯，结算只认实际抵港。
- **限制。** 直航始终可选、费用固定、余油无奖励、没有补给。这时全程绕路的额外油耗之和不超过“出发油量减去航段数”，就是能够抵港的充要条件。若中途补给，哪怕总账够用也要逐段检查。

## 对照记录

2027 年 1 月 1 日在 Windows、Unity 2022.3.62f3 Editor 的两个新工程中，分别运行[播放模式探针](BeaconProbe.cs)。两份原始 CSV 的 SHA-256 相同，均为 `ced32314e58f9614755959f01be0a938e1b19392f884b05a4d6e276679ad06f8`。[归档](beacon.csv)转为 UTF-8 无 BOM、LF 换行，[清单](beacon-capture.json)记录归档和采集源文件的摘要、两次匹配结果与日志标记。

每行按关卡、出发油量、暗礁分值、过关线、尝试序列定位。码头没有暗礁，分值栏用 0。其余列依次为状态、完成段数、剩余油量、暂存分、结算分、是否达标。拒绝时最后一个字母只代表一次尝试。两次运行各 54 行，同一组记录只计一次。

- [Python 核对](test_capture.py)沿[原型](beacon.py)逐步重放并复核摘要。[网页模型](budget-model.js)逐行核对同一份归档。档案缺失或数据错配时，[页面](budget.html)保留推演，撤回实测标记。
- [组合测试](check_budget.cjs)检查码头 6 档油量、另两图各 5 档油量与 6 档暗礁分值，分别乘 9 档目标，共 594 组设置。每组比较整条计划的费用与逐步扣费结果。只有其中 5 组设置在 Unity 运行过。
- 这些记录验证规则结果，不覆盖场景操作、图形、真机和玩家学习。网页的退一步属于设计工具，Unity 探针按前缀复制状态，未实现存档撤销。

## 本地复测

在此目录用 Python 3.11 或更高版本和 Node.js 22 运行。启动本地服务后打开 `http://127.0.0.1:8080/budget.html`。

```sh
python -m unittest test_beacon test_capture -v
node check_budget.cjs
python -m http.server 8080 --bind 127.0.0.1
```

[采集脚本](capture_beacon.py)默认新建两个临时工程，打印各自日志路径并保留原文件。下列命令比对归档。确认规则改动后才加 `--write` 更新档案，并核对上面的原始摘要。

```powershell
python capture_beacon.py "C:/Program Files/Unity 2022.3.62f3/Editor/Unity.exe"
```

修改[绘图代码](budget-art.js)后执行 `node check_budget.cjs --write` 生成四张图。在[浏览器回归目录](../../../../../tools/check/browser/README.md)执行 `npm run test:local -- budget`。CI 检查已提交的留档、原型、交互和图解，重采需要本机 Unity 授权。

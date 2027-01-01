# 雾港守卫的寻路实验

[在线实验](https://gonglei007.github.io/GameDevMind/code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/path.html) · [游戏 AI 系统](../../../../../mds/3.研发能力/3.3.4.游戏AI系统.md#导航与寻路) · [复测雾港守卫](../../../../../docs/工程专题/游戏AI设计与行为实现.md#复测雾港守卫)

## 先看哪条路值得走

在本目录用 Python 3 运行 `python -m http.server 8000 --bind 127.0.0.1`，访问 `http://127.0.0.1:8000/path.html`。点击算法行，或在手机地图上方切换算法。滑块支持方向键，格子可用 Tab 定位、空格或回车编辑。

1. 选「泥地」。依次看 BFS、Dijkstra 和 A*。两步直走要付 6，四步绕行只付 4。把代价降到 3，此时两条路线同价，样例保留先发现的直路。
2. 点「复位」，将取出次序调到 1。三角标记指向 (3,1)。退回 0，队列中应只有起点。中间进度下绿线只回溯到当前格，比较栏始终显示跑到底的结果。
3. 点「断路」，队列耗尽且没有路线。点击 (4,2) 移箱，应能两步抵达。切换到「移动起点」或「移动终点」重新出题。端点不能重合或压在箱子上，每次改图都从头求解。

[搜索实现](search.js)在 5 × 3 的四邻接网格上按右、上、下、左的顺序检查邻居。BFS 按层取格，Dijkstra 按已付代价，A* 加上曼哈顿距离。平局按首次加入候选的次序取出。为逐步显示，[实验页](path.html)用线性扫描选最小值并保留各步快照。大图需要另测队列和存储开销。交互设计参考 Red Blob Games 的 [Introduction to the A* Algorithm](https://www.redblobgames.com/pathfinding/a-star/introduction.html)。

## 哪一步有 Unity 记录

[Unity 2022.3.62f3 留档](capture.json)记录了 9 组共 71 步。[原始 CSV](results.csv)有 33 次移动。复核时从上一步的位置、当步的箱子和记忆行 `known` 计算下一格，逐条比较，没有把玩家隐藏位置当作输入。点击网页的「平地 → (4,2)」和「放箱 ↑ (3,1)」会在[守卫回放](index.html)重放 normal 和 detour 的前两步，可继续推进。

泥地、自由编辑、取出次数和两种带权搜索均为教学实验。三维导航另见 [Unity Player 绕障实测](../../../../../docs/工程专题/Unity游戏AI寻路与目标恢复实测.md)，网格费用和三维路径长度不能直接换算。

## 怎样复核

使用 Node.js 22 和 Python 3.11 或更高版本，在本目录运行以下命令。

```sh
node check_path.cjs
python -m unittest test_guard -v
python check_guard.py
```

[检查脚本](check_path.cjs)用独立的 Floyd–Warshall 全点对结果核对 5 种封路布局、9 档费用与全部可站立起终点的 7,263 种组合，包括同格返回零。BFS 对比步数，另两种算法对比费用，逐边检查连通和计费。脚本同时核对 33 次移动及三张正文图。修改[绘图代码](map.js)后用 `node check_path.cjs --write` 生成图，人工核对差异后再提交。桌面和手机交互见[浏览器回归](../../../../../tools/check/browser/README.md)。

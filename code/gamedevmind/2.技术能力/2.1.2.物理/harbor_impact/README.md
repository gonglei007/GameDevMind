# 防波堤碰撞实验

[可调实验](https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.2.物理/harbor_impact/sweep.html) · [物理正文](../../../../../mds/2.技术能力/2.1.2.物理.md#为什么多采一次反而漏掉了墙) · [Unity 复测步骤](../../../../../docs/工程专题/游戏物理与碰撞系统.md#复测防波堤碰撞)

在本目录用 Python 3 运行 `python -m http.server 8000 --bind 127.0.0.1`，打开 `http://127.0.0.1:8000/sweep.html`。可在俯视图上横拖棕墙，也可用方向键微调滑块。交互设计参考 Red Blob Games 的 [2D Visibility](https://www.redblobgames.com/articles/visibility/)。

## 三个可复查的预测

1. 复位，点「两段」。第 10 ms 采到接触。点「三段」，各采样点都在 8 至 13 ms 之外。把墙左面调到 1.05 m，约 13.333 ms 的采样点重新落入接触区。点「到首次接触」，此时应显示 8.5 ms。
2. 复位，球速调到 0。球心留在原点，首次接触按钮不可用。恢复 100 m/s，把本步时长调到 8 ms，球面恰好碰墙，闭区间包含末端。
3. 复位，调第二组恢复系数。沿墙速度保持 3 m/s，e 从 0 到 0.5，碰后 20 ms 的 x 从 0.8 变为 0.76 m，z 仍为 0.06 m。用页面链接打开对应的两条 Unity 原记录。

## 哪些数能和 Unity 比

[解析模型](model.js)的第一组只算自由轨迹。内部用毫米和毫秒，1 m/s 等于 1 mm/ms。整数区间两侧同乘等分段数后比较，避免按显示的小数判断是否相切。墙面足够大，球从墙外沿法线匀速靠近，接触不会改变这条预测轨迹。第二组从接触点重新开始，固定无摩擦静止墙和 2 kg 球，只处理一次法向冲量，不继承第一组的改动。

[原实验](HarborImpact.cs)在 Unity 2022.3.62f3 运行。[归档摘要](capture.json)对应 [10 组输入](trials.json)和 [47 行结果](results.csv)。仅将三组高速试验的独立扫掠距离、各步位置与速度，以及两组斜撞的输出和相应基准对照。第 4 步接触、第 5 步停住是该次留档的观察结果。改变参数后的图不预测引擎回调、接触容差、有限墙角或多刚体求解。原始数据缺失时[回放页](index.html)会报错。

## 自动复核

在本目录使用 Node.js 22 和 Python 3.11 或更高版本。

```sh
node check_sweep.cjs
python -m unittest test_impact -v
python check_impact.py
```

[检查脚本](check_sweep.cjs)用球前后缘和原始墙面直接比对 10,800 组采样，另测 147 组速度响应，核对上述五组留档和正文图。Python 检查覆盖十组原始试验。[绘图函数](draw.js)由网页与正文共用。修改后用 `node check_sweep.cjs --write` 再生成图片并复核。浏览器测试见[操作说明](../../../../../tools/check/browser/README.md)。

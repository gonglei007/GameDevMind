# 雾港的灯室还能露出多少

[动手换屋檐](https://gonglei007.github.io/GameDevMind/code/gamedevmind/4.生产能力/4.1.1.数字内容生产/harbor_art/focus.html) · [侧剖面推导](../../../../../mds/4.生产能力/4.1.1.数字内容生产.md#屋檐吃掉了多少光) · [美术改稿](../../../../../docs/工程专题/游戏美术设计与资源制作.md#保留高俯角还是保留宽檐) · [Unity 复测](../../../../../docs/工程专题/游戏美术设计与资源制作.md#复现雾港画面)

## 先猜一稿，再动一项

参考 Red Blob Games 的 [Axes and Angles](https://www.redblobgames.com/coordinates/axes-and-angles/)，把同一个角度放到两张图里看。侧剖面沿视线找被挡的段，塔身图沿画面竖轴量剩下的段。两图均由[绘图代码](focus-art.js)生成，放大展示局部，省去栏杆，示意屋顶下缘与檐口齐宽。

1. 原稿只把输出高度减半，预测从 33.3 变为约 16.7 像素。再改为六边，预测约 16.8。切换留档时参数保持不变，可以先猜再点对齐。
2. 高俯角宽檐下，把灯室高度拉到最大。中心为什么还看不见？恢复宽檐预设，用方向键逐度降到 50°，再比较短檐。
3. 暖窗和冷窗用同一盏灯。关掉取样框盲看，再打开看计数。换到熄灯，几何高度不变，颜色命中归零。

## 两条量法

[几何模型](focus-model.js)按 [HarborCapture.cs](HarborCapture.cs) 的正交机位取塔轴截面。正 n 边形的第一圈顶点偏半个扇区，前边中点的距离为半径乘 cos(π/n)。灯面和檐口同轴同向，Y 向上，镜头从负 Z 侧向下看。设半径差为 Δr，灯面高 h，俯角 θ，图高 H。

```text
d = Δr × cos(π/n)
露出的竖直长度 = max(0, h − d × tan θ)
中心投影像素 = max(0, h × cos θ − d × sin θ) × H/9
```

假设灯面向前、檐底齐灯顶、没有别的遮挡。极限俯角由 atan2(h, d) 给出。实验只调到 60°。中心刚露出也可能采不到一个像素，不用这个角度判定可读性。

[网页](focus.html)通过[交互脚本](focus.js)读四张静帧，先对照[清单](capture.json)里的 SHA-256，再从同一份 PNG 解码计数。暖黄门限和取样框沿用 [verify.py](verify.py)，低档区域端点均向下取整。中心列是本轮对原图增加的统计，取灯室框内符合门限的像素数。只对齐灯室相关几何，窗光、熄灯、栏杆、倒影和材质不由滑块渲染。没有新 Unity 采集，也没有用像素数推算玩家识别率。

## 复测

在本目录运行以下命令。Python 依赖和独立重渲染步骤见[复现雾港画面](../../../../../docs/工程专题/游戏美术设计与资源制作.md#复现雾港画面)。

```sh
python verify.py
python -m unittest test_harbor
node check_focus.cjs
python -m http.server 8080 --bind 127.0.0.1
```

打开 `http://127.0.0.1:8080/focus.html`。校验摘要需要本机服务或 HTTPS。[投影回归](check_focus.cjs)用檐口与灯面底端的投影坐标差交叉检查 2,196 组参数和四张插图。改图后用 `node check_focus.cjs --write` 更新。在[浏览器回归目录](../../../../../tools/check/browser/README.md)运行 `npm run test:local -- focus`，检查原图、计数失配、键盘和窄屏触控。

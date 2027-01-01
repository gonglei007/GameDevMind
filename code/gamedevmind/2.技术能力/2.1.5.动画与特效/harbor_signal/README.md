# 雾港水花 · 哪一段预警被遮住了

[拖动黄点做实验](https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_signal/spray.html) · [动画与特效](../../../../../mds/2.技术能力/2.1.5.动画与特效.md#九十六朵水花落在哪里) · [复测雾港预警](../../../../../docs/工程专题/游戏特效与视觉表现.md#复测雾港预警)

Red Blob Games 的[二维可见性首图](https://www.redblobgames.com/articles/visibility/)让读者拖动观察点，看障碍改变了哪些可见区域。这里把观察点限制在技能边界，移动它可以逐张检查半透明水花。方片、角度与原图来自本仓库的雾港场景。

## 找到结论反转的方向

1. 在[实验页](spray.html)按「恢复初始值」，固定 330.5°，从「边长减半」切到「数量减至 24」。两种方案总面积都是 61.44 平方米，黄点都落在三张方片内。对照逐层读数和右上方的原图取样，差值 D 从 0 升到 180。
2. 点「67.5°」再切换。同一顺序下 D 从 238 降到 7。拖黄点或用方向滑块逐度寻找其他断口。通过「观察台」进入[原图页](index.html)可调达线标准，返回时保留所选组和方向。
3. 改飞行时间、数量、边长或不透明度倍率。参数不对应留档时，实验只显示推算。预设恢复整组条件，独立开关可单改预警顺序、雾幕或镜头。选择「镜头推近」并拖到正上方，画外点不计作 D = 0。

## 两套读数各自说明什么

[模型](spray-model.js)的 emit 对应 [Signal.cs](Signal.cs) 的 Cast，alpha 对应 [Signal.shader](Signal.shader) 的水花片元分支。每个方向用半度偏移，在 960 × 540 图上向下取整，再按像素中心反算世界坐标。方片中心沿径向运动，相机正交。模型按粒子编号累乘透明部分，未模拟完整渲染。内圈橙色的 25% 只是示意线。

[交互页](spray.js)和[观察台](signal.js)都从七对 PNG 计算开启与关闭预警的最大 RGB 通道差 D。[原始采集](capture.json)为 2027-01-01 两次独立 Unity 2022.3.62f3 Editor 运行，Windows 11 x64，Built-in、Gamma、RTX 4060 Ti、Direct3D 11。每组只采半秒这一帧。D ≥ 64 是排查参考线。

[浏览器测试](../../../../../tools/check/browser/tests/signal.spec.cjs)使用无水花原图的同方向差值作为输入，乘以模型透过率，再比较密集、边长减半、数量减至 24 三组的实测 D。每组 360 点，最大绝对误差依次约 1.34、1.58、1.47 个码值。本组回归要求各点误差小于 2。这个误差包含数值精度与量化等影响，不能分解各项贡献。

晚画预警会遇到不同底色和加法饱和，不能继续套用无水花的初始差值。雾幕在合成末尾再衰减，推近后需单列裁切。七组原图都独立复核 64 和 96 两条参考线。未验证真实玩家反应、完整战斗时序或设备开销。

## 本地复查

在本目录运行 `python -m http.server 8000 --bind 127.0.0.1`，打开 `http://127.0.0.1:8000/spray.html`。另开终端在同一目录执行以下命令，Python 检查依赖 Pillow。

```sh
node check_spray.cjs
python check_signal.py
python -m unittest test_signal
```

[插图检查](check_spray.cjs)核对参数、覆盖编号、透过率与三张静态图。调整[绘图函数](spray-art.js)后用 `node check_spray.cjs --write` 重新生成 SVG。再按[浏览器回归说明](../../../../../tools/check/browser/README.md)运行 `npm run test:local -- signal`。重新采集引擎原图另见上方工程专题。

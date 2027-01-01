# 雾港界面 · 从选路到取消

[拖动边框做实验](https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.3.UI/harbor_ui/targets.html) · [UI 正文](../../../../../mds/2.技术能力/2.1.3.UI.md#两枚按钮什么时候改成上下排) · [复测雾港界面](../../../../../docs/工程专题/游戏UI设计与用户体验.md#复测雾港界面)

Red Blob Games 在[二维可见性首图](https://www.redblobgames.com/articles/visibility/)里让读者拖动观察点，看哪些区域随之改变。这里把可拖动的对象换成选路页的右边界。把手向左挪一像素，看第二枚按钮是否还能留在第一行。第二个实验把点击位置固定，一次改变一个弹窗条件。

## 先复算，再打开真实页面

1. 在[布局页](targets.html)使用默认字号 16 px。选 366 px 并把宽度滑块往左拨一次。内宽从 300 变为 299，第二枚按钮换行。选 320 px，再试「强制并排」，每枚 121 px，比样例预留少 23 px。
2. 按「恢复初始值」，把根字号调到 24 px。每枚预留 216 px，间距 18 px，左右留白、边框和内边距共 98 px，最小并排宽度为 548 px。实验滑块只覆盖 300 至 460 px，另用浏览器测 547 和 548。
3. 选择余三格油进入[真实选路页](index.html)，用键盘或触屏点灯、取消，核对焦点和提交数。返回实验时保留选择的起始油量。传递的是本地演练参数，不会发出交易或保存进度。
4. 在[弹窗命中实验](targets.html#layers)选「透明」。保持上层拦截，调不透明度，首个命中应一直是取消。再关闭拦截、允许出发，比较命中、焦点和这一次执行的动作。重新选择阶段即可恢复该阶段参数。

## 三种证据能说明什么

**浏览器布局。** [布局模型](targets-model.js)按[选路页样式](harbor.css)的小屏单列面板计算横向位置。使用「自动换行」和默认安全边距，Playwright 在根字号 16 px 时测视口宽 320、365、366、390，在 24 px 时测 390、547、548。逐一比较两枚按钮的横坐标、宽度与是否同排。图上的简写和高度只为说明布局。安全边距滑块、强制并排、任意字号属于推算，未测实体手机的安全区。

**Unity 中心点击。** Windows 11 x64，Unity 2022.3.62f3 Editor，UGUI 1.0.0。原来两次独立工程的[四行结果](hits.csv)一致。[HarborUI.cs](HarborUI.cs) 的 Show 设置活动状态、底层按钮与焦点，Tick 在不同阶段调用 Probe。每次只向屏幕中心射线选中的首个对象分发一次点击，记录首个命中、当前选择以及出发和取消的累计次数。对照 [Unity 2022.3 Canvas Group 手册](https://docs.unity3d.com/2022.3/Documentation/Manual/class-CanvasGroup.html)中的 Alpha、Interactable 和 Block Raycasts。脚本没有模拟完整触控手势。

**更改条件。** [交互页](targets.js)读入原始 CSV，逐行对照模型，缺失或不一致就取消留档标注。自行改变开关时仅推演下一次点击，焦点保持该阶段的脚本设置，不修改表格。两层全屏按钮与网页的两个选路按钮是不同的试验。跨弹窗的手势取消另见[关闭弹窗时触发地图移动](../../../../../cases/modal-tap.md)。

## 本地复查

在本目录运行 `python -m http.server 8000 --bind 127.0.0.1`，打开 `http://127.0.0.1:8000/targets.html`。另开终端执行 `node check_targets.cjs`。

[数值检查](check_targets.cjs)覆盖 161 种宽度、11 种字号和 5 组安全边距的组合，另查 24 组透明阶段参数、4 行 Unity 记录及 3 张插图。只在更改[绘图函数](targets-art.js)后用 `node check_targets.cjs --write` 更新正文 SVG。按[回归说明](../../../../../tools/check/browser/README.md)运行 `npm run test:local -- harbor`。重新采集 Unity 时，另按工程专题运行 [capture.py](capture.py)。

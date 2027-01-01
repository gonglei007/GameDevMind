# 雾港声音 · 把钟声移远一步

[拖动声源与试听](https://gonglei007.github.io/GameDevMind/code/gamedevmind/2.技术能力/2.1.4.声音/harbor_audio/index.html) · [声音正文](../../../../../mds/2.技术能力/2.1.4.声音.md#右声道减半就能断定船走远了吗) · [复测雾港声音](../../../../../docs/工程专题/游戏音频设计与声音系统.md#复测雾港声音)

Red Blob Games 的[二维可见性首图](https://www.redblobgames.com/articles/visibility/)让读者拖动观察点，看地图上哪些位置随之可见。这里把视线换成听者的右向量。移动金点或转动船头，比较哪个因素会交换左右声道，哪个因素会让两边一起变轻。

## 用同一个读数排查两种原因

1. 默认「右 6」的右 RMS 约 0.044194。选「右 1」，右侧约 0.088388。将「声源增益」调到 50%，右侧又回到 0.044194。这次只改增益。
2. 到「读数相同，再走一步呢」，把「再移远」从 0 拨到 1。甲从距离 6 到 7，右 RMS 约 0.035355。乙从 1 到 2，右 RMS 约 0.039775。点「带乙回海图」，核对 X 为 2、增益为 50%。
3. 「恢复初始值」同时复位两区。让「听者顺时针转角」依次取 90°、180°、270°。正前和正后在这个模型里相同，半圈时左右互换。关闭「空间声源」，固定增益移动金点，两边都不变。
4. 先调低播放设备的音量，再点「试听一次」。[试听函数](audio.js)把同一条 375 Hz 正弦信号分别乘左右增益，通过 [ChannelMerger](https://developer.mozilla.org/en-US/docs/Web/API/BaseAudioContext/createChannelMerger) 输出两路。每次播放 0.6 秒，两端各有 30 ms 淡入或淡出。总增益为零时禁用试听。关掉声音也能读图和表。

## 哪些点可以查原始记录

[HarborAudio.cs](HarborAudio.cs) 的 Configure 切换七组条件，Sample 只累计每组后 20 次渲染。对照 [levels.csv](levels.csv) 的帧数、左右 RMS 与峰值，采集环境和文件摘要见 [capture.json](capture.json)。在 Windows 11 x64、Unity 2022.3.62f3 Editor 的两次离线采集中，读数一致。

网页只给完整预设标出相应记录。改动海图参数就取消标注。重新点预设可以还原。若 CSV 缺行、乱序、帧数无效，或振幅与本次留档精度下的模型结果不符，整表停止对照。CI 另用 Python 核对原件摘要。更换采集环境后，先复查[采集和容差](../../../../../docs/工程专题/游戏音频设计与声音系统.md#在本机核对数据)，再决定是否更新网页对照。

[measure](probe.js) 只在水平面上计算，听者面向 +Z，顺时针旋转 θ 后右向量为 `(cos θ, −sin θ)`。线性距离系数和声道分配用于教学。模型不含房间、头部遮挡、多普勒或设备处理。浏览器离线验证取稳定段，不能说明实际听感、声压、前后定位或耳机延迟。

## 本地复现

在本目录执行，使用 Python 3.11 以上和 Node.js 22 以上。打开 [本机实验页](http://127.0.0.1:8000/index.html)，直接打开文件可能无法读取 CSV。

```powershell
python -m unittest test_audio
python check_audio.py
node check_charts.cjs
python -m http.server 8000 --bind 127.0.0.1
```

[图解检查](check_charts.cjs)枚举 25 × 25 个格点和 24 种朝向，检查转身对称、距离边界、两路平方和、坐标回读与六组配对距离。图来自同一份[绘图代码](charts.js)。改图后执行 `node check_charts.cjs --write`，再核对正文。

从仓库的 [tools/check/browser](../../../../../tools/check/browser/README.md) 目录运行 `npm run test:local -- bell`。浏览器在 48 kHz 下取第 4,800 至 14,399 帧，共 75 个周期，复算七组输出的左右 RMS，并检查结束后的静音。手机测试使用触控模拟。

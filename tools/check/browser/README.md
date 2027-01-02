# 浏览器回归

把 README 与导航的实际浏览器检查固定为 CI 门禁。依赖单独维护在本目录，锁定 Playwright Test 与对应 Chromium，不影响其他工具的依赖。

## 交互实验室

[实验目录](../../../nav/labs.html)用静态卡片维护入口。新实验要链接可操作的主页面和包含该地址的工程专题，实验页用 `labs.html#卡片编号` 返回。同步更新中英文首页数量、[目录回归](tests/labs.spec.cjs)中的总数和分类数，并为新实验单独验证参数变化与复位。

在本目录运行 `npm run test:local -- labs.spec.cjs` 可检查各入口、逐项打开和复位、返回定位、组合搜索、键盘及 390 / 320 像素触屏操作。GitHub README 作业另查渲染后的线上链接，PR 阶段不依赖尚未部署的 Pages 页面。

## 本地运行

需要 Node.js 22+。从仓库根目录执行：

```bash
cd tools/check/browser
npm ci
npx playwright install chromium
npm run test:local
npm run test:readme
```

`npm test` 一次执行全部项目；`npm run report` 打开上一次 HTML 报告。Linux 首次安装可以使用 `npx playwright install --with-deps chromium`。临时服务器只监听 `127.0.0.1:4173`，由测试启动和关闭；已有服务占用端口时直接报错，不复用可能过期的页面。可通过 `BROWSER_TEST_PORT` 更换端口。

## 覆盖范围

[雾港空间实验](../../../code/gamedevmind/3.研发能力/3.3.1.摄像机控制/harbor_lens/README.md)随 `npm run test:local -- lens` 运行。重算三组 147 个机位，核对三张正文图，并在桌面与触屏检查挡板拖动、调整参数、回看同一帧与复位。

[可调输入实验](../../../code/gamedevmind/3.研发能力/3.1.1.客户端底层通用系统/harbor_input/README.md)与下方回放共用 pilot 用例。回归逐字段比较 210 次更新和五组移动样本，另查时间边界、等数错步、摇杆死区、三张插图、原始记录往返和两档触摸拖动。

[复测雾港输入](../../../docs/工程专题/游戏输入与操作控制.md#复测雾港输入)随导航检查运行。用 `npm run test:local -- pilot` 检查 210 次更新、同一步双击、轨迹缺失与乱序、键盘和手机触控。

[复测雾港镜头](../../../docs/工程专题/游戏摄像机与镜头表现.md#复测雾港镜头)随导航检查运行。用 `npm run test:local -- lens` 检查 196 个机位的同帧对照、图集缺失、轨迹不全、键盘、慢放和手机触控。

[可调水花实验](../../../code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_signal/README.md)共用 signal 回归。用三组共 1,080 个方向比较理论衰减与实测差值，另查两条退路、三张图、缺图、自调参数、雾幕、画外取样、键盘、触屏和观察台往返。

[复测雾港预警](../../../docs/工程专题/游戏特效与视觉表现.md#复测雾港预警)随导航检查运行。用 `npm run test:local -- signal` 比较七组实测帧在两条差值参考线下的圆周统计，核对缺图、键盘和触控。

[可调握点实验](../../../code/gamedevmind/2.技术能力/2.1.5.动画与特效/harbor_pose/README.md)与下方回放共用 pose 用例，覆盖四组转动的逐帧坐标、三张正文图、补中帧反例、改站位、间隔求解、同帧往返、键盘与 320 / 390 像素触摸拖动。

[复测雾港动作](../../../docs/工程专题/游戏动画与角色表现.md#复测雾港动作)随导航检查运行。用 `npm run test:local -- pose` 核对 305 条 Unity 记录的关节、目标和距离，并复查缺帧保护、打断、键盘与触控。

[可调光照实验](../../../code/gamedevmind/2.技术能力/2.1.1.图形与渲染/harbor_light/README.md)随 `npm run test:local -- light` 比对地砖像素、阴影阈值、三张正文图和六处原图跳转，检查键盘、触摸拖动与复位。

[复测雾港渲染](../../../docs/工程专题/游戏图形与渲染系统.md#复测雾港渲染)随导航检查运行。用 `npm run test:local -- light` 核对七张 Unity 原图、五种对照、取色、缺图提示、键盘与触控。

[可调的防波堤实验](../../../code/gamedevmind/2.技术能力/2.1.2.物理/harbor_impact/README.md)随 `npm run test:local -- impact` 复核几何区间、斜撞响应、正文三幅图、触摸拖墙与实测步跳转。

[复测防波堤碰撞](../../../docs/工程专题/游戏物理与碰撞系统.md#复测防波堤碰撞)随导航检查运行。用 `npm run test:local -- impact` 比较 47 条 Unity 采样与网页读数、球心坐标，复查参数隔离、记录缺失、键盘与触控。

[寻路图解与复现](../../../code/gamedevmind/3.研发能力/3.3.4.游戏AI系统/harbor_guard/README.md)也随 `npm run test:local -- guard` 运行。核对三幅图、最短步数与最低费用、原始移动记录、进度回看、手机改图和断路恢复。

[复测雾港守卫](../../../docs/工程专题/游戏AI设计与行为实现.md#复测雾港守卫)随导航检查运行。用 `npm run test:local -- guard` 逐步比较 9 组 Unity 记录和网页动作，检查遮挡、换行、前摇与手机触控。

[航迹实验](../../../code/gamedevmind/4.生产能力/4.2.1.编辑器开发/harbor_level/README.md)也随 tide 用例检查。比较 968 组状态、四行 Unity 记录与五张图解，核对复位、异常数据和从同一格接续试玩的结果。

[双人修桥实验](../../../code/gamedevmind/5.管理能力/5.3.6.项目管理综合/lifecycle_replay/README.md)随导航检查运行。用 `npm run test:local -- bridge` 核对七次评审、库存缺口、回放失配、键盘与窄屏触控。

[公会远征实验](../../../code/gamedevmind/6.运营能力/6.2.5.开发配合/community_replay/README.md)随导航检查运行。用 `npm run test:local -- badge` 核对归单、首答时钟、权益差集、SQLite 对照失配、键盘与窄屏触控。

[两地交班实验](../../../code/gamedevmind/6.运营能力/6.2.4.产品本地化/global_replay/README.md)随导航检查运行。用 `npm run test:local -- relay` 核对商店报价、春秋时钟、停售查单、回放失配、键盘与窄屏触控。

[塔防试投实验](../../../code/gamedevmind/6.运营能力/6.2.2.数据统计分析/publishing_replay/README.md)随导航检查运行。用 `npm run test:local -- bid` 核对首胜、回传归属、打平点、独立保留组、证据失配和键盘触屏操作。

[新手引导增长实验](../../../code/gamedevmind/6.运营能力/6.2.2.数据统计分析/growth_replay/README.md)随导航检查运行。用 `npm run test:local -- cohort` 核对名册、登录和退款截点、来源权重、单人反例、键盘和窄屏触控。

[雾港点灯实验](../../../code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/beacon_design/README.md)随导航检查运行。用 `npm run test:local -- budget` 核对三关、调参、换序、触控与 Unity 结算记录。

[雾港美术实验](../../../code/gamedevmind/4.生产能力/4.1.1.数字内容生产/harbor_art/README.md)随导航检查运行。用 `npm run test:local -- focus` 核对中心投影、四张 Unity 原图、摘要与计数失配、键盘和手机取样框。

[潮门关卡](../../../docs/工程专题/游戏关卡设计与场景体验.md#复测潮门关卡)随导航检查运行。用 `npm run test:local -- tide` 核对携灯返港、绕行、闸宽编辑、撤销和窄屏触控。

[雾港剧情](../../../docs/工程专题/游戏世界观与剧情设计.md#复测雾港剧情)随导航检查运行。用 `npm run test:local -- story` 单独核对查簿、对白、跳过、读档与重开，使用当前检出版本的网页与剧本。另含[值夜簿实验](../../../code/gamedevmind/3.研发能力/3.3.3.综合业务层功能/harbor_story/README.md)的四张图、线索位置、终点对照、原存档隔离和触屏回归。

[雾港声音实验](../../../code/gamedevmind/2.技术能力/2.1.4.声音/harbor_audio/README.md)随导航检查运行。用 `npm run test:local -- bell` 比较左右声道的离线渲染、七组 Unity 读数、三张图解与两条衰减曲线，检查键盘、手机拖动、复位和异常留档。

[界面空间实验](../../../code/gamedevmind/2.技术能力/2.1.3.UI/harbor_ui/README.md)共用 harbor 用例。回归比较七组实际按钮位置与宽度、四行 Unity 命中记录和三张正文图，并检查临界换行、余油跳转、透明层开关、留档异常、键盘与触屏拖动。

[雾港选路](../../../docs/工程专题/游戏UI设计与用户体验.md#复测雾港界面)随本地导航作业执行。用 `npm run test:local -- harbor` 单独检查键盘、触控、回执超时与重复提交。测试打开检出版本的 HTML，使用演练数据，未连接真实游戏服务端。

`github-readme` 同时抽查 UI、摄像机控制、网游网络同步、客户端底层通用系统、图形与渲染、客户端优化六篇正文。在 1440、390、320 像素下点击目录首项，核对锚点、目标可见性和页面宽度。表格数量、需横滑的表格数和最高表格高度写入 CI 摘要与 `article-layout.json`，仅供复核。

| 项目 | 检查对象 | 门禁内容 |
|---|---|---|
| `desktop` | 当前检出的真实 HTML/JS | 搜索空格/大小写/空结果、等级/角色/分类/学习路径及组合筛选、统计、正文/代码/指南入口、六模块筛选、父子节点折叠、双击互斥、拖拽/滚轮/按钮缩放 |
| `mobile` | Chromium 触屏模拟 | 320×740、390×844、844×390 布局与点击，代码入口、44px 控件、横向标签滑动、拖动防误触、单击展开折叠、文档入口、平移中的双指缩放及单指续拖 |
| `desktop` 的键盘用例 | 桌面与 390px 窄屏 | Tab/Shift+Tab、所有筛选按钮的 Enter/空格、重绘后的焦点保留、方向键/Home/End、节点与文档/缩放控件间进出、可见焦点环、底部遮挡、快捷键及组合键隔离 |
| `github-readme` | GitHub 实际渲染的提交页 | Logo、六张主题图、AI 图、全景预览及赞助图，邮箱联系入口、三处折叠、重点导航链接、真实文章跳转、手机宽度与图片比例 |
| `github-readme` 的首页用例 | 公共仓库首页 | 本地运行和 main push 时，额外检查首页的同一组展示要求 |

导航数量与学习路径从当前生成清单读取；内容清单的一致性仍由原有生成门禁验证。通过真实点击、触摸输入与键盘操作断言结果，不调用页面内部函数驱动界面，不替换页面脚本、图片或 GitHub 响应。

README 的 12 张仓库配图必须加载且尺寸非零，包含 GGFramework 封面。GitHub Stars 徽章校验图片来源和仓库入口，并附加加载诊断，不因第三方徽章服务暂时不可用而阻断本仓库。首页统计与导航清单核对，邮箱在折叠区外可见且只出现一次。

在 1440px、390px 和 320px 下检查主标题保持单行、任务列表链接不拆行、AI 配图宽度至少 160px。推荐框与专题中的运行入口均须指向导读的操作步骤，验证记录单独链接到实跑报告。提交页还会点击运行步骤并核对实际定位。

README 提交页还会遍历导读中的六篇 GGFramework 实践，逐篇检查唯一入口、固定提交路径、适用条件与验证边界、共用环境 / 源码 / 证据锚点，以及桌面和手机布局。按[导读的主入口表](../../../docs/工程实践/GGFramework.md#从问题选择实践入口)实际完成十组“实践 → 图谱节点 → 原实践”跳转，再检查证据锚点与返回导读的链接；不以浏览器回退代替图谱回链。

首页 GGFramework 专题必须位于六大能力域之后、AI 资料中心之前，六篇主题、导读、运行记录与 CI 复现入口在桌面和手机宽度默认可见；七个精选示例必须保留且默认收起，展开后可见、再次收起后隐藏。回归还验证导读返回首页的实际定位，以及旧 `可立即使用的资源` 锚点仍跳到工程实践区，防止调层级后丢失历史回链。

提交页与公开首页的 GGFramework 推荐框均在 1440px、390px 和 320px 下验证。测试实际点击推荐框进入专题，检查封面在视口内、页面无横向溢出、两个仓库链接同行。320px 下分别点击封面、项目总览与 Demo 源码，核对目标仓库的 `#readme` 和进入视口的一级标题。报告保存 320px 的推广卡片展示。

这部分验证系列阅读路径，不运行外部 Unity / ToLua、热更新发布服务、Core 包测试、渠道 SDK、认证 / 支付服务或 GGFramework 的 UI / 资源 / 网络后端。源码核对、操作预期、上游历史结果和本轮文档验证的区别统一见[系列证据分层](../../../docs/工程实践/GGFramework.md#验证方法与证据边界)。

## 当前提交与线上页面

README 默认以本地 `git rev-parse HEAD` 构造 GitHub `/blob/<SHA>/README.md` 地址；CI 使用 `github.sha`，PR 检查合并候选 SHA，避免拿旧 main 的 README 验证新改动。`README_REF` 可指定另一条已在 GitHub 可见的提交；仓库从 `GITHUB_REPOSITORY` 读取，默认 `gonglei007/GameDevMind`。本地 README 必须与该 SHA 内容一致，未提交的 README 修改应先由离线检查核对，再提交并运行真实 GitHub 检查。

本地交互测试验证当前 checkout，无须等待 Pages 发布；本地正文与代码入口读取实际文件/目录 README，不伪造 GitHub 的排版或 tree 页面。在线 blob/tree 路径与特殊字符另由现有 Node URL 回归覆盖。README 的 Pages 入口校验地址，其背后的候选交互行为由本地浏览器门禁覆盖。

公共首页代表 main，PR 只检查候选提交的 README，不把当前首页当作 PR 内容。GitHub 服务不可达、仓库私有且浏览器未认证、提交 SHA 不可见都会使在线 README 项目失败；不会静默切换成本地 Markdown 预览。

## 报告与边界

产物统一写入仓库忽略的 `output/playwright-regression/`：HTML/JSON 报告、展示截图，以及失败时的截图、trace 与视频。CI 两个 job 分别上传 `navigation-browser-report` 和 `github-readme-browser-report`，保留 7 天，测试失败仍上传已生成的产物。可在 HTML 报告中查看 trace；无需把报告发布到 Pages。

配置不自动重试或忽略失败。网络/浏览器安装失败与断言失败都返回非零。现有 Node 状态/坐标计算与 Python 内容门禁继续保留；浏览器回归补足实际布局、原生按键、触摸命中及 GitHub 展示验证。触屏模拟不等于 iOS Safari/安卓真机验收；当前固定测试 Chromium。

全景初始化的延迟居中与窗口 resize 的延迟适配，仅在调度后视图未改变时执行，避免覆盖随后发生的模块筛选、缩放或拖动。现有 `test_navigation_controls.cjs` 用可控帧与计时器验证这两类竞态，并检查无交互时仍会自动适配；手机浏览器用例继续核对放大、缩小后的中心位置，不增加等待或重试掩盖问题。

工作流见 [browser-regression.yml](../../../.github/workflows/browser-regression.yml)。两个浏览器检查均已设为 main 的必需检查；完整保护配置、17 项清单、正反向验收和 PR 更新流程见 [CI 门禁与 main 分支维护](../../../.github/CI_MAINTENANCE.md)。

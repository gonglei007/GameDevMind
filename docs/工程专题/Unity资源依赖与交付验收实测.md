# Unity 资源依赖与交付验收实测

[工程专题](README.md) · [数字内容生产](../../mds/4.生产能力/4.1.1.数字内容生产.md#改稿后哪些入口要重验) · [技能资源生产与交付](技能资源生产与交付.md) · [缺件案例](../../cases/asset-dependency.md) · [运行记录](../工程实践/GGFramework工程验证.md#资源依赖与交付验收)

**没有文件变化，为什么这版仍要拒收？** 美术交付了一批技能资源。开发机保留着共享贴图，两份预制体都能找到它，但交付清单漏了这张图。只比较工程前后两次的文件差异，结果是零。改用入口所需文件与候选交付集合做差，缺件立刻出现。

## 从三个使用者反查同一张图

| 入口 | 直接引用 | 间接依赖 |
| --- | --- | --- |
| A.prefab | A.mat | Shared.png |
| B.prefab | B.mat | Shared.png |
| C.prefab | C.mat | Solo.png |

三个入口各有一个 MeshRenderer。C 用独立贴图作对照。同目录的 Draft.png 没有使用者，专门用来判断工具会不会因为一次草稿保存而要求全量重验。

每次观测先重新导入预制体，用 `AssetDatabase.GetDependencies` 递归取得临时目录内的路径，包含入口自身。再沿 `sharedMaterial.mainTexture` 读取实际绑定的贴图 GUID。前者回答“要带哪些文件”，后者能发现“文件齐了，B 却用了 C 的图”。

## 改稿与交付分开判断

1. **找出变化。** 为每份资源保存相对路径、GUID、源文件与 .meta 的 SHA-256。按路径排序汇总为各入口的摘要。这样即使预制体和 PNG 字节都没变，贴图环绕模式从 Repeat 改为 Clamp 也会触发复核。
2. **检查交付集合。** 按入口计算所需依赖的并集，扣除候选清单包含的文件。先报告缺件，再追到使用它的入口。这里从候选集合移除 Shared.png，磁盘文件保留，模拟开发机缓存掩盖漏交。
3. **核对正确性。** 把 B 的贴图改为有效的 Solo.png。候选集合仍完整，按预期关系核对却应拒绝。修正后再批准写入，用新文件替换上次验收清单，最后重开工程复查。

2026-12-30 · Windows Editor · Unity 6000.7.0f1 · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52651229398/job/162958950378) · [原始记录](../工程实践/验证记录/Unity-Delivery.json)

| 观测 | 变化入口 | 验收动作 | 生效清单 |
| --- | --- | --- | --- |
| 基线 | A、B、C | 写入 | 初版 |
| 草稿 | 无 | 核对 | 初版 |
| 私有材质 | A | 核对 | 初版 |
| 共享图 | A、B | 核对 | 初版 |
| 导入参数 | A、B | 核对 | 初版 |
| 漏交 | 无 | 拒绝缺件 | 初版 |
| 错绑 | B | 拒绝错绑 | 初版 |
| 修复 | B | 写入 | 新版 |
| 重开 | 无 | 核对 | 新版 |

表中变化入口相对**上一次观测**计算，首行登记全部入口。私有材质调色只改 A。共享贴图从红改绿时，A、B 同时变化，C 不变。单改导入设置时，读回的左下角像素仍为绿色，源图摘要不变，只有 .meta 摘要改变。

**重验范围要选对基线。** 修复错绑时，这一步只动了 B。但交付负责人若从上一次验收的初版开始比较，就应复核 A 和 B。可在原始记录中分别比较 `samples[6]`、`samples[0]` 与 `samples[7]` 的 fingerprints。只看最后一次修改会漏掉此前尚未验收的 A。

## 怎样复跑和否决结果

按 [Demo 复现说明](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/documents/editor-delivery.md#复现)启动两次 Editor。[实验源码](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/unity_project/Assets/FrameworkShowcase/Editor/DeliveryProbe.cs)在随机临时目录里生成素材，[校验器](https://github.com/gonglei007/GGFramework-Demo/blob/3bbbda9668a1ab2d7ac0aa769851d5afb8083b42/tools/ci/delivery_probe.py)逐次读取实验记录和磁盘清单。第二次启动必须沿用原目录、原 GUID 和前八次记录，重读后清理临时资源。

- 先查 `versions` 对应的 `stamps`。如果改草稿影响了 C，查是否把整目录都加入了每个入口。若改导入设置没有影响 A、B，查是否遗漏 .meta。
- 若漏交时 `missing` 为空，查验收输入是否误用了本机全部文件。若错绑时仍能通过，查 `slots` 中 B 的实际 GUID 是否与预期一致。
- 查看 `live`。两个拒收点必须保持初版。修复后应切到新版，第二次启动仍应一致。在知识库运行 `python tools/check/delivery_evidence.py` 重算上表，按[维护说明](../../tools/check/README.md#更新数字内容交付记录)核对归档。

## 适用条件与边界

适用于静态入口明确、能事先约定依赖关系的内容交接。全量扫描易于复核，小批次可直接使用。大工程可以按变更文件反查使用者，但要保留上一次验收的依赖关系，避免删除引用后找不到原使用者。路径调整还需[单独核对引用保持](Unity批量改名与引用保持实测.md)。

这里对 .meta 整文件取摘要，非语义改动也可能触发重验。像素读回仅证明实验图的颜色变化。验收文件保存三个入口的摘要，未实际构建或发布这批临时资源。运行时拼接路径、包外资源、变体裁剪、跨平台导入和最终画面仍需按发布目标复验。

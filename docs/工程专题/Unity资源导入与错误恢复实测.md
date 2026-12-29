# Unity 资源导入与错误恢复实测

[工程专题](README.md) · [工具开发与应用](../../mds/4.生产能力/4.2.2.工具开发与应用.md#旧文件恢复了为什么仍显示新图) · [技能资源生产与交付](技能资源生产与交付.md) · [运行记录](../工程实践/GGFramework工程验证.md#资源导入与错误恢复)

**把图标的 PNG 换回去，预制体就恢复了吗？** 技能面板绑定的是 Unity 导入后的纹理。构建脚本能证明旧文件仍在，编辑器还得证明它读到了旧像素，并且预制体仍指向这个对象。把这三项分开检查，才能定位问题。

[失败导出覆盖上次好包](../../cases/build-preserve.md)把非法输入拦在写入之前。这里再往后走一步，先让新图真的生效，再故意让验收失败。

## 在什么时候判定回滚成功

2026-12-29 · Windows x64 Editor · Unity 6000.7.0f1 · Win64 · [主线作业](https://github.com/gonglei007/GGFramework-Demo/actions/runs/52517245508/job/162487587449) · [原始记录](../工程实践/验证记录/Unity-Import.json) · [Editor 源码](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/unity_project/Assets/FrameworkShowcase/Editor/ImportRecovery.cs) · [双进程校验器](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/tools/ci/import_recovery.py)

实验在独立目录生成一张 4×4 红图。将它赋给 `RawImage.texture`，保存预制体，销毁临时对象。此后每次都重新导入预制体，核对它绑定的纹理是否等于按目标路径加载的对象。表内只列目标图，摘要取自磁盘，颜色取自 `Texture2D.GetPixel(0, 0)`。

| 进程 | 观测点 | PNG 摘要前 12 位 | 左下角像素 | 预制体指向 |
| --- | --- | --- | --- | --- |
| 1 | 初始导入 | `d0c71ce843d2` | 红 | 原 GUID |
| 1 | 尺寸拒收 | `d0c71ce843d2` | 红 | 原 GUID |
| 1 | 覆盖后 | `d288ef5f9ae4` | 绿 | 原 GUID |
| 1 | 恢复后 | `d0c71ce843d2` | 红 | 原 GUID |
| 2 | 重开后 | `d0c71ce843d2` | 红 | 原 GUID |
| 2 | 重试成功 | `d288ef5f9ae4` | 绿 | 原 GUID |

1. **拒收不合格候选。** 在另一路径导入 8×4 绿图。它能被 Unity 正常读取，但违反本例的尺寸约定。此时目标仍须是 4×4 红图。
2. **证明新图曾经生效。** 把合格绿图写入目标，保留原 `.meta`，同步强制重导。先读到绿色，再抛出专门的验收异常。缺少绿色这个中间结果，就无法排除覆盖根本没发生。
3. **恢复并重开。** 捕获写入或验收期间的异常，恢复原 PNG 字节并重导。只有预设的验收异常允许实验继续。第一个进程退出后，第二个进程先读回红图，才重试绿图。最终还要检查临时目录及目录的 `.meta` 已清理。

## 读回不一致时怎么查

| 现场 | 先核对 | 下一步 |
| --- | --- | --- |
| 恢复后摘要仍是新版 | 备份取样时机与写回路径 | 保留现场，停止重试，避免备份被再次覆盖 |
| 摘要已恢复，采样仍是绿 | 重导是否完成，实际加载的路径是否正确 | 等待目标导入结束并重新取对象，检查导入设置 |
| 摘要与颜色正确，预制体丢图 | 原始 GUID、目标 .meta 和序列化引用 | 对照版本库恢复对应的元数据，再加载预制体 |
| 首进程正常，重开失败 | 第二进程加载的工程和目录标识 | 检查保存步骤与导入后处理，暂缓发布 |

## 复现和适用范围

按 [Demo 复现说明](https://github.com/gonglei007/GGFramework-Demo/blob/94c6bdf4f0f4c517fdfc3a7ef045370ddbae7a6d/documents/editor-import.md#复现) 准备一次性检出，先关闭占用该项目的 Editor。在 Demo 根目录执行 `python tools/ci/import_recovery.py --output ./output/import-01`。每次用新目录。先看 `import-private/recover.log` 和 `reopen.log`，两个进程都通过才会生成 `public/import.json`。

在知识库执行 `python tools/check/import_evidence.py` 重算表格，执行 `python -m unittest discover -s tools/check -p test_import_evidence.py` 复查反例。[登记步骤](../../tools/check/README.md#更新资源导入与错误恢复记录)要求核对同一轮作业与源码。跨轮比较阶段和结果，每次新建的 GUID 会变化。

**适用条件**　单个写者、可读且不压缩的临时 PNG、允许短暂覆盖的隔离工程。原图很小，可以留一份内存备份。验收前若不允许下游看到任何候选内容，应在独立工程验收后切换版本。

**验证边界**　本次恢复发生在首进程仍能处理异常时，随后正常退出再启动。没有测试写入期间强杀进程、断电、并发读写、多资源事务或平台压缩。左下角单点足以区分这两张纯色图，真实图标还需检查整图、透明度和实际平台显示。

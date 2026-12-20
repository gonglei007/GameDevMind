# Excel → JSON 策划表导出

[游戏数据文件正文](../../../../../mds/4.生产能力/4.2.3.游戏数据文件.md#配置发布前的校验) · [重复 ID 案例](../../../../../cases/config-duplicate-id.md) · [本地实跑](../../../../../docs/补发与导出验证.md#配置校验与发布)

## 快速运行

在本目录的干净副本使用 Python 3.11 或 3.12。示例生成器会写入 `sample/hero_config.xlsx`，不要用这个路径保存手工编辑的表。

```bash
python -m pip install -r requirements.txt
python create_sample.py
python excel_to_json.py
python -m unittest discover -s . -p 'test_*.py' -v
```

示例导出 3 条英雄配置到 `output/hero_config.json`。调用 `export(xlsx, out_json, id_field="id", sheet_name="hero")` 可指定工作表并取得记录数。省略表名时导出当前活动表，自动发布时建议显式指定。

## 数据约定

| 行 | 约束 |
|---|---|
| 1 | 字段名不能为空或重复。默认主键 `id`，只允许 int 或 string |
| 2 | `int`、有限 `float`、`string`、`bool` 或 `ref:表名`。布尔接受 true/false、1/0、yes/no、y/n，忽略大小写 |
| 3 | 字段注释，保留该行 |
| 4 起 | 完全空行跳过。其余行每个字段必填，禁止公式和错误单元格，拒绝整张空表 |

输出按主键的字符串形式索引。整数 7 与文本 007 在 int 列中表示同一主键，冲突时报告表名和两处行号。需要保留前导零时，在源表中以文本保存并声明 string。`ref:items` 表示整数外键，检查同一工作簿 items 表的 `id`，递归检查可达表，允许环。引用表只校验，不合并进根表 JSON。

## 发布与失败

全部校验和序列化通过后，在目标目录写临时文件，刷新并关闭后用 `os.replace` 切换。校验、刷盘或替换失败会抛出异常，脚本返回非零。流水线必须停止发布，不能把留在目录里的旧文件当成本次结果。

[回归测试](test_excel_to_json.py)使用真实临时工作簿。范围是单写入者与单个 JSON 的本地发布。多文件原子切换、编辑冲突、断电恢复和线上兼容性需另行设计。

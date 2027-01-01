"""Validate seven Markdown records locally. User-supplied artifacts are read only as bytes."""
import argparse
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parent
FIELDS = json.loads((ROOT / "fields.json").read_text(encoding="utf-8"))
EMPTY = {"", "待定", "待补", "待填", "暂无", "无", "未指定", "todo", "tbd", "n/a", "-", "—"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_form(path, fields, blank=False):
    text = path.read_text(encoding="utf-8-sig")
    require(text.startswith(f"# {path.stem}\n"), f"{path.name} 标题不符")
    heading = "| 字段 | 填写值 |\n|---|---|\n"
    require(text.count(heading) == 1, f"{path.name} 表头异常")
    intro, table = text.split(heading)
    require("|" not in intro and "```" not in text and "<!--" not in text, f"{path.name} 额外表格或隐藏内容")
    values = {}
    for line in table.strip().splitlines():
        cells = line.strip().split("|")
        require(len(cells) == 4 and not cells[0] and not cells[-1], f"{path.name} 行格式错误")
        key, value = (s.strip() for s in cells[1:3])
        require(key not in values and key in fields, f"{path.name} 未知或重复字段 {key}")
        if blank:
            require(not value, f"{path.name} 模板带值")
        else:
            require(value.casefold() not in EMPTY, "缺少" + key)
        values[key] = value
    require(values.keys() == set(fields), f"{path.name} 字段不全")
    return values


def load(folder, blank=False):
    return {key: read_form(folder / (key + ".md"), fields, blank) for key, fields in FIELDS.items()}


def distinct(names):
    ids = {unicodedata.normalize("NFKC", name).casefold().strip() for name in names}
    return len(ids) == len(names)


def days(risk, key):
    value = risk[key]
    require(re.fullmatch(r"[0-9]{1,6}", value), key + "须为非负整数")
    return int(value)


def timestamp(value):
    return datetime.strptime(value, "%Y-%m-%d %H:%M")


def check(forms, artifact, on):
    choice = forms["技术选型评审表"]
    acceptance = forms["里程碑验收表"]
    debt = forms["技术债务登记表"]
    risk = forms["项目风险清单"]
    incident = forms["事故复盘模板"]
    release = forms["版本发布检查表"]
    shift = forms["技术负责人交接清单"]

    require(choice["候选甲"] != choice["候选乙"] and choice["选定方案"] in ("甲", "乙"), "选型不可比较")
    require(distinct([choice["提案人"], choice["独立复核人"]]), "选型自审")
    require(choice["预期入账次数"] == "1", "领奖约束不符")
    require(choice["决策编号"] == acceptance["决策编号"], "决策不一致")
    require(distinct([acceptance["提交人"], acceptance["验收人"]]), "验收自审")
    require(acceptance["正常路径"] == "通过", "正常路径未通过")
    require(acceptance["失败分支"] == "通过", "缺少失败路径")
    require(acceptance["重试入口"] == "通过", "重试未验收")
    require(all(acceptance[k] == release[k] for k in ("构建", "渠道", "范围", "验收记录")), "验收范围不符")

    require(risk["下游复核"] == "通过", "下游未复核")
    require(risk["风险编号"] == release["风险编号"] and risk["状态"] == "受控", "风险未受控")
    reserve = days(risk, "新增回归人日")
    require(reserve > 0 and days(risk, "原计划保留人日") + reserve <= days(risk, "测试可用人日"), "测试容量不足")
    require(0 < days(risk, "关键路径天数") <= days(risk, "剩余窗口天数"), "超出发布窗口")

    require(timestamp(incident["发现时间"]) <= timestamp(incident["止损时间"]), "止损早于发现")
    require(timestamp(incident["止损时间"]).date() <= on < date.fromisoformat(incident["复查日"]), "复盘日期不符")
    require(incident["事故编号"] == debt["来源事故"], "事故引用不符")
    require(incident["关联债务"] == debt["债务编号"] == shift["未清债务"], "债务交接不一致")
    require(debt["风险受控"] == "是", "仍在受损")
    require(distinct([debt["责任人"], debt["复核人"]]), "债务自审")
    require(on < date.fromisoformat(debt["复查日"]), "债务到期")

    require(release["未清阻断数"] == "0", "仍有阻断项")
    require(release["回退演练"] == "通过", "回退未验证")
    require(distinct([release["决策人"], release["独立复核人"]]), "发布自审")
    require(shift["发布单"] == release["发布单"] and shift["交班人"] == release["决策人"], "交接对象不符")
    require(distinct([shift[k] for k in ("交班人", "接班人", "代理人")]), "交接角色冲突")
    require(shift["接班回执"] == "已接收", "尚未接班")
    require(on <= timestamp(shift["下次检查"]).date()
            and timestamp(shift["下次检查"]) <= timestamp(release["复查时间"]), "观察窗口中断")
    digest = sha256(artifact.read_bytes()).hexdigest()
    require(artifact.stat().st_size > 0 and digest == release["制品摘要"], "制品不符")
    return digest


def main():
    parser = argparse.ArgumentParser(description="预检活动热修材料，结果不授权发布")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--on", type=date.fromisoformat, required=True)
    args = parser.parse_args()
    try:
        digest = check(load(args.folder), args.artifact, args.on)
    except (ValueError, OSError) as exc:
        print("阻断", exc, file=sys.stderr)
        return 1
    print("材料可提交人工复核", digest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

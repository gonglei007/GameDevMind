"""候选包材料预检。只给出能否进入人工放行评审的结论。"""
import argparse
import json
from pathlib import Path
import sys


# 关键路径由验收方案约定。不能通过删除用例缩小检查范围。
REQUIRED = {"purchase", "settlement", "recovery", "overnight", "compatibility"}


def assess(report, build, scope):
    if not all(isinstance(v, str) and v.strip() for v in (build, scope)):
        raise ValueError("必须指定候选包与测试范围")
    issues = []
    if report.get("build") != build or report.get("scope") != scope:
        issues.append("候选包或范围不匹配")
    seen = set()
    for row in report["checks"]:
        name = row["journey"]
        if name not in REQUIRED or name in seen:
            issues.append(f"{name} 未知或重复的旅程")
        seen.add(name)
        if (row.get("build"), row.get("scope")) != (build, scope):
            issues.append(f"{name} 证据来自其他构建或范围")
        for field in ("tester", "expected", "actual", "evidence"):
            value = row.get(field)
            if not isinstance(value, str) or value.strip().lower() in {
                    "", "-", "待测", "待补", "未验证", "todo", "n/a"}:
                issues.append(f"{name} 缺少 {field}")
        if type(row.get("repeats")) is not int or row["repeats"] < 1:
            issues.append(f"{name} 无有效执行次数")
        if row.get("status") != "pass":
            issues.append(f"{name} 未通过")
    issues.extend(f"{name} 未提交" for name in sorted(REQUIRED - seen))
    blockers = report.get("open_blockers")
    if not isinstance(blockers, list) or blockers:
        issues.append("阻断项未核清")
    return issues


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--build", required=True)
    parser.add_argument("--scope", required=True)
    args = parser.parse_args(argv)
    try:
        report = json.loads(args.report.read_text(encoding="utf-8-sig"))
        issues = assess(report, args.build, args.scope)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print("材料无效", exc, file=sys.stderr)
        return 2
    print("暂停放行" if issues else "可提交人工评审", *issues, sep="\n")
    return int(bool(issues))


if __name__ == "__main__":
    raise SystemExit(main())

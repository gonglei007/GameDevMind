"""检查构造的本地化、反馈、审批记录。无模型、商店和外部服务调用。"""
from collections import Counter
from string import Formatter

from operations import instant, named


def fields(template):
    if not named(template):
        raise ValueError("empty message")
    result = Counter()
    for _, field, spec, conversion in Formatter().parse(template):
        if field is not None:
            if not field.isidentifier() or spec or conversion:
                raise ValueError("simple named fields only")
            result[field] += 1
    return result


def messages(source, translated):
    """只演练约定使用 one/other 两个分支的目标模板。"""
    if set(source) != {"one", "other"} or source.keys() != translated.keys():
        raise ValueError("missing or extra branch")
    for key in source:
        if fields(source[key]) != fields(translated[key]):
            raise ValueError(f"field mismatch: {key}")
    return [translated["one" if n == 1 else "other"].format(player="R1", count=n)
            for n in (0, 1, 2)]


def audit_feedback(labels, clusters):
    """对照已匿名、人工标注的样本。任何遗漏、分歧或支付问题都转人工。"""
    covered = set()
    manual = {k for k, label in labels.items() if label in ("billing", "unknown")}
    for topic, keys in clusters:
        if not named(topic) or not keys:
            raise ValueError("missing evidence")
        for key in keys:
            if key not in labels or key in covered:
                raise ValueError("unknown or repeated evidence")
            covered.add(key)
            if labels[key] != topic:
                manual.add(key)
    omitted = labels.keys() - covered
    return sorted(omitted), sorted(manual | omitted)


def disclosure(context, observed, records, now):
    """项目内复核清单。记录按市场、包号、组件版本、数据项、用途绑定。"""
    instant(now)
    if not observed or len(context) != 2 or not all(map(named, context)):
        raise ValueError("inventory required")
    pending = set(observed)
    if len(pending) != len(observed) or any(len(row) != 3 or not all(map(named, row)) for row in pending):
        raise ValueError("invalid data flow")
    for scope, flow, owner, source, start, expires in records:
        if (scope != context or flow not in pending or not named(owner) or not named(source)
                or not instant(start) <= now < instant(expires)):
            raise ValueError("review record mismatch")
        pending.remove(flow)
    return sorted(pending)


class Push:
    """可选通知的模拟适配器。假定下游按业务键合并同一通知。"""
    def __init__(self, key):
        if not named(key):
            raise ValueError("missing key")
        self.key = key
        self.sent = []
        self.state = "ready"

    def send(self):
        if self.state != "ready":
            raise ValueError("not ready")
        self.sent.append(self.key)
        self.state = "waiting"
        return len(self.sent)

    def timeout(self, attempt):
        if self.state == "waiting" and attempt == len(self.sent):
            self.state = "ready" if attempt < 2 else "fallback"

    def confirm(self, key, attempt):
        if key == self.key and type(attempt) is int and 1 <= attempt <= len(self.sent):
            self.state = "confirmed"

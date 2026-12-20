"""跨日活动演练。各项只读规则和临时文件使用构造的样本。"""
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from campaign import claim, connect, retention, score
from checks import Push, audit_feedback, disclosure, messages
from operations import EAST, authorize, inventory, log_probe

BEGIN = datetime(2026, 12, 18, tzinfo=EAST)
MID = BEGIN + timedelta(days=1)
END = MID + timedelta(days=1)
BEFORE = MID - timedelta(minutes=1)
AFTER = MID + timedelta(minutes=1)
ASSETS = {"event": ("ops", END + timedelta(days=1), ["cdn"]),
          "cdn": ("infra", END + timedelta(days=1), ["domain"]),
          "domain": ("infra", MID, [])}
PERMIT = ("support", "east", BEGIN, MID, "ticket-7", "duty-lead")
EVENTS = [
    ("a", "A", "new", BEFORE, BEFORE), ("b", "B", "new", BEFORE, BEFORE),
    ("c", "C", "new", BEFORE, BEFORE), ("a1", "A", "login", AFTER, AFTER),
    ("a1", "A", "login", AFTER, MID + timedelta(hours=2)),
    ("b1", "B", "login", AFTER, END + timedelta(hours=1)),
    ("c1", "C", "login", BEFORE, AFTER),
]
SOURCE = {"one": "{player}: {count} reward", "other": "{player}: {count} rewards"}
TEXT = {"one": "{player}: {count} premio", "other": "{player}: {count} premios"}
LABELS = {"t1": "lag", "t2": "lag", "t3": "billing"}
RESULTS = {"match1": ("R1", 8)}
SCOPE = ("market-A", "build-2")
FLOWS = [("stats-v2", "region", "metrics"), ("stats-v2", "region", "notice")]
RECORDS = [(SCOPE, FLOWS[0], "owner", "review-17", BEGIN, END)]


def run(folder):
    print("inventory", inventory(ASSETS, "event", END))
    print("disk", log_probe(folder))
    print("access", [authorize("support", "east", "read", t, PERMIT)[-1] for t in (BEFORE, MID)])
    print("retention", [retention(EVENTS, BEGIN.date(), t) for t in (END, END + timedelta(hours=2))])
    print("locale", messages(SOURCE, TEXT))
    print("feedback", audit_feedback(LABELS, [("lag", ["t1", "t2"])]))
    with closing(connect(folder / "event.db")) as db:
        def get(key, day, at):
            return claim(db, "R1", key, day.date().isoformat(), at, BEGIN, END)

        print("calendar", get("a", BEGIN, BEFORE), get("a", BEGIN, AFTER),
              get("a", MID, AFTER), get("b", MID, AFTER))
        push = Push("R1/day2")
        push.timeout(push.send())
        push.timeout(push.send())
        prior = push.state
        push.confirm(push.key, 1)
        print("provider", len(push.sent), prior, push.state,
              db.execute("SELECT SUM(amount) FROM grants").fetchone()[0])
        print("score", [score(db, RESULTS, "match1", "R1", n) for n in (8, 8, 80)])
    print("disclosure", disclosure(SCOPE, FLOWS, RECORDS, MID))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        run(Path(tmp))

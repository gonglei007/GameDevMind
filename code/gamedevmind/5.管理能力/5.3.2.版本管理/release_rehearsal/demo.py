"""运行构造的发布场景，无远端读写。"""
from pathlib import Path
from tempfile import TemporaryDirectory

from event import replay, shutdown_replay
from hotfix import rehearse
from planning import debt_status, milestone, owners, remaining, schedule, waiting

CAPACITY = {"dev": 6, "qa": 3}
TASKS = {
    "fix": ({"dev": 3}, []),
    "verify": ({"qa": 2}, ["fix"]),
    "banner": ({"dev": 1, "qa": 2}, ["verify"]),
}
DAYS = {"fix": (3, []), "verify": (2, ["fix"]), "notice": (1, []),
        "publish": (1, ["verify", "notice"])}
OWNERS = [("pause", "ops", "dev", "qa"), ("patch", "lead", "dev", "qa"),
          ("reopen", "lead", "ops", "qa")]
PRESENT = {"ops", "lead", "dev", "qa"}
BLOCKED = [("one", "build", 2, False), ("two", "build", 5, False),
           ("three", "build", 7, False), ("four", "access", 1, True)]
EVIDENCE = [(case, "rc2", "dev", "qa", True) for case in ("play", "reconnect", "reward", "stop")]


if __name__ == "__main__":
    print("review", replay("request"), replay("once"))
    print("debt", debt_status("ops", 7, 3, 4), debt_status("ops", 7, 8, 0, retired=True, regression=True))
    print("milestone", milestone("rc2", EVIDENCE))
    print("hotfix", rehearse())
    print("sprint", remaining(CAPACITY, TASKS, list(TASKS)), remaining(CAPACITY, TASKS, ["fix", "verify"]))
    print("roles", owners(OWNERS, PRESENT))
    print("blockers", waiting(10, BLOCKED))
    print("schedule", schedule(DAYS))
    with TemporaryDirectory() as tmp:
        print("stop", shutdown_replay(Path(tmp) / "events.db"))

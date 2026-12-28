"""Reconcile channel-session events with the Windows Player trace and the pinned SDK."""
from hashlib import sha256
import json
from pathlib import Path
import re

from receipt_evidence import timestamp

RAW = Path("docs/工程实践/验证记录/Unity-Middleware.json")
GUIDE = Path("docs/工程专题/Unity插件初始化与回调隔离实测.md")
STEP = "Verify channel initialization, callback isolation and Unity host teardown"
SCOPE = "插件初始化与回调隔离"
TOPICS = {"3.1.7": ("channel-host", "两种退出时点、旧回调隔离与四个宿主释放")}
PACKAGE = "com.gonglei.ggframework.gguser.channels"
SDK = "a5af63f08d8e0991881077d2596774a21e53c51e"
SOURCE = f"https://github.com/gonglei007/GGFramework-GGUser/blob/{SDK}/GGUser/Packages/{PACKAGE}/Runtime"


def require(ok, detail):
    if not ok:
        raise ValueError(f"插件回调 · {detail}")


def check_lock(lock):
    channel = lock["dependencies"].get(PACKAGE, {})
    require(channel.get("hash") == SDK and channel.get("source") == "git" and channel.get("version") ==
            f"https://github.com/gonglei007/GGFramework-GGUser.git?path=/GGUser/Packages/{PACKAGE}#channels-v0.1.0-preview.2",
            "渠道包与源码依据不一致")


def replay(data):
    rows = data["trials"]
    require(isinstance(rows, list) and len(rows) == 2, "退出时点不完整")
    for stage, row in zip(("Initializing", "LoggingIn"), rows):
        login = stage == "LoggingIn"
        require(row["exitAt"] == stage and row["previousEvents"] == ("Initialized" if login else ""), "旧会话")
        events = row["events"].split(",")
        require(events == ["InitializationFailed", "Initialized", "LoginSucceeded"]
                and row["identity"] == "current", "事件或身份")
        # Old init/login result, accepted login, duplicate and post-exit login.
        # Interrupting login also requires one worker delivery to finish the old initialization.
        posted = 4 + int(login)
        for field, expected in (("previousStarts", 1), ("previousLogins", int(login)),
                                ("starts", len(events) - 1), ("logins", events.count("LoginSucceeded")),
                                ("posted", posted), ("pumped", posted), ("queued", 0),
                                ("destroyed", 2), ("disposed", 2)):
            require(type(row[field]) is int and row[field] == expected, f"{stage} {field}")
        for field in ("workers", "ownerOnly", "busyRejected", "failedCleanly", "retryIsolated",
                      "lateIsolated", "duplicateIsolated", "closed", "detached"):
            require(row[field] is True, f"{stage} {field}")
    return rows


def table(data):
    lines = ["| 退出时点 | 投递 / 处理 | 新会话初始化 / 登录 | 宿主销毁 / 插件释放 | 队列剩余 |",
             "| --- | --- | --- | --- | --- |"]
    for row in replay(data):
        label = "初始化中" if row["exitAt"] == "Initializing" else "登录中"
        lines.append(f"| {label} | {row['posted']} / {row['pumped']} | {row['starts']} / {row['logins']} "
                     f"| {row['destroyed']} / {row['disposed']} | {row['queued']} |")
    return "\n".join(lines)


def verify(root, run, after, before):
    raw = (root / RAW).read_bytes().replace(b"\r\n", b"\n")
    require(sha256(raw).hexdigest() == run["middleware_sha256"], "摘要")
    data = json.loads(raw)
    require(data["revision"] == run["revision"] and data["graphics"] == "Direct3D11"
            and "Unity " + data["unity"] == run["version"] and re.fullmatch("[a-f0-9]{32}", data["run"]), "来源")
    require(timestamp(after) <= timestamp(data["startedUtc"]) < timestamp(data["finishedUtc"]) <= timestamp(before),
            "时间顺序")
    jobs = run["topics"]["4.3.3"]["jobs"]
    topic = run["topics"].get("3.1.7", {})
    require(topic.get("jobs") == jobs and topic.get("stage") == TOPICS["3.1.7"][0]
            and topic.get("step") == STEP and topic.get("scope") == SCOPE, "作业步骤")
    guide = (root / GUIDE).read_text(encoding="utf-8-sig")
    base = f"https://github.com/{run['repository']}"
    code = f"{base}/blob/{run['revision']}"
    for token in (table(data), f"](../工程实践/验证记录/{RAW.name})",
                  f"]({base}/actions/runs/{run['run_id']}/job/{jobs[0]})",
                  f"]({code}/unity_project/Assets/FrameworkShowcase/MiddlewarePlayer.cs)",
                  f"]({code}/unity_project/Assets/FrameworkShowcase/MiddlewareHost.cs)",
                  f"]({code}/tools/ci/middleware.py)", f"]({SOURCE}/ChannelSdkSession.cs)",
                  f"]({SOURCE}/IChannelSdk.cs)"):
        require(token in guide, "专题数据或来源")
    return data["trials"]


if __name__ == "__main__":
    print(table(json.loads((Path(__file__).resolve().parents[2] / RAW).read_bytes())))

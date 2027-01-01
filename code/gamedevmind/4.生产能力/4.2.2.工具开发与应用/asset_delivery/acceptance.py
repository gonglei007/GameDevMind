"""只检查样例约定的动作、版本和页面状态，不代替项目签收。"""
from assets import check, text


def decide(mana, hit, cost):
    if hit:
        return "hit", mana
    if mana < cost:
        return "denied", mana
    return "cast", mana - cost


def accept(version, records, cost):
    required = {"cast": (6, False), "low": (2, False), "interrupted": (6, True)}
    check(text(version) and isinstance(records, list), "invalid matrix")
    check(type(cost) is int and 2 < cost <= 6, "matrix no longer covers cost")
    seen = set()
    for record in records:
        check(isinstance(record, dict), "invalid row")
        key = record.get("id")
        mana, hit = record.get("mana"), record.get("hit")
        check(text(key) and key in required and key not in seen, f"invalid case: {key}")
        check(record.get("version") == version and text(record.get("owner")), f"stale case: {key}")
        check(type(mana) is int and type(hit) is bool and (mana, hit) == required[key],
              f"wrong input: {key}")
        check(type(record.get("left")) is int
              and (record.get("state"), record["left"]) == decide(mana, hit, cost), f"mismatch: {key}")
        seen.add(key)
    check(seen == required.keys(), "missing cases")


def walk(edges, events):
    state = "loading"
    path = [state]
    for event in events:
        check(isinstance(edges, dict) and isinstance(edges.get(state), dict)
              and text(edges[state].get(event)), f"missing: {state}/{event}")
        state = edges[state][event]
        path.append(state)
    return path


def verify_ui(edges):
    for event, target, back in (("done", "ready", "refresh"), ("none", "empty", "refresh"),
                                ("timeout", "error", "retry")):
        check(walk(edges, [event, back, "done"]) == ["loading", target, "loading", "ready"],
              f"broken route: {event}")
    check(set(edges) == {"loading", "empty", "ready", "error"}
          and set(edges["loading"]) == {"done", "none", "timeout"}
          and all(len(edges[k]) == 1 for k in ("empty", "ready", "error")), "unexpected transition")

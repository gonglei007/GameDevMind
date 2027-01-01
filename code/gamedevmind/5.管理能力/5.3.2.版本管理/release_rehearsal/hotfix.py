"""只操作临时目录中新建的 Git 仓库，不读取调用项目的分支和远端。"""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from event import replay


def rehearse():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        env = {key: val for key, val in os.environ.items() if not key.upper().startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT="0")

        def git(*args):
            proc = subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, text=True)
            if proc.returncode:
                raise RuntimeError(f"git {args[0]}: {proc.stderr}")
            return proc.stdout.strip()

        def save(name, value):
            (root / name).write_bytes((value + "\n").encode())
            git("add", "--", name)
            git("commit", "-qm", f"set {name} to {value}")

        def result(ref):
            # 只读白名单中的策略值，不执行仓库中的代码。
            return replay(git("show", f"{ref}:policy.txt"))[-1]

        git("init", "-q", "-b", "main")
        git("config", "user.name", "Release Lab")
        git("config", "user.email", "lab@example.invalid")
        git("config", "core.autocrlf", "false")
        save("policy.txt", "request")
        git("tag", "v1.4")
        save("next.txt", "not released")
        git("tag", "candidate")
        git("switch", "-qc", "fix", "v1.4")
        save("policy.txt", "once")
        git("tag", "v1.4.1")
        changed = git("diff", "--name-only", "v1.4", "v1.4.1").splitlines()
        patch_files = git("ls-tree", "--name-only", "v1.4.1").splitlines()
        git("switch", "-q", "main")
        git("merge", "--no-ff", "--no-edit", "fix")
        git("merge-base", "--is-ancestor", "fix", "main")
        return {
            "balances": {ref: result(ref) for ref in ("v1.4", "v1.4.1", "candidate", "main")},
            "changed": changed,
            "patch": patch_files,
            "main": git("ls-tree", "--name-only", "main").splitlines(),
        }

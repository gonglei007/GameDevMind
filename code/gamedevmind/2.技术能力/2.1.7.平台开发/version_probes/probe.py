"""Run one real toolchain at a time. No repository files are used for build output."""
import argparse
import json
import os
from pathlib import Path
import platform
import socket
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent


def run(*args, expect_error=None):
    result = subprocess.run(args, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            errors="replace", timeout=90)
    if expect_error is not None:
        if result.returncode == 0 or expect_error not in result.stdout:
            raise RuntimeError(f"Expected {expect_error}: {result.stdout}")
    elif result.returncode:
        raise RuntimeError(f"{args[0]} failed: {result.stdout}")
    return result.stdout.strip()


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def cpp():
    msvc = os.name == "nt"
    compiler = "cl" if msvc else "g++"
    if not msvc:
        print(run(compiler, "--version").splitlines()[0])
    for standard, span in [(17, False), (20, True), (17, True)]:
        reject = standard == 17 and span
        name = f"hits-{standard}-{int(span)}"
        exe = Path.cwd() / (name + ".exe" if msvc else name)
        flags = (["/EHsc", f"/std:c++{standard}", "/Fe:" + str(exe)] if msvc
                 else [f"-std=c++{standard}", "-o", str(exe)])
        if span:
            flags.append("/DUSE_SPAN" if msvc else "-DUSE_SPAN")
        log = run(compiler, *flags, ROOT / "span.cpp",
                  expect_error="PROBE_SPAN_MISSING" if reject else None)
        if msvc and not span:
            print(log.splitlines()[0])
        if not reject:
            require(run(exe) == "7,0", "damage totals changed")
        print(f"C++{standard} span={span}:", "rejected as expected" if reject else "7,0")


def r8():
    jar = Path(os.environ["ANDROID_HOME"]) / "build-tools/36.0.0/lib/d8.jar"
    r8cmd = ("java", "-cp", jar, "com.android.tools.r8.R8")
    print(run("javac", "-version"), run(*r8cmd, "--version").splitlines()[0])
    run("javac", "--release", "11", "-d", ".", ROOT / "Lobby.java")
    run("jar", "cf", "input.jar", "Lobby.class", "ChannelCallback.class")
    def invoke(archive, **kw):
        return run("java", "-cp", archive, "Lobby", "ChannelCallback", **kw)

    require(invoke("input.jar") == "lobby-ready", "input callback broken")
    for keep in (False, True):
        rules = "-keep class Lobby { public static void main(java.lang.String[]); }\n"
        if keep:
            rules += "-keep class ChannelCallback { public static java.lang.String onReady(); }\n"
        Path("rules.pro").write_text(rules, encoding="ascii")
        output = "kept.jar" if keep else "removed.jar"
        run(*r8cmd, "--classfile", "--release", "--lib", os.environ["JAVA_HOME"],
            "--pg-conf", "rules.pro", "--output", output, "input.jar")
        if keep:
            require(invoke(output) == "lobby-ready", "callback not preserved")
        else:
            invoke(output, expect_error="ClassNotFoundException: ChannelCallback")
    print("reflection: original OK, missing rule rejected, targeted rule OK")


def linux():
    print(platform.freedesktop_os_release()["PRETTY_NAME"], run("ip", "-V"), run("ss", "-V"))
    devices = json.loads(run("ip", "-j", "-4", "address", "show", "dev", "lo"))
    require(any(a["local"] == "127.0.0.1" for d in devices for a in d["addr_info"]),
            "loopback IPv4 missing")

    def listening():
        return any(row.split()[3] == f"127.0.0.1:{port}"
                   for row in run("ss", "-H", "-4", "-ltn", f"sport = :{port}").splitlines())

    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        port = server.getsockname()[1]
        require(not listening(), "bound socket already listening")
        server.listen(1)
        require(listening(), "listener missing")
    require(not listening(), "listener remained after close")
    print("lo IPv4 OK, TCP LISTEN: absent -> present -> absent")


if __name__ == "__main__":
    probes = {"cpp": cpp, "r8": r8, "linux": linux}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", choices=probes)
    args = parser.parse_args()
    here = Path.cwd()
    with tempfile.TemporaryDirectory() as temp:
        try:
            os.chdir(temp)
            probes[args.probe]()
        finally:
            os.chdir(here)

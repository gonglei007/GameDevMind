"""Print a small allowlisted environment snapshot to the Linux Format Check job log."""
import json
import os
from pathlib import Path
import platform
import subprocess

MARKER = "EVIDENCE_ENVIRONMENT_V1="
KEYS = {"ImageOS", "ImageVersion", "Python", "Node", ".NET", "Go", "C++", "Java", "R8"}


def version(*command):
    return subprocess.check_output(command, stderr=subprocess.STDOUT, text=True).splitlines()[0].strip()


def capture():
    java = str(Path(os.environ["JAVA_HOME_17_X64"]) / "bin/java")
    r8 = str(Path(os.environ["ANDROID_HOME"]) / "build-tools/36.0.0/lib/d8.jar")
    return {
        "ImageOS": os.environ["ImageOS"], "ImageVersion": os.environ["ImageVersion"],
        "Python": platform.python_version(), "Node": version("node", "--version"),
        ".NET": version("dotnet", "--version"), "Go": version("go", "version"),
        "C++": version("c++", "--version"), "Java": version(java, "-version"),
        "R8": version(java, "-cp", r8, "com.android.tools.r8.R8", "--version"),
    }


if __name__ == "__main__":
    print(MARKER + json.dumps(capture(), sort_keys=True))

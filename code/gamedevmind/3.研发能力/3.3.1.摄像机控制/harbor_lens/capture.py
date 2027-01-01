"""Capture real shader outputs in a new, isolated Built-in project."""
import argparse
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
SOURCES = ("Lens.cs", "Quayside.cs", "Lens.shader")


def capture(editor, project):
    project = project.resolve()
    project.mkdir(parents=True, exist_ok=False)
    for folder in ("Assets/Editor", "ProjectSettings", "Packages"):
        (project / folder).mkdir(parents=True)
    (project/"ProjectSettings/ProjectVersion.txt").write_text(
        "m_EditorVersion: 2022.3.62f3\n", encoding="utf-8")
    (project/"Packages/manifest.json").write_text(
        '{"dependencies":{"com.unity.modules.physics":"1.0.0","com.unity.modules.imageconversion":"1.0.0"}}', encoding="utf-8")
    for name in SOURCES:
        target = "Assets/Editor" if name.endswith(".cs") else "Assets"
        shutil.copyfile(ROOT/name, project/target/name)
    log = project/"unity.log"
    print(log, flush=True)
    subprocess.run([str(editor), "-batchmode", "-quit", "-force-d3d11", "-projectPath", str(project),
                    "-job-worker-count", "2", "-logFile", str(log), "-executeMethod", "Lens.Run"],
                   check=True, timeout=600)
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("LENS "):
            print(line)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("editor", type=Path)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    capture(args.editor, args.project)

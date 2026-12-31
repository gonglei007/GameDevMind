"""Create an isolated, fresh Unity Built-in project and capture four still frames."""
import argparse
from pathlib import Path
import shutil
import subprocess


def render(editor, project):
    root = Path(__file__).resolve().parent
    project = project.resolve()
    project.mkdir(parents=True, exist_ok=False)
    (project / "Assets/Editor").mkdir(parents=True)
    (project / "ProjectSettings").mkdir()
    (project / "ProjectSettings/ProjectVersion.txt").write_text(
        "m_EditorVersion: 2022.3.62f3\n", encoding="utf-8")
    (project / "Packages").mkdir()
    (project / "Packages/manifest.json").write_text(
        '{"dependencies":{"com.unity.modules.imageconversion":"1.0.0"}}', encoding="utf-8")
    shutil.copyfile(root / "HarborCapture.cs", project / "Assets/Editor/HarborCapture.cs")
    shutil.copyfile(root / "Facets.shader", project / "Assets/Facets.shader")
    log = project / "unity.log"
    print("Unity log:", log, flush=True)
    subprocess.run([str(editor), "-batchmode", "-quit", "-force-d3d11", "-projectPath", str(project),
                    "-logFile", str(log), "-executeMethod", "HarborCapture.Run"], check=True)
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("HARBOR "):
            print(line)
    for name in ("unlit", "busy", "lit", "low"):
        if not (project / "frames" / (name + ".png")).is_file():
            raise RuntimeError("missing frame: " + name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("editor", type=Path)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    render(args.editor, args.project)

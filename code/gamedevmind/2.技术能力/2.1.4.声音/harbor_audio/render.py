"""Create an isolated, fresh Unity project and capture seven stereo measurements."""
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
        '{"dependencies":{"com.unity.modules.audio":"1.0.0"}}', encoding="utf-8")
    shutil.copyfile(root / "HarborAudio.cs", project / "Assets/Editor/HarborAudio.cs")
    log = project / "unity.log"
    print("Unity log:", log, flush=True)
    subprocess.run([str(editor), "-batchmode", "-nographics", "-job-worker-count", "2", "-projectPath", str(project),
                    "-logFile", str(log), "-executeMethod", "HarborAudio.Run"], check=True, timeout=600)
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("HARBOR "):
            print(line)
    if not (project / "levels.csv").is_file():
        raise RuntimeError("No levels captured")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("editor", type=Path)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    render(args.editor, args.project)

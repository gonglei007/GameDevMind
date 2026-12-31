"""Run the UGUI hit and focus probe in a disposable Unity project."""
import argparse
from pathlib import Path
import shutil
import subprocess


def capture(editor, project):
    project = project.resolve()
    project.mkdir(parents=True, exist_ok=False)
    for folder in ("Assets/Editor", "ProjectSettings", "Packages"):
        (project / folder).mkdir(parents=True)
    (project / "ProjectSettings/ProjectVersion.txt").write_text(
        "m_EditorVersion: 2022.3.62f3\n", encoding="utf-8")
    (project / "Packages/manifest.json").write_text(
        '{"dependencies":{"com.unity.ugui":"1.0.0"}}', encoding="utf-8")
    shutil.copyfile(Path(__file__).with_name("HarborUI.cs"), project / "Assets/Editor/HarborUI.cs")
    log = project / "unity.log"
    print(log, flush=True)
    subprocess.run([str(editor), "-batchmode", "-nographics", "-projectPath", str(project),
                    "-job-worker-count", "2", "-logFile", str(log), "-executeMethod", "HarborUI.Run"],
                   check=True, timeout=600)
    print((project / "hits.csv").read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("editor", type=Path)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    capture(args.editor, args.project)

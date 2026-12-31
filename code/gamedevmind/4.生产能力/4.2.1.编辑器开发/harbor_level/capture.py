"""Run the gate collision and visibility probe in a disposable Unity project."""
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
        '{"dependencies":{"com.unity.modules.jsonserialize":"1.0.0","com.unity.modules.physics":"1.0.0"}}', encoding="utf-8")
    shutil.copyfile(Path(__file__).with_name("HarborLevel.cs"), project / "Assets/Editor/HarborLevel.cs")
    shutil.copyfile(Path(__file__).with_name("level.json"), project / "level.json")
    log = project / "unity.log"
    print(log, flush=True)
    subprocess.run([str(editor), "-batchmode", "-nographics", "-projectPath", str(project),
                    "-job-worker-count", "2", "-logFile", str(log), "-executeMethod", "HarborLevel.Run"],
                   check=True, timeout=600)
    print((project / "results.csv").read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("editor", type=Path)
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    capture(args.editor, args.project)

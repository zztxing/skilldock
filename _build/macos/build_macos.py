# -*- coding: utf-8 -*-
"""一键构建 SkillDock macOS ARM64 本地应用与发行包。"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
VER = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8-sig"))


def run(script):
    subprocess.run([sys.executable, str(HERE / script)], cwd=HERE, check=True)


def main():
    pkg = HERE / "package.json"
    data = json.loads(pkg.read_text(encoding="utf-8"))
    data["version"] = VER["version"]
    pkg.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run("sync_assets.py")
    run("gen_icns.py")
    run("assemble_app.py")


if __name__ == "__main__":
    main()

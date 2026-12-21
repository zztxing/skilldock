# -*- coding: utf-8 -*-
"""同步前端资源、版本与 macOS 配置到 _build/macos/app/。"""
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
APP = HERE / "app"
STATIC = ROOT / "static"
APP.mkdir(parents=True, exist_ok=True)

for name in ("index.html", "app.css", "app.js", "i18n.js", "favicon.svg"):
    shutil.copy2(STATIC / name, APP / name)

icons = APP / "icons"
icons.mkdir(exist_ok=True)
for f in (STATIC / "icons").iterdir():
    if f.is_file():
        shutil.copy2(f, icons / f.name)

(APP / "assets").mkdir(exist_ok=True)
shutil.copy2(ROOT / "assets" / "SkillDock.png", APP / "logo.png")
shutil.copy2(ROOT / "assets" / "SkillDock.png", APP / "assets" / "SkillDock.png")
shutil.copy2(HERE / "agents.json", APP / "agents.json")

ver = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8-sig"))
ver["runtime"] = "Node.js / Electron (macOS ARM64)"
for k in ("installDir", "downloadDir"):
    ver.pop(k, None)
(APP / "VERSION.json").write_text(json.dumps(ver, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"已同步 macOS 前端资源，版本 {ver['version']} ({ver['build']})")

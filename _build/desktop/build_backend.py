# -*- coding: utf-8 -*-
"""构建桌面版内嵌后端 skilldock-server.exe（PyInstaller 单文件，无控制台）。"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent            # SkillDock 源码根
DEPS = ROOT / "_build" / "deps"
WORK = HERE / "build" / "pyi_work"
TMP = HERE / "build" / "pyi_tmp"
DIST = HERE / "backend"
ASSETS = ROOT / "assets"

# 版本号唯一数据源：从源码根 VERSION.json 读取
_ver = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))
VERSION = str(_ver["version"])
VER_TUPLE = tuple(int(x) for x in (VERSION.split(".") + ["0", "0"])[:4])

for d in (WORK, TMP, DIST):
    d.mkdir(parents=True, exist_ok=True)

ENV = os.environ.copy()
ENV["PYTHONPATH"] = str(DEPS) + os.pathsep + ENV.get("PYTHONPATH", "")
ENV["TMP"] = ENV["TEMP"] = ENV["TMPDIR"] = str(TMP)
SEP = ";"


def version_rc() -> Path:
    p = HERE / "build" / "version_server.txt"
    p.write_text('''# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(filevers=%s, prodvers=%s, mask=0x3f, flags=0x0,
    OS=0x40004, fileType=0x1, subtype=0x0, date=(0,0)),
  kids=[
    StringFileInfo([StringTable('080404b0', [
      StringStruct('CompanyName', '沐风'),
      StringStruct('FileDescription', 'SkillDock 本地服务'),
      StringStruct('FileVersion', '%s'),
      StringStruct('InternalName', 'skilldock-server'),
      StringStruct('LegalCopyright', 'Copyright (C) 2026'),
      StringStruct('OriginalFilename', 'skilldock-server.exe'),
      StringStruct('ProductName', 'SkillDock'),
      StringStruct('ProductVersion', '%s'),
    ])]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])
  ]
)
''' % (VER_TUPLE, VER_TUPLE, VERSION + ".0", VERSION), encoding="utf-8")
    return p


def main():
    icon = str(ASSETS / "SkillDock.ico")
    args = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--noconsole",
        "--name", "skilldock-server",
        "--icon", icon,
        "--version-file", str(version_rc()),
        "--distpath", str(DIST),
        "--workpath", str(WORK),
        "--specpath", str(HERE / "build"),
        "--add-data", str(ROOT / "static") + SEP + "static",
        "--add-data", str(ROOT / "agents.json") + SEP + ".",
        "--add-data", str(ROOT / "logo.png") + SEP + ".",
        "--add-data", str(ROOT / "logo.ico") + SEP + ".",
        "--add-data", str(ROOT / "VERSION.json") + SEP + ".",
        str(ROOT / "server.py"),
    ]
    print("构建后端服务...", flush=True)
    r = subprocess.run(args, cwd=str(ROOT), env=ENV)
    if r.returncode != 0:
        raise SystemExit("后端构建失败")
    exe = DIST / "skilldock-server.exe"
    if not exe.exists():
        raise SystemExit("后端产物缺失")
    print("后端完成: %.2f MB" % (exe.stat().st_size / 1024 / 1024))
    # 清理中间产物
    for d in (WORK, TMP):
        shutil.rmtree(d, ignore_errors=True)
    for p in (HERE / "build").glob("*.spec"):
        p.unlink()


if __name__ == "__main__":
    main()

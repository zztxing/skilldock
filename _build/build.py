# -*- coding: utf-8 -*-
"""一键构建：SkillDock.exe（主程序）+ SkillDock-Setup.exe（安装向导）。
版本号从源码根 VERSION.json 读取，产物名自动同步。"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEPS = HERE / "deps"
DIST = HERE / "dist"
WORK = HERE / "work"
TMP = HERE / "tmp"
PAYLOAD = HERE / "payload"
ASSETS = ROOT / "assets"

# 版本号唯一数据源：从源码根 VERSION.json 读取
_ver = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))
VERSION = str(_ver["version"])
VER_TUPLE = tuple(int(x) for x in (VERSION.split(".") + ["0", "0"])[:4])
SETUP_NAME = "SkillDock-Setup-v%s.exe" % VERSION

for d in (DIST, WORK, TMP, PAYLOAD):
    d.mkdir(parents=True, exist_ok=True)

ENV = os.environ.copy()
ENV["PYTHONPATH"] = str(DEPS) + os.pathsep + ENV.get("PYTHONPATH", "")
ENV["TMP"] = ENV["TEMP"] = ENV["TMPDIR"] = str(TMP)

SEP = ";"                      # Windows 版 PyInstaller 的 add-data 分隔符


def add_data(src: str, dst: str) -> list:
    return ["--add-data", src + SEP + dst]


def version_rc(filename: str, desc: str) -> Path:
    p = HERE / ("version_info_%s.txt" % filename)
    p.write_text('''# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(filevers=%s, prodvers=%s, mask=0x3f, flags=0x0,
    OS=0x40004, fileType=0x1, subtype=0x0, date=(0,0)),
  kids=[
    StringFileInfo([StringTable('080404b0', [
      StringStruct('CompanyName', '沐风'),
      StringStruct('FileDescription', '%s'),
      StringStruct('FileVersion', '%s'),
      StringStruct('InternalName', 'SkillDock'),
      StringStruct('LegalCopyright', 'Copyright (C) 2026'),
      StringStruct('OriginalFilename', '%s'),
      StringStruct('ProductName', 'SkillDock'),
      StringStruct('ProductVersion', '%s'),
    ])]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])
  ]
)
''' % (VER_TUPLE, VER_TUPLE, desc, VERSION + ".0", filename, VERSION), encoding="utf-8")
    return p


def run_pyi(args: list, label: str):
    print("\n" + "=" * 72)
    print("  " + label)
    print("=" * 72, flush=True)
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm"] + args
    r = subprocess.run(cmd, cwd=str(ROOT), env=ENV)
    if r.returncode != 0:
        raise SystemExit("构建失败：" + label)


def main():
    icon = str(ASSETS / "SkillDock.ico")
    common = ["--onefile", "--noconsole", "--icon", icon,
              "--distpath", str(DIST), "--workpath", str(WORK), "--specpath", str(HERE)]

    # ---- 1. 主程序 ----
    args = ["--name", "SkillDock",
            "--version-file", str(version_rc("SkillDock.exe", "SkillDock 本地 Skill 控制台")),
            "--add-data", str(ROOT / "static") + SEP + "static",
            "--add-data", str(ROOT / "agents.json") + SEP + ".",
            "--add-data", str(ROOT / "logo.png") + SEP + ".",
            "--add-data", str(ROOT / "logo.ico") + SEP + ".",
            "--add-data", str(ROOT / "VERSION.json") + SEP + ".",
            ] + common + [str(ROOT / "server.py")]
    run_pyi(args, "1/2 构建主程序 SkillDock.exe")

    app_exe = DIST / "SkillDock.exe"
    if not app_exe.exists():
        raise SystemExit("主程序产物缺失")
    shutil.copy2(app_exe, PAYLOAD / "SkillDock.exe")

    # ---- 2. 安装向导（内嵌主程序） ----
    args = ["--name", "SkillDock-Setup",
            "--version-file", str(version_rc(SETUP_NAME, "SkillDock 安装向导")),
            "--add-data", str(HERE / "installer_ui.html") + SEP + ".",
            "--add-data", str(ROOT / "VERSION.json") + SEP + ".",
            "--add-data", str(ROOT / "agents.json") + SEP + ".",
            "--add-data", str(ASSETS) + SEP + "assets",
            "--add-data", str(PAYLOAD) + SEP + "payload",
            ] + common + [str(HERE / "installer.py")]
    run_pyi(args, "2/2 构建安装向导 SkillDock-Setup.exe")

    setup = DIST / "SkillDock-Setup.exe"
    if not setup.exists():
        raise SystemExit("安装向导产物缺失")
    final = DIST / SETUP_NAME
    shutil.copy2(setup, final)

    print("\n" + "=" * 72)
    print("  构建完成")
    print("=" * 72)
    for p in (app_exe, final):
        print("  %-38s %10.2f MB" % (p.name, p.stat().st_size / 1024 / 1024))


if __name__ == "__main__":
    main()

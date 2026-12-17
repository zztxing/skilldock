# -*- coding: utf-8 -*-
"""桌面版一键构建：后端 exe -> Electron 便携版 exe -> Electron 安装版 exe。"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DIST = HERE / "dist"
PKG_FILE = HERE / "package.json"
PKG_BAK = HERE / "package.base.json"

# 版本号唯一数据源：从源码根 VERSION.json 读取，产物名与 package.json 自动同步
VERSION = str(json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))["version"])

NPM = "npx"


def run(cmd: list, cwd: Path, label: str):
    print("\n" + "=" * 70, flush=True)
    print("  " + label, flush=True)
    print("=" * 70, flush=True)
    env = os.environ.copy()
    env.pop("ELECTRON_RUN_AS_NODE", None)
    r = subprocess.run(cmd, cwd=str(cwd), env=env, shell=(os.name == "nt"))
    if r.returncode != 0:
        raise SystemExit("构建失败：" + label)


def sync_frontend():
    """构建前把源码 static/ 同步到 Electron 的 app/ 副本，确保前端改动进入 exe。"""
    src = ROOT / "static"
    dst = HERE / "app"
    for name in ("index.html", "app.js", "i18n.js", "app.css", "favicon.svg"):
        s = src / name
        if s.exists():
            shutil.copy2(s, dst / name)
    # logo / 图标资源一并同步
    assets_src = ROOT / "assets"
    assets_dst = dst / "assets"
    if assets_src.exists():
        assets_dst.mkdir(exist_ok=True)
        for s in assets_src.iterdir():
            if s.is_file():
                shutil.copy2(s, assets_dst / s.name)
    logo = ROOT / "logo.png"
    if logo.exists():
        shutil.copy2(logo, dst / "logo.png")


def main():
    # 0. 保存基础配置（若不存在）
    if not PKG_BAK.exists():
        shutil.copy2(PKG_FILE, PKG_BAK)
    base = json.loads(PKG_BAK.read_text(encoding="utf-8"))
    # 让 Electron 应用版本始终等于统一版本号
    base["version"] = VERSION

    # 0.5 同步前端源码到 Electron app 副本（版本号/特效/样式自动生效）
    sync_frontend()

    # 1. 后端 exe
    run([sys.executable, "-u", "build_backend.py"], HERE, "1/3 构建内嵌后端 skilldock-server.exe")

    DIST.mkdir(exist_ok=True)
    for p in DIST.glob("*.exe"):
        p.unlink()
    for p in DIST.glob("*.blockmap"):
        p.unlink()

    # 2. 便携版（单文件，双击即用）
    cfg = json.loads(json.dumps(base))
    cfg["build"]["win"]["target"] = [{"target": "portable", "arch": ["x64"]}]
    cfg["build"]["win"]["artifactName"] = "SkillDock-${version}-便携版.${ext}"
    PKG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    run([NPM, "--no-install", "electron-builder", "--win", "--x64"], HERE, "2/3 构建便携版单 exe")

    portable = DIST / ("SkillDock-%s-便携版.exe" % VERSION)
    if not portable.exists():
        raise SystemExit("便携版产物缺失")
    # 暂存，避免被安装版覆盖
    staged = HERE / "build" / "portable_staged.exe"
    staged.parent.mkdir(exist_ok=True)
    shutil.copy2(portable, staged)

    # 3. 安装版（NSIS 向导）
    installer_name = "SkillDock-%s-安装版.exe" % VERSION
    cfg = json.loads(json.dumps(base))
    cfg["build"]["win"]["target"] = [{"target": "nsis", "arch": ["x64"]}]
    cfg["build"]["win"]["artifactName"] = "SkillDock-${version}-安装版.${ext}"
    PKG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    for p in DIST.glob("*.exe"):
        p.unlink()
    run([NPM, "--no-install", "electron-builder", "--win", "--x64"], HERE, "3/3 构建安装版 exe")

    installer = DIST / installer_name
    if not installer.exists():
        raise SystemExit("安装版产物缺失")
    staged_installer = HERE / "build" / "installer_staged.exe"
    shutil.copy2(installer, staged_installer)

    # 恢复两个产物（安装版构建会清 dist），并恢复配置
    for p in DIST.glob("*.exe"):
        p.unlink()
    shutil.copy2(staged, DIST / ("SkillDock-%s-便携版.exe" % VERSION))
    shutil.copy2(staged_installer, DIST / installer_name)
    staged.unlink()
    staged_installer.unlink()
    PKG_FILE.write_text(json.dumps(base, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n" + "=" * 70)
    print("  构建完成")
    print("=" * 70)
    for p in sorted(DIST.glob("*.exe")):
        print("  %-40s %8.2f MB" % (p.name, p.stat().st_size / 1024 / 1024))


if __name__ == "__main__":
    main()

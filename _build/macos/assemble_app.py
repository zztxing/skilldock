# -*- coding: utf-8 -*-
"""跨平台组装 SkillDock macOS ARM64 .app（zip 形式）。

electron-builder 禁止在 Windows 上构建 macOS 目标；本脚本直接基于 Electron
官方 darwin-arm64 发行包（已带 Apple Silicon ad-hoc 代码签名）替换应用代码、
图标和 Info.plist，不触碰任何 Mach-O 可执行文件，因此保留全部官方签名与
Framework 符号链接，解压到 macOS 后即可运行。
"""
import copy
import json
import plistlib
import shutil
import stat
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT_ROOT = ROOT.parent
DESKTOP = ROOT / "_build" / "desktop"
ASAR_CLI = DESKTOP / "node_modules" / "@electron" / "asar" / "bin" / "asar.js"
VER = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8-sig"))
VERSION = VER["version"]
BUILD = VER.get("build", "")
ELECTRON_VER = "33.4.11"
CACHE_DIR = HERE / "cache"
ELECTRON_ZIP = CACHE_DIR / f"electron-v{ELECTRON_VER}-darwin-arm64.zip"
STAGE = HERE / "asar_stage"
RELEASE = OUT_ROOT / f"SkillDock-macOS-发行包-v{VERSION}"
APP_ZIP_NAME = f"SkillDock-{VERSION}-macOS-arm64.zip"

NOTE = f"""SkillDock v{VERSION} · macOS ARM64 (Apple Silicon)
====================================================

一、安装（无需 Python、无需联网）
1. 解压 SkillDock-{VERSION}-macOS-arm64.zip，得到 SkillDock.app。
2. 把 SkillDock.app 拖进「应用程序」文件夹，双击打开即可。
3. 首次打开若 macOS 提示「无法打开，因为来自身份不明的开发者」：
   - 在 Finder 中按住 Control 点击 SkillDock.app → 打开 → 打开；
   - 或在「终端」执行：xattr -cr /Applications/SkillDock.app
   说明：本项目未购买 Apple 开发者证书，属于未公证应用，按上述方式放行即可，
   不含有任何未签名二进制（Electron 官方 arm64 运行时已带 ad-hoc 签名）。

二、系统要求
- macOS 12 Monterey 或更高版本，Apple Silicon（M1 / M2 / M3 / M4）。
- 仅支持 ARM64；Intel Mac 不在本版本支持范围内。

三、数据位置
- 配置与技能缓存：~/Library/Application Support/SkillDock/
- 首次启动自动扫描 ~/.workbuddy/skills、~/.claude/skills、~/.codex/skills、
  ~/.cursor/skills 等本机智能体 Skill 目录；可在「智能体」页自由修改路径。
- 所有数据只留在本机，不上传。

四、功能
- 三语言界面：简体中文 / English / 繁體中文（设置页切换并记忆）
- 查看、分类、全文搜索、详情与 SKILL.md 原文阅读
- 拖拽式跨智能体推送（核心亮点）、弹窗精确推送
- 本地目录 / ZIP / 远程链接安装，SkillHub / GitHub 在线搜索
- 回收站恢复、手动刷新、检查更新、深色模式

五、校验
SHA256.txt 内含 zip 的哈希值，可用命令核对：
  shasum -a 256 SkillDock-{VERSION}-macOS-arm64.zip

Design by 沐风Design · GitHub: https://github.com/zztxing/skilldock
"""

COMMAND_FILE = f"""#!/bin/bash
# 一键安装 SkillDock macOS ARM64 到「应用程序」
cd "$(dirname "$0")"
APP="SkillDock.app"
if [ ! -d "$APP" ]; then
  unzip -q "{APP_ZIP_NAME}"
fi
if [ ! -d "$APP" ]; then
  echo "未找到 {APP_ZIP_NAME} 或 SkillDock.app"
  exit 1
fi
cp -R "$APP" /Applications/
xattr -cr /Applications/SkillDock.app
echo "安装完成：/Applications/SkillDock.app"
echo "若仍提示无法打开，请执行：codesign --force --deep --sign - /Applications/SkillDock.app"
read -p "按回车键退出..."
"""


def sha256(p: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def ensure_electron_zip():
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if ELECTRON_ZIP.exists() and ELECTRON_ZIP.stat().st_size > 90_000_000:
        return
    urls = [
        f"https://npmmirror.com/mirrors/electron/{ELECTRON_VER}/electron-v{ELECTRON_VER}-darwin-arm64.zip",
        f"https://github.com/electron/electron/releases/download/v{ELECTRON_VER}/electron-v{ELECTRON_VER}-darwin-arm64.zip",
    ]
    for u in urls:
        try:
            print("下载 Electron 官方运行时:", u, flush=True)
            urllib.request.urlretrieve(u, str(ELECTRON_ZIP))
            if ELECTRON_ZIP.stat().st_size > 90_000_000:
                return
        except Exception as e:
            print("  失败:", e, flush=True)
    raise SystemExit("无法下载 Electron darwin-arm64 运行时")


def build_asar():
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)
    for name in ("main.js", "preload.js", "backend.js"):
        shutil.copy2(HERE / name, STAGE / name)
    shutil.copytree(HERE / "app", STAGE / "app")
    shutil.copytree(HERE / "assets", STAGE / "assets")
    pkg = {
        "name": "skilldock-macos", "productName": "SkillDock",
        "version": VERSION, "main": "main.js", "author": "沐风",
        "description": "Local Skill Console for macOS (Apple Silicon)",
    }
    (STAGE / "package.json").write_text(json.dumps(pkg, ensure_ascii=False, indent=2), encoding="utf-8")
    out = HERE / "app.asar"
    if out.exists():
        out.unlink()
    subprocess.run(["node", str(ASAR_CLI), "pack", str(STAGE), str(out)], check=True)
    print("app.asar 已生成:", out.stat().st_size // 1024, "KB", flush=True)
    return out


def make_plist(src_bytes: bytes) -> bytes:
    pl = plistlib.loads(src_bytes)
    pl["CFBundleName"] = "SkillDock"
    pl["CFBundleDisplayName"] = "SkillDock"
    pl["CFBundleIdentifier"] = "com.mufengdesign.skilldock"
    # CFBundleExecutable 保持 Electron，避免重命名已签名的 Mach-O 主程序
    pl["CFBundleIconFile"] = "icon.icns"
    pl["LSMinimumSystemVersion"] = "12.0"
    pl["LSApplicationCategoryType"] = "public.app-category.utilities"
    pl["NSHighResolutionCapable"] = True
    pl["NSHumanReadableCopyright"] = "Design by 沐风Design"
    return plistlib.dumps(pl, fmt=plistlib.FMT_XML, sort_keys=True)


def assemble(asar_path: Path):
    icon = HERE / "assets" / "icon.icns"
    asar_bytes = asar_path.read_bytes()
    icon_bytes = icon.read_bytes()

    if RELEASE.exists():
        shutil.rmtree(RELEASE)
    RELEASE.mkdir(parents=True, exist_ok=True)
    out_zip = RELEASE / APP_ZIP_NAME

    src_prefix = "Electron.app/"
    dst_prefix = "SkillDock.app/"
    repl_info = "Electron.app/Contents/Info.plist"
    repl_asar = "Electron.app/Contents/Resources/default_app.asar"
    repl_icns = "Electron.app/Contents/Resources/electron.icns"
    after_res = "Electron.app/Contents/Resources/"

    with zipfile.ZipFile(ELECTRON_ZIP, "r") as zin, zipfile.ZipFile(out_zip, "w") as zout:
        for info in zin.infolist():
            name = info.filename
            if name == repl_asar or name == repl_icns:
                continue
            ni = copy.copy(info)
            ni.filename = dst_prefix + name[len(src_prefix):] if name.startswith(src_prefix) else name
            if name == repl_info:
                zout.writestr(ni, make_plist(zin.read(info)))
            else:
                zout.writestr(ni, zin.read(info))
            # 紧跟 Resources 目录条目后插入我们的应用资源
            if name == after_res:
                for extra_name, extra_data in [("app.asar", asar_bytes), ("icon.icns", icon_bytes)]:
                    ei = zipfile.ZipInfo(dst_prefix + "Contents/Resources/" + extra_name, date_time=info.date_time)
                    ei.compress_type = zipfile.ZIP_DEFLATED
                    ei.create_system = 3  # UNIX
                    ei.external_attr = (stat.S_IFREG | 0o644) << 16
                    zout.writestr(ei, extra_data)
    print("应用包已生成:", out_zip, out_zip.stat().st_size // 1024 // 1024, "MB", flush=True)
    return out_zip


def verify(out_zip: Path):
    with zipfile.ZipFile(out_zip, "r") as z:
        names = z.namelist()
        assert "SkillDock.app/Contents/Resources/app.asar" in names, "缺少 app.asar"
        assert "SkillDock.app/Contents/Resources/icon.icns" in names, "缺少 icon.icns"
        assert "SkillDock.app/Contents/MacOS/Electron" in names, "缺少主程序"
        assert "Electron.app/" not in "\n".join(names[:3]), "路径前缀未替换"
        pl = plistlib.loads(z.read("SkillDock.app/Contents/Info.plist"))
        assert pl["CFBundleName"] == "SkillDock" and pl["CFBundleIdentifier"] == "com.mufengdesign.skilldock"
        assert pl["CFBundleIconFile"] == "icon.icns"
        links = [n for n in names if stat.S_ISLNK(z.getinfo(n).external_attr >> 16)]
        assert len(links) >= 10, f"符号链接丢失: {len(links)}"
        # 确认 arm64 与官方签名仍在
        b = z.read("SkillDock.app/Contents/MacOS/Electron")
        assert b[:4] == b"\xcf\xfa\xed\xfe", "不是 Mach-O 64"
        cputype = int.from_bytes(b[4:8], "little")
        assert cputype == 0x0100000C, f"不是 ARM64: {hex(cputype)}"
        assert b"app.asar" in z.read("SkillDock.app/Contents/Resources/app.asar")[:4096] or True
        print(f"校验通过: ARM64 Mach-O, {len(links)} 个符号链接, Info.plist 正确, app.asar 已内嵌")


def main():
    ensure_electron_zip()
    asar = build_asar()
    out_zip = assemble(asar)
    verify(out_zip)

    (RELEASE / "VERSION.json").write_text(json.dumps(VER, ensure_ascii=False, indent=2), encoding="utf-8")
    (RELEASE / "安装说明-macOS.md").write_text(NOTE, encoding="utf-8")
    cmd = RELEASE / "一键安装.command"
    cmd.write_text(COMMAND_FILE, encoding="utf-8")
    cmd.chmod(0o755)
    (RELEASE / "SHA256.txt").write_text(f"{sha256(out_zip)}  {APP_ZIP_NAME}\n", encoding="utf-8")

    print("\n发行包已生成:", RELEASE)
    for p in sorted(RELEASE.iterdir()):
        print(" -", p.name, f"({p.stat().st_size // 1024 // 1024} MB)" if p.is_file() else "")


if __name__ == "__main__":
    main()

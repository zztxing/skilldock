# -*- coding: utf-8 -*-
"""组装桌面版发行包：单 exe + 安装器 + 版本号 + Logo + 说明。"""
from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DIST = HERE / "dist"
ASSETS = ROOT / "assets"
# 版本号唯一数据源：从源码根 VERSION.json 读取，发行包名/文件名自动同步
_ver = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))
VERSION = str(_ver["version"])
BUILD = str(_ver.get("build") or date.today().isoformat())
OUT = ROOT.parent / ("SkillDock-桌面版-发行包-v%s" % VERSION)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_text(p: Path, text: str, crlf: bool = False):
    p.parent.mkdir(parents=True, exist_ok=True)
    data = text.replace("\n", "\r\n") if crlf else text
    p.write_text(data, encoding="utf-8", newline="" if crlf else None)


def find_exe(pattern: str) -> Path | None:
    hits = sorted(DIST.glob(pattern), key=lambda p: p.stat().st_mtime, reverse=True)
    return hits[0] if hits else None


def main():
    if OUT.exists():
        shutil.rmtree(OUT, ignore_errors=True)
    for d in (OUT, OUT / "assets", OUT / "下载目录"):
        d.mkdir(parents=True, exist_ok=True)

    exes = [p for p in DIST.glob("*.exe") if not p.name.startswith("__")]
    portable = next((p for p in exes if "便携" in p.name or "portable" in p.name.lower()), None)
    installer = next((p for p in exes if "安装" in p.name), None)
    if not portable:
        portable = next((p for p in exes if p != installer), None)

    copied = {}
    if portable:
        dst = OUT / ("SkillDock-桌面版-v%s-便携版.exe" % VERSION)
        shutil.copy2(portable, dst)
        copied["portable"] = dst
    if installer:
        dst = OUT / ("SkillDock-桌面版-v%s-安装版.exe" % VERSION)
        shutil.copy2(installer, dst)
        copied["installer"] = dst
    if not copied:
        raise SystemExit("未找到打包产物，请检查 dist 目录: " + str(list(exes)))

    # Logo
    for name in ("SkillDock.ico", "SkillDock.png", "SkillDock.svg"):
        src = ASSETS / name
        if src.exists():
            shutil.copy2(src, OUT / "assets" / name)

    # 版本号
    ver = {
        "name": "SkillDock", "version": VERSION, "build": BUILD,
        "product": "本地 Skill 控制台 · 桌面版", "publisher": "沐风",
        "runtime": "Electron 33 + Python 3.13 内嵌服务",
        "edition": "desktop",
    }
    write_text(OUT / "VERSION.json", json.dumps(ver, ensure_ascii=False, indent=2))
    write_text(OUT / "VERSION.txt", "SkillDock 桌面版 %s (build %s)\n" % (VERSION, BUILD))

    # 下载目录占位说明
    write_text(OUT / "下载目录" / "说明.txt",
               "本目录是 SkillDock 从网络下载的技能包默认存放位置。\n"
               "软件安装/首次运行后，可在「设置 → 桌面软件设置 → 下载目录」中更改为任意路径。\n"
               "便携版运行时会在 exe 同目录创建 downloads 文件夹作为下载目录。\n")

    # 说明文档
    write_text(OUT / "安装说明.md", f"""# SkillDock 桌面版 v{VERSION}

**真正的 Windows 桌面软件** —— 双击 exe 直接打开原生窗口，不经过浏览器、没有地址栏。

## 文件说明

| 文件 | 用途 |
|---|---|
| `SkillDock-桌面版-v{VERSION}-便携版.exe` | **免安装单文件**，双击即用，可直接发给朋友 |
| `SkillDock-桌面版-v{VERSION}-安装版.exe` | 图形化安装向导，可自选安装目录、创建快捷方式与卸载项 |
| `VERSION.json` / `VERSION.txt` | 版本号与构建信息 |
| `assets/` | Logo 图标源件（ico / png / svg） |
| `下载目录/` | 默认下载位置说明，实际下载目录可在软件设置中更改 |

## 快速开始

### 便携版（推荐直接发给朋友）
把 `SkillDock-桌面版-v{VERSION}-便携版.exe` 单独复制到任意目录，双击即可运行。
- **安装目录**：exe 所在目录（数据、配置、下载包都写在这里）
- **下载目录**：exe 同目录的 `downloads\\`（可在设置里改）
- 不需要 Python、不需要联网、不需要浏览器

### 安装版
双击安装向导，按提示选择安装目录，完成后从桌面快捷方式启动。
- 支持「设置 → 应用 → 卸载」，卸载不会删除下载目录与数据

## 内置设置功能

打开软件 → 左侧「设置」→「桌面软件设置」，可配置：

| 开关 | 说明 |
|---|---|
| 开机自动启动 | 登录 Windows 后自动运行 |
| 关闭时缩到托盘 | 点关闭按钮隐藏到系统托盘，而非退出 |
| 启动时最小化 | 启动后直接缩到托盘 |
| 启动自动扫描 | 打开软件时重新扫描全部技能 |
| 界面动效 | 开启/关闭入场、悬停、切换动画 |
| 启动时检查更新 | 联网核对新版本 |

同时可查看/更改**安装目录**、**下载目录**，以及**重启/退出软件**。所有设置自动保存。

## 退出方式

- 软件内「设置 → 桌面软件设置 → 退出软件」
- 系统托盘图标右键 → 退出
- 直接关闭窗口（若开启「缩到托盘」则先隐藏，再右键退出）

## 安全说明

- 本地服务只监听 `127.0.0.1` 随机端口，不对外暴露
- 删除技能一律移入可恢复的回收站
- 所有数据留在本机，不上传

---
生成日期：{BUILD}
""")

    # 哈希
    lines = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name != "SHA256.txt":
            rel = p.relative_to(OUT).as_posix()
            lines.append("%s  %s" % (sha256(p), rel))
    write_text(OUT / "SHA256.txt", "\n".join(lines) + "\n")

    print("发行包完成:", OUT)
    for k, p in copied.items():
        print("  %-10s %8.2f MB  %s" % (k, p.stat().st_size / 1024 / 1024, p.name))
    print("  文件总数:", len([p for p in OUT.rglob("*") if p.is_file()]))


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""组装可分发的 SkillDock 发行文件包。"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = HERE / "dist"
ASSETS = ROOT / "assets"
# 版本号唯一数据源：从源码根 VERSION.json 读取
_ver = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))
VERSION = str(_ver["version"])
BUILD = str(_ver.get("build") or "")
OUT = ROOT.parent / ("SkillDock-发行包-v%s" % VERSION)

APP_EXE = DIST / "SkillDock.exe"
SETUP_EXE = DIST / ("SkillDock-Setup-v%s.exe" % VERSION)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_text(p: Path, text: str, crlf=False):
    p.parent.mkdir(parents=True, exist_ok=True)
    # crlf=True 时调用方已经写好 \r\n，禁止再做换行转换
    p.write_text(text, encoding="utf-8", newline="" if crlf else None)


def tree(p: Path, prefix="", maxdepth=3):
    lines = []
    try:
        entries = sorted(p.iterdir(), key=lambda x: (x.is_file(), x.name))
    except OSError:
        return lines
    for i, e in enumerate(entries):
        last = i == len(entries) - 1
        branch = "└─ " if last else "├─ "
        size = ("  %.1f MB" % (e.stat().st_size / 1024 / 1024)) if e.is_file() and e.stat().st_size > 1 << 20 else ""
        lines.append(prefix + branch + e.name + size)
        if e.is_dir() and maxdepth > 1 and not prefix.count("│") >= 3:
            lines += tree(e, prefix + ("   " if last else "│  "), maxdepth - 1)
    return lines


def main():
    if not APP_EXE.exists() or not SETUP_EXE.exists():
        raise SystemExit("缺少构建产物，请先运行 _build/build.py")
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    portable = OUT / "便携版"
    (portable / "downloads").mkdir(parents=True)
    (portable / "data" / "backup").mkdir(parents=True)
    (portable / "data" / "cache").mkdir(parents=True)

    # 根：安装程序 + 版本号 + 校验
    shutil.copy2(SETUP_EXE, OUT / SETUP_EXE.name)
    shutil.copy2(ROOT / "VERSION.json", OUT / "VERSION.json")
    shutil.copy2(ROOT / "VERSION.txt", OUT / "VERSION.txt")

    # logo 资源
    for name in ("SkillDock.ico", "SkillDock.png", "SkillDock.svg", "VERSION.json"):
        shutil.copy2(ASSETS / name, OUT / "assets" / name)

    # 便携版 = 完整的「安装目录」实体
    shutil.copy2(APP_EXE, portable / "SkillDock.exe")
    shutil.copy2(ROOT / "agents.json", portable / "agents.json")
    shutil.copy2(ROOT / "logo.ico", portable / "logo.ico")
    shutil.copy2(ROOT / "logo.png", portable / "logo.png")
    shutil.copy2(ASSETS / "SkillDock.svg", portable / "SkillDock.svg")
    v = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))
    v.update({"edition": "便携版（免安装）", "installDir": ".", "downloadDir": "downloads"})
    (portable / "VERSION.json").write_text(json.dumps(v, ensure_ascii=False, indent=2), encoding="utf-8")
    (portable / "VERSION.txt").write_text("SkillDock %s (build %s) Portable\n" % (VERSION, BUILD), encoding="utf-8")
    # 相对路径，换电脑后依然有效
    (portable / "data" / "settings.json").write_text(json.dumps(
        {"theme": "light", "defaultAgent": "workbuddy", "downloadDir": "downloads"},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (portable / "data" / "activity.json").write_text("[]", encoding="utf-8")
    (portable / "data" / "backup.json").write_text("[]", encoding="utf-8")

    write_text(portable / "启动 SkillDock.cmd", '@echo off\r\nstart "" "%~dp0SkillDock.exe"\r\n', crlf=True)
    write_text(portable / "退出 SkillDock.cmd", '@echo off\r\n"%~dp0SkillDock.exe" --stop\r\n', crlf=True)

    write_text(portable / "downloads" / "说明.txt",
               "这是 SkillDock 的下载目录。\n"
               "从「发现」页安装的技能包（ZIP 原包）会自动留存在这里，方便离线复用或转发。\n"
               "下载的临时解压文件不会放这里，它们在 data/cache 中。\n"
               "可以在软件「设置 → 安装信息」中把下载目录改到任意位置。\n")
    write_text(portable / "使用说明.txt",
               "SkillDock " + VERSION + " 便携版\n"
               "========================\n\n"
               "· 双击「启动 SkillDock.cmd」或直接双击 SkillDock.exe 即可运行，无需安装、无需 Python。\n"
               "· 程序会自动打开浏览器访问 http://127.0.0.1:8765/ 。\n"
               "· 首次运行会在本目录创建 data/（日志、备份、缓存）与 downloads/（下载包）。\n"
               "· 整个「便携版」文件夹就是一个完整的安装目录，可以整体复制到 U 盘或别的电脑。\n"
               "· 退出：软件「设置 → 安装信息 → 退出本地服务」，或双击「退出 SkillDock.cmd」。\n"
               "· agents.json 可编辑，用于配置各智能体的 Skill 目录。\n"
               "· VERSION.json 记录版本号、安装目录、下载目录；logo.ico / logo.png 是品牌图标。\n")

    # SHA256
    checks = [OUT / SETUP_EXE.name, portable / "SkillDock.exe",
              OUT / "VERSION.json", OUT / "assets" / "SkillDock.ico"]
    write_text(OUT / "SHA256.txt",
               ("SkillDock %s 发行包校验（SHA-256）\n" % VERSION) + "=" * 46 + "\n" +
               "".join("%s  %s\n" % (sha256(p), p.relative_to(OUT)) for p in checks))

    readme = """# SkillDock 1.0.0 · 发行文件包

一个能统一查看、管理、推送本机各智能体 Skill 的本地控制台。
**Windows 10 / 11（64 位）可直接运行，不需要安装 Python，不需要联网。**

---

## 发给朋友，发哪个？

- **只发一个文件也行**：`SkillDock-Setup-v1.0.0.exe`（安装向导，主程序、Logo、版本号、配置全部内嵌）。
  朋友双击 → 图形化向导 → 选目录 → 安装完成自动打开软件。
- **想让他看到完整目录结构**：把整个 `SkillDock-发行包-v1.0.0` 文件夹压缩成 ZIP 一起发。

---

## 文件包里有什么（你要求的四项）

| # | 项目 | 位置 |
|---|---|---|
| 1 | **安装目录** | 安装向导创建的目录（默认 `%LOCALAPPDATA%\\SkillDock`，可改）；文件包里的 `便携版\\` 就是一份现成的、免安装的完整安装目录 |
| 2 | **下载目录** | 安装目录下的 `downloads\\`（可在向导里改）；便携版里是 `便携版\\downloads\\`。从网络安装的技能包 ZIP 会自动留存到这里 |
| 3 | **版本号** | 根目录 `VERSION.json` / `VERSION.txt`，安装目录内也各有一份；exe 右键「属性 → 详细信息」里写了 1.0.0.0；软件「设置 → 安装信息」实时显示 |
| 4 | **Logo 图标** | `assets\\SkillDock.ico / .png / .svg`，安装目录内是 `logo.ico / logo.png`；它同时是 exe 图标、快捷方式图标和网页 favicon |

```
SkillDock-发行包-v1.0.0/
├─ SkillDock-Setup-v1.0.0.exe   ← 安装程序（可单独发送）
├─ VERSION.json / VERSION.txt   ← 版本号
├─ 安装说明.md                   ← 本文件
├─ SHA256.txt                    ← 完整性校验
├─ assets/                       ← Logo 源文件 ICO / PNG / SVG
└─ 便携版/                       ← 完整「安装目录」实体（免安装）
   ├─ SkillDock.exe
   ├─ VERSION.json / VERSION.txt
   ├─ logo.ico / logo.png / SkillDock.svg
   ├─ agents.json                 ← 可编辑的智能体适配器配置
   ├─ 启动 / 退出 SkillDock.cmd
   ├─ downloads/                  ← 「下载目录」实体
   └─ data/                       ← 日志、回收站、缓存
```

---

## 安装后目录

```
<你选的安装目录>\\
├─ SkillDock.exe          主程序（双击启动）
├─ VERSION.json           版本号 + 安装目录 + 下载目录
├─ VERSION.txt
├─ logo.ico / logo.png / SkillDock.svg
├─ agents.json            可编辑配置（升级安装会保留）
├─ downloads\\             下载目录
├─ data\\                  运行数据、回收站
└─ 卸载 SkillDock.cmd     卸载入口
```

同时会创建：桌面快捷方式、开始菜单 `SkillDock` 文件夹（含主程序、下载目录、卸载）、
以及「设置 → 应用」里的卸载条目。

> 建议把安装目录设在普通用户目录或数据盘（例如 `K:\\SkillDock`），
> 不要放在 `C:\\Program Files`，以免写配置时受权限限制。

---

## 使用与退出

- 启动：双击桌面图标 / `SkillDock.exe`，自动打开 `http://127.0.0.1:8765/`。
- 如果 8765 被占用，会自动顺延到 8766、8767…，浏览器地址会跟着变。
- 退出：软件里「设置 → 安装信息 → 退出本地服务」，或安装目录里的 `退出 SkillDock.cmd` / `SkillDock.exe --stop`。
  （exe 没有黑色控制台窗口，所以用这个入口关闭后台服务。）
- 卸载：开始菜单里的「卸载 SkillDock」，或双击安装目录里的 `卸载 SkillDock.cmd`。
  **卸载会保留 `downloads\\` 和 `data\\`**，不会删你下载的技能包和回收站内容。

---

## 功能速览

- **查看**：扫描各智能体 Skill 目录，解析 `SKILL.md`，自动分 10 类，支持搜索 / 筛选 / 排序 / 合并同名副本。
- **管理**：推送到别的智能体（支持拖拽）、删除进回收站可恢复、从文件夹 / ZIP / 链接安装、适配器路径可改、缺失目录一键创建。
- **查找**：SkillHub / GitHub 双源搜索，一键下载安装，原始 ZIP 留存在下载目录；断网自动降级到内置精选。

## 安全

服务只监听 `127.0.0.1`；删除一律可恢复；ZIP 解压校验路径遍历；写操作限制在已配置目录内；不上传任何本机数据。

## 校验

`SHA256.txt` 里是安装程序、主程序、版本号文件和 ICO 的哈希，转发前可核对是否被篡改。
"""
    # 说明文档中的版本号统一替换为权威版本（避免硬编码 1.0.0 残留）
    readme = (readme.replace("v1.0.0", "v" + VERSION)
                    .replace("SkillDock 1.0.0", "SkillDock " + VERSION)
                    .replace("写了 1.0.0.0", "写了 " + VERSION + ".0"))
    write_text(OUT / "安装说明.md", readme)

    print("发行包已生成：", OUT)
    print()
    for line in tree(OUT):
        print(line)
    total = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file())
    print("\n合计 %.2f MB / %d 个文件" % (total / 1024 / 1024,
                                        sum(1 for p in OUT.rglob("*") if p.is_file())))


if __name__ == "__main__":
    main()

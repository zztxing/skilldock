# -*- coding: utf-8 -*-
"""SkillDock 版本号递增工具（统一发版入口）。

每次修改代码准备发布时运行一次，自动把版本号写进所有权威文件，
其余构建脚本/前端/exe 属性/发行包名都会从 VERSION.json 自动同步。

用法（在 SkillDock 根目录或任意目录运行均可）：
    python _build/bump_version.py            # 补丁号 +1：2.0.0 -> 2.0.1（默认）
    python _build/bump_version.py patch      # 同上
    python _build/bump_version.py minor      # 次版本 +1：2.0.1 -> 2.1.0
    python _build/bump_version.py major      # 主版本 +1：2.0.1 -> 3.0.0
    python _build/bump_version.py 2.3.4      # 直接指定版本号

可选：BUILD_DATE=2026-12-14 环境变量可覆盖构建日期（默认今天）。
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VER_JSON = ROOT / "VERSION.json"
VER_TXT = ROOT / "VERSION.txt"
ASSET_VER = ROOT / "assets" / "VERSION.json"

VER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")


def parse(v: str) -> tuple[int, int, int]:
    m = VER_RE.match(str(v).strip())
    if not m:
        raise SystemExit(f"无法解析版本号：{v!r}（应为 X.Y.Z）")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def main() -> None:
    data = json.loads(VER_JSON.read_text(encoding="utf-8"))
    old = str(data["version"])
    arg = sys.argv[1].strip() if len(sys.argv) > 1 else "patch"
    build = os.environ.get("BUILD_DATE") or date.today().isoformat()

    if VER_RE.match(arg):
        new = arg
    else:
        a, b, c = parse(old)
        if arg in ("patch", "p"):
            c += 1
        elif arg in ("minor", "m"):
            b, c = b + 1, 0
        elif arg in ("major", "M"):
            a, b, c = a + 1, 0, 0
        else:
            raise SystemExit(f"未知参数：{arg!r}（用 patch/minor/major 或直接写 X.Y.Z）")
        new = f"{a}.{b}.{c}"

    # 主 VERSION.json：只改版本与日期，保留 installDir/downloadDir 等用户字段
    data["version"] = new
    data["build"] = build
    VER_JSON.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # VERSION.txt
    VER_TXT.write_text(f"SkillDock {new} (build {build})\n", encoding="utf-8")

    # assets/VERSION.json：同结构但不含用户目录字段，按主文件同步
    asset = json.loads(ASSET_VER.read_text(encoding="utf-8")) if ASSET_VER.exists() else {}
    asset.update({"name": data.get("name", "SkillDock"), "version": new, "build": build,
                  "product": data.get("product", "本地 Skill 控制台"),
                  "publisher": data.get("publisher", "沐风"),
                  "runtime": data.get("runtime", "Python 3.13 / 标准库")})
    ASSET_VER.write_text(json.dumps(asset, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"版本已递增：{old} -> {new} (build {build})")


if __name__ == "__main__":
    main()

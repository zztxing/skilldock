# -*- coding: utf-8 -*-
"""按用途生成两类图标：

1) 软件内置（应用内界面展示 / 网页 favicon）—— 透明底 S 图标
   assets/SkillDock.png, assets/SkillDock.svg, logo.png, static/favicon.svg,
   desktop/app/assets/logo.png, desktop/app/favicon.svg

2) 软件本身（exe 文件图标 / 窗口 / 快捷方式 / 安装器）—— 白底 macOS 圆角矩形
   assets/SkillDock.ico, logo.ico, desktop/app/assets/logo.ico

源图：
  K:/Codex/02批量处理图片/SkillDock-Icons/SkillDock-S-Transparent.png
  K:/Codex/02批量处理图片/SkillDock-Icons/SkillDock-S-White.png

只替换图标资源，不改动 VERSION.json / version_info.txt / 任何版本号。
"""
from __future__ import annotations

import base64
import math
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "deps"))

from PIL import Image, ImageDraw  # noqa: E402

SOURCE_DIR = Path(r"K:\Codex\02批量处理图片\SkillDock-Icons")
SRC_ALPHA = SOURCE_DIR / "SkillDock-S-Transparent.png"
SRC_WHITE = SOURCE_DIR / "SkillDock-S-White.png"

ASSETS = ROOT / "assets"
DESKTOP_APP = ROOT / "_build" / "desktop" / "app"
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def squircle_mask(size: int, power: float = 4.3) -> Image.Image:
    """连续曲率的超椭圆（squircle）蒙版，模拟 macOS 圆角矩形图标外形。"""
    ss = 4                      # 超采样，边缘更平滑
    n = size * ss
    cx = cy = n / 2
    a = b = n / 2
    steps = 2400
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        ct, st = math.cos(t), math.sin(t)
        x = cx + a * math.copysign(abs(ct) ** (2 / power), ct)
        y = cy + b * math.copysign(abs(st) ** (2 / power), st)
        pts.append((x, y))
    m = Image.new("L", (n, n), 0)
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return m.resize((size, size), Image.LANCZOS)


def build_svg(png_path: Path) -> str:
    """把透明 PNG 以 base64 内嵌进 SVG，离线可用、任意缩放清晰。"""
    b64 = base64.b64encode(png_path.read_bytes()).decode("ascii")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'viewBox="0 0 1024 1024" width="1024" height="1024">'
        f'<image width="1024" height="1024" href="data:image/png;base64,{b64}" '
        f'xlink:href="data:image/png;base64,{b64}"/>'
        "</svg>\n"
    )


def main():
    if not SRC_ALPHA.exists() or not SRC_WHITE.exists():
        raise SystemExit("找不到源图: " + str(SOURCE_DIR))

    alpha = Image.open(SRC_ALPHA).convert("RGBA")
    white = Image.open(SRC_WHITE).convert("RGBA")
    if alpha.size != (1024, 1024):
        alpha = alpha.resize((1024, 1024), Image.LANCZOS)
    if white.size != (1024, 1024):
        white = white.resize((1024, 1024), Image.LANCZOS)

    ASSETS.mkdir(exist_ok=True)

    # ---------- 1) 软件内置：透明底 ----------
    png256 = alpha.resize((256, 256), Image.LANCZOS)
    png256.save(ASSETS / "SkillDock.png", format="PNG", optimize=True)
    svg = build_svg(ASSETS / "SkillDock.png")
    (ASSETS / "SkillDock.svg").write_text(svg, encoding="utf-8")

    shutil.copy2(ASSETS / "SkillDock.png", ROOT / "logo.png")
    (ROOT / "static" / "favicon.svg").write_text(svg, encoding="utf-8")

    (DESKTOP_APP / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ASSETS / "SkillDock.png", DESKTOP_APP / "assets" / "logo.png")
    (DESKTOP_APP / "favicon.svg").write_text(svg, encoding="utf-8")

    # ---------- 2) 软件本身：白底 macOS 圆角矩形 ----------
    mac = white.copy()
    mac.putalpha(squircle_mask(1024, power=4.3))
    mac.save(ASSETS / "SkillDock.ico", format="ICO", sizes=ICO_SIZES)

    shutil.copy2(ASSETS / "SkillDock.ico", ROOT / "logo.ico")
    shutil.copy2(ASSETS / "SkillDock.ico", DESKTOP_APP / "assets" / "logo.ico")

    # ---------- 3) 保留用户原图副本，便于日后复用 ----------
    shutil.copy2(SRC_ALPHA, ASSETS / "SkillDock-S-Transparent-source.png")
    shutil.copy2(SRC_WHITE, ASSETS / "SkillDock-S-White-source.png")

    # ---------- 4) 预览（仅供人工核对，不属于交付资源）----------
    preview_root = Path(r"C:\Users\wind\AppData\Local\Temp\sd_icon_preview")
    preview_root.mkdir(parents=True, exist_ok=True)
    mac.resize((512, 512), Image.LANCZOS).convert("RGBA").save(preview_root / "mac_white_512.png")
    alpha.resize((512, 512), Image.LANCZOS).save(preview_root / "alpha_512.png")
    # 放大的小尺寸图标，检查 32px 下是否清晰
    ico = Image.open(ASSETS / "SkillDock.ico")
    small = ico.ico.getimage(6) if hasattr(ico.ico, "getimage") else ico
    mac.resize((256, 256), Image.LANCZOS).save(preview_root / "mac_white_256.png")

    print("图标资源已按用途生成：")
    print("【软件内置 · 透明底】")
    for p in [
        ASSETS / "SkillDock.png", ASSETS / "SkillDock.svg",
        ROOT / "logo.png", ROOT / "static" / "favicon.svg",
        DESKTOP_APP / "assets" / "logo.png", DESKTOP_APP / "favicon.svg",
    ]:
        print("  %-46s %8d B" % (str(p.relative_to(ROOT)), p.stat().st_size))
    print("【软件本身 · 白底圆角矩形】")
    for p in [
        ASSETS / "SkillDock.ico", ROOT / "logo.ico",
        DESKTOP_APP / "assets" / "logo.ico",
    ]:
        print("  %-46s %8d B" % (str(p.relative_to(ROOT)), p.stat().st_size))
    ico = Image.open(ASSETS / "SkillDock.ico")
    print("ICO 尺寸帧:", sorted(ico.info.get("sizes", [])))
    print("预览目录:", preview_root)


if __name__ == "__main__":
    main()

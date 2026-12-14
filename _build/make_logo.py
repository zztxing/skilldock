# -*- coding: utf-8 -*-
"""生成 SkillDock 品牌 Logo：ICO / PNG / SVG，全部写入 K 盘项目目录。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE / "deps"))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

ASSETS = ROOT / "assets"
ASSETS.mkdir(exist_ok=True)

N = 512                       # 超采样画布
BOX = (32, 32, 480, 480)
RADIUS = 108
STOPS = [(67, 104, 255), (122, 92, 255), (167, 139, 250)]   # 蓝 → 紫 → 淡紫


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def gradient_color(x, y):
    t = max(0.0, min(1.0, (x + y) / (2.0 * N)))
    if t < 0.5:
        return lerp(STOPS[0], STOPS[1], t / 0.5)
    return lerp(STOPS[1], STOPS[2], (t - 0.5) / 0.5)


def rounded_mask(size=N, box=BOX, radius=RADIUS):
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=radius, fill=255)
    return m.filter(ImageFilter.GaussianBlur(1.2))


def build_master() -> Image.Image:
    # 1) 渐变底
    grad = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    px = grad.load()
    for y in range(N):
        for x in range(N):
            r, g, b = gradient_color(x, y)
            px[x, y] = (r, g, b, 255)

    mask = rounded_mask()

    # 2) 柔和投影
    shadow = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((40, 48, 472, 480), radius=RADIUS, fill=(48, 56, 120, 105))
    shadow = shadow.filter(ImageFilter.GaussianBlur(22))

    # 3) 斜向高光（裁切在圆角内）
    gloss = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gloss)
    gd.ellipse((-120, -260, 430, 250), fill=(255, 255, 255, 46))
    gloss = gloss.filter(ImageFilter.GaussianBlur(34))
    gloss.putalpha(Image.composite(gloss.getchannel("A"), Image.new("L", (N, N), 0), mask))

    body = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    body.paste(grad, (0, 0), mask)
    body = Image.alpha_composite(body, gloss)

    # 4) 内描边 + bento 三块
    d = ImageDraw.Draw(body, "RGBA")
    d.rounded_rectangle(BOX, radius=RADIUS, outline=(255, 255, 255, 70), width=3)
    d.rounded_rectangle((118, 116, 178, 396), radius=18, fill=(255, 255, 255, 255))
    d.rounded_rectangle((198, 116, 394, 246), radius=18, fill=(255, 255, 255, 222))
    d.rounded_rectangle((198, 266, 394, 396), radius=18, fill=(255, 255, 255, 168))

    out = Image.alpha_composite(shadow, body)
    out.putalpha(Image.composite(out.getchannel("A"), out.getchannel("A"), out.getchannel("A")))
    return out


SVG = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#4368FF"/><stop offset="0.5" stop-color="#7A5CFF"/><stop offset="1" stop-color="#A78BFA"/>
    </linearGradient>
    <linearGradient id="gloss" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="c"><rect x="32" y="32" width="448" height="448" rx="108"/></clipPath>
  </defs>
  <rect x="32" y="32" width="448" height="448" rx="108" fill="url(#g)"/>
  <g clip-path="url(#c)"><rect x="32" y="32" width="448" height="448" fill="url(#gloss)"/></g>
  <rect x="33.5" y="33.5" width="445" height="445" rx="107" fill="none" stroke="#fff" stroke-opacity=".28" stroke-width="3"/>
  <rect x="118" y="116" width="60" height="280" rx="18" fill="#fff"/>
  <rect x="198" y="116" width="196" height="130" rx="18" fill="#fff" opacity=".87"/>
  <rect x="198" y="266" width="196" height="130" rx="18" fill="#fff" opacity=".66"/>
</svg>
'''


def main():
    master = build_master()
    master.resize((256, 256), Image.LANCZOS).save(ASSETS / "SkillDock.png")
    master.save(ASSETS / "SkillDock.ico", format="ICO",
                sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    (ASSETS / "SkillDock.svg").write_text(SVG, encoding="utf-8")

    # 源码运行时也要能显示 /logo.png 与 /favicon.ico
    import shutil
    shutil.copy2(ASSETS / "SkillDock.png", ROOT / "logo.png")
    shutil.copy2(ASSETS / "SkillDock.ico", ROOT / "logo.ico")
    (ROOT / "static" / "favicon.svg").write_text(SVG, encoding="utf-8")

    # 版本号文件（沿用已有 VERSION.json 的版本，避免覆盖为旧版本）
    try:
        version = json.loads((ROOT / "VERSION.json").read_text(encoding="utf-8"))
    except Exception:
        version = {"name": "SkillDock", "version": "2.0.0", "build": "2026-12-14",
                   "product": "本地 Skill 控制台", "publisher": "沐风", "runtime": "Python 3.13 / 标准库"}
    _v = version.get("version", "2.0.0")
    (ROOT / "VERSION.json").write_text(json.dumps(version, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "VERSION.txt").write_text("SkillDock %s (build %s)\n" % (_v, version.get("build", "2026-12-14")), encoding="utf-8")
    (ASSETS / "VERSION.json").write_text(json.dumps(version, ensure_ascii=False, indent=2), encoding="utf-8")

    # PyInstaller 版本资源（写进 exe 文件属性）
    _vt = tuple(int(x) for x in (_v.split(".") + ["0", "0"])[:4])
    rc = '''# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=%s, prodvers=%s,
    mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1, subtype=0x0, date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('080404b0', [
        StringStruct('CompanyName', '沐风'),
        StringStruct('FileDescription', 'SkillDock 本地 Skill 控制台'),
        StringStruct('FileVersion', '%s'),
        StringStruct('InternalName', 'SkillDock'),
        StringStruct('LegalCopyright', 'Copyright (C) 2026'),
        StringStruct('OriginalFilename', 'SkillDock.exe'),
        StringStruct('ProductName', 'SkillDock'),
        StringStruct('ProductVersion', '%s'),
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [2052, 1200])])
  ]
)
''' % (_vt, _vt, _v + ".0", _v)
    (HERE / "version_info.txt").write_text(rc, encoding="utf-8")

    print("Logo/版本资源已生成:")
    for p in sorted(ASSETS.iterdir()):
        print("  assets/%-20s %8d B" % (p.name, p.stat().st_size))
    for n in ("VERSION.json", "VERSION.txt", "logo.png", "logo.ico", "static/favicon.svg"):
        print("  %-24s %8d B" % (n, (ROOT / n).stat().st_size))


if __name__ == "__main__":
    main()

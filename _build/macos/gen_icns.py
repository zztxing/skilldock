# -*- coding: utf-8 -*-
"""由白底 macOS squircle 源图生成标准 ICNS 图标（跨平台，无需 iconutil）。"""
import io
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "_build" / "deps"))
from PIL import Image  # noqa: E402

SRC = ROOT / "assets" / "SkillDock-S-White-source.png"
OUT = HERE / "assets" / "icon.icns"

# (OSType, 像素尺寸) —— 覆盖 16~1024 的 1x/2x 条目
ENTRIES = [
    (b"ic11", 32),    # 16x16 @2x
    (b"ic12", 64),    # 32x32 @2x
    (b"ic07", 128),   # 128x128
    (b"ic13", 256),   # 128x128 @2x
    (b"ic08", 256),   # 256x256
    (b"ic14", 512),   # 256x256 @2x
    (b"ic09", 512),   # 512x512
    (b"ic10", 1024),  # 512x512 @2x
]


def build():
    im = Image.open(SRC).convert("RGBA")
    chunks = []
    for tag, size in ENTRIES:
        resized = im.resize((size, size), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        resized.save(buf, format="PNG", optimize=True)
        data = buf.getvalue()
        chunks.append(tag + struct.pack(">I", 8 + len(data)) + data)
    total = 8 + sum(len(c) for c in chunks)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(b"icns" + struct.pack(">I", total) + b"".join(chunks))
    print(f"ICNS 已生成: {OUT} ({total // 1024} KB, {len(chunks)} 个尺寸)")


if __name__ == "__main__":
    build()

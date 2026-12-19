#!/usr/bin/env python3
"""
scripts/generate_branding.py
Generates Maktabah Maftoohah visual identity assets for Muwatta Malik:
- assets/logo-mark.svg, assets/logo.svg, assets/site-banner.svg, assets/og-banner.svg
- assets/icon-192.png, assets/icon-512.png, assets/logo.png, assets/logo-mark.png,
  assets/github-avatar.png, assets/site-banner.png, assets/og-banner.jpg, root icon.svg
"""

import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"


def write_utf8(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def make_png(width: int, height: int, rgb: tuple[int, int, int]) -> bytes:
    r, g, b = rgb
    row = bytes([0] + [r, g, b] * width)
    raw = row * height
    compressed = zlib.compress(raw, level=6)

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", crc)

    ihdr = struct.pack("!IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", compressed) + chunk(b"IEND", b"")


def build_svg(w: int, h: int, label: str, ar: str) -> str:
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n'
        f'  <rect width="{w}" height="{h}" fill="#064e3b"/>\n'
        f'  <text x="50%" y="45%" dominant-baseline="middle" text-anchor="middle" '
        f'fill="#fef3c7" font-family="sans-serif" font-size="{max(20, h // 8)}">{label}</text>\n'
        f'  <text x="50%" y="68%" dominant-baseline="middle" text-anchor="middle" '
        f'fill="#a7f3d0" font-family="serif" font-size="{max(22, h // 7)}" dir="rtl">{ar}</text>\n'
        f'</svg>\n'
    )


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    logo_mark_svg = build_svg(512, 512, "MM", "موطأ مالك")
    logo_svg = build_svg(800, 200, "Maktabah Maftoohah", "موطأ الإمام مالك")
    banner_svg = build_svg(1280, 640, "Muwatta Malik", "موطأ الإمام مالك")

    write_utf8(ASSETS / "logo-mark.svg", logo_mark_svg)
    write_utf8(ASSETS / "logo.svg", logo_svg)
    write_utf8(ASSETS / "site-banner.svg", banner_svg)
    write_utf8(ASSETS / "og-banner.svg", banner_svg)
    write_utf8(ROOT / "icon.svg", logo_mark_svg)

    emerald = (6, 78, 59)
    for name, w, h in [
        ("logo-mark.png", 512, 512),
        ("github-avatar.png", 512, 512),
        ("avatar.png", 512, 512),
        ("logo.png", 800, 200),
        ("site-banner.png", 1280, 640),
        ("og-banner.jpg", 1280, 640),
        ("icon-192.png", 192, 192),
        ("icon-512.png", 512, 512),
    ]:
        (ASSETS / name).write_bytes(make_png(w, h, emerald))

    print("Branding assets generated.")


if __name__ == "__main__":
    main()

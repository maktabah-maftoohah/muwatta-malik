#!/usr/bin/env python3
"""
scripts/generate_og_pages.py
Generates static Open Graph / SEO redirect pages for each hadith in data/hadiths/,
plus sitemap.xml and robots.txt.
"""

import html
import json
import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
HADITHS_DIR = ROOT_DIR / "data" / "hadiths"
BASE_URL = "https://maktabah-maftoohah.github.io/muwatta-malik"


def clean_og_pages() -> None:
    cleaned = 0
    for entry in ROOT_DIR.iterdir():
        if entry.is_dir() and entry.name.replace(".", "", 1).isdigit():
            shutil.rmtree(entry)
            cleaned += 1
    print(f"Cleaned {cleaned} generated hadith directories.")


def main() -> None:
    if "--clean" in sys.argv:
        clean_og_pages()
        return

    book_files = sorted(HADITHS_DIR.glob("*.json"))
    urls = [f"{BASE_URL}/"]
    count = 0

    for bf in book_files:
        hadiths = json.loads(bf.read_text(encoding="utf-8"))
        for h in hadiths:
            h_num = str(h.get("hadith_number", "")).strip()
            if not h_num:
                continue
            target_dir = ROOT_DIR / h_num
            target_dir.mkdir(parents=True, exist_ok=True)

            book_title = h.get("book_title", {}).get("en") or f"Book {h.get('book_number')}"
            ar_snippet = str(h.get("arabic", "")).strip()[:140]
            en_snippet = str(h.get("translations", {}).get("en", "")).strip()[:180]
            title = f"Muwatta Malik #{h_num} — Maktabah Maftoohah"
            desc = f"{ar_snippet} — {en_snippet}".strip(" —")
            og_url = f"{BASE_URL}/{h_num}/"
            redirect = "../?ref=" + h_num

            page = f"""<!DOCTYPE html>
<html lang="ms">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc)}">
  <link rel="canonical" href="{og_url}">
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="Maktabah Maftoohah — Muwatta Malik">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(desc)}">
  <meta property="og:url" content="{og_url}">
  <meta property="og:image" content="{BASE_URL}/assets/og-banner.jpg">
  <meta http-equiv="refresh" content="0; url={redirect}">
</head>
<body>
  <p>{html.escape(book_title)} — Hadith #{html.escape(h_num)}. <a href="{redirect}">Open in Reader</a></p>
  <script>window.location.replace({json.dumps(redirect)});</script>
</body>
</html>
"""
            (target_dir / "index.html").write_text(page, encoding="utf-8", newline="\n")
            urls.append(og_url)
            count += 1

    sitemap_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for u in urls:
        sitemap_lines.append(f"  <url><loc>{u}</loc></url>")
    sitemap_lines.append("</urlset>")
    (ROOT_DIR / "sitemap.xml").write_text("\n".join(sitemap_lines) + "\n", encoding="utf-8", newline="\n")

    robots_txt = f"User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n"
    (ROOT_DIR / "robots.txt").write_text(robots_txt, encoding="utf-8", newline="\n")
    print(f"Generated {count} static OG pages and updated sitemap.xml / robots.txt.")


if __name__ == "__main__":
    main()

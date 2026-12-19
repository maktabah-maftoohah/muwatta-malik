#!/usr/bin/env python3
import json
from pathlib import Path


def check_no_bom(path: Path) -> None:
    raw = path.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM detected in {path}"


def test_project() -> None:
    root = Path(__file__).resolve().parent.parent
    required = [
        "index.html",
        "404.html",
        "AGENTS.md",
        ".nojekyll",
        "manifest.webmanifest",
        "sw.js",
        "icon.svg",
        "robots.txt",
        "sitemap.xml",
        "js/app.js",
        "css/main.css",
        "data/books.json",
        "data/collection.json",
        "data/search-index.json",
        "data/numbering_index.json",
        "data/editions/manifest.json",
        "assets/og-banner.jpg",
        "assets/logo.svg",
        "assets/logo-mark.svg",
        "assets/icon-192.png",
        "assets/icon-512.png",
    ]
    for rel in required:
        p = root / rel
        assert p.exists(), f"Missing required file: {rel}"
        if p.suffix in {".html", ".js", ".css", ".json", ".md", ".py", ".svg", ".xml", ".txt"}:
            check_no_bom(p)

    for scan_dir in ("js", "css"):
        for f in (root / scan_dir).rglob("*"):
            if f.is_file():
                check_no_bom(f)
                txt = f.read_text(encoding="utf-8")
                assert "github.com" not in txt, f"Forbidden github.com reference in {f}"

    index_html = (root / "index.html").read_text(encoding="utf-8")
    assert "github.com" not in index_html, "Forbidden github.com reference in index.html"
    assert 'src="./js/app.js"' in index_html, "index.html must load ./js/app.js"

    collection = json.loads((root / "data/collection.json").read_text(encoding="utf-8"))
    assert collection.get("collection") == "muwatta-malik"
    assert collection.get("total_hadiths", 0) > 0

    print("Project structure verification PASSED for muwatta-malik.")


if __name__ == "__main__":
    test_project()

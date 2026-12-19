#!/usr/bin/env python3
"""
scripts/extract_malik_all.py
ETL pipeline for Muwatta Malik (موطأ الإمام مالك):
1. Downloads and archives verified primary editions (ara-malik, eng-malik) into data/editions/.
2. Harmonizes all sections/books and hadiths into data/hadiths/{book_id:02d}.json.
3. Generates data/books.json, data/chapters/{book_id:02d}.json, data/collection.json, data/search-index.json, and data/numbering_index.json.
"""

import json
import time
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
EDITIONS_DIR = DATA_DIR / "editions"
HADITHS_DIR = DATA_DIR / "hadiths"
CHAPTERS_DIR = DATA_DIR / "chapters"

BASE_URL = "https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions"

EDITIONS = {
    "ara-malik": {
        "url": f"{BASE_URL}/ara-malik.min.json",
        "name": "Arabic (Muwatta Malik)",
        "language": "ar",
        "description": "Authenticated Arabic text of Muwatta Malik from fawazahmed0/hadith-api.",
    },
    "eng-malik": {
        "url": f"{BASE_URL}/eng-malik.min.json",
        "name": "English (Muwatta Malik)",
        "language": "en",
        "description": "Authenticated English translation of Muwatta Malik from fawazahmed0/hadith-api.",
    },
}


def write_utf8_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def fetch_edition(name: str, url: str) -> dict:
    cache_path = EDITIONS_DIR / f"{name}.json"
    if cache_path.exists():
        with open(cache_path, "r", encoding="utf-8") as f:
            return json.load(f)
    last_err = None
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MaktabahMaftoohah-ETL/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode("utf-8")
            data = json.loads(raw)
            write_utf8_json(cache_path, data)
            return data
        except Exception as exc:
            last_err = exc
            time.sleep(attempt)
    raise RuntimeError(f"Failed to fetch {name} from {url}: {last_err}")


def main() -> None:
    EDITIONS_DIR.mkdir(parents=True, exist_ok=True)
    HADITHS_DIR.mkdir(parents=True, exist_ok=True)
    CHAPTERS_DIR.mkdir(parents=True, exist_ok=True)

    ara_data = fetch_edition("ara-malik", EDITIONS["ara-malik"]["url"])
    eng_data = fetch_edition("eng-malik", EDITIONS["eng-malik"]["url"])

    ara_sections = ara_data.get("metadata", {}).get("sections", {})
    eng_sections = eng_data.get("metadata", {}).get("sections", {})

    ara_by_num = {}
    for h in ara_data.get("hadiths", []):
        num = str(h.get("hadithnumber", "")).strip()
        if num:
            ara_by_num[num] = h

    eng_by_num = {}
    for h in eng_data.get("hadiths", []):
        num = str(h.get("hadithnumber", "")).strip()
        if num:
            eng_by_num[num] = h

    all_nums = sorted(
        set(ara_by_num.keys()) | set(eng_by_num.keys()),
        key=lambda x: [int(p) if p.isdigit() else 0 for p in x.split(".")],
    )

    section_ids = sorted(
        set(str(k) for k in ara_sections.keys()) | set(str(k) for k in eng_sections.keys()),
        key=lambda x: int(x) if x.isdigit() else 9999,
    )
    if not section_ids:
        section_ids = ["1"]

    book_id_map = {sec_id: idx for idx, sec_id in enumerate(section_ids)}
    books_meta = []
    books_hadiths = {idx: [] for idx in range(len(section_ids))}

    for sec_id in section_ids:
        idx = book_id_map[sec_id]
        en_title = str(eng_sections.get(sec_id) or ara_sections.get(sec_id) or f"Book {sec_id}").strip()
        ar_title = str(ara_sections.get(sec_id) or en_title).strip()
        books_meta.append({
            "book_number": idx,
            "section_id": sec_id,
            "title": {"ar": ar_title, "en": en_title, "ms": en_title},
            "hadith_count": 0,
        })

    search_index = []
    numbering_map = {}

    for h_num in all_nums:
        ah = ara_by_num.get(h_num, {})
        eh = eng_by_num.get(h_num, {})
        src = ah if ah else eh
        ref = src.get("reference", {}) if isinstance(src.get("reference"), dict) else {}
        sec_raw = str(ref.get("book") or src.get("book") or section_ids[0]).strip()
        if sec_raw not in book_id_map:
            sec_raw = section_ids[0]
        b_idx = book_id_map[sec_raw]
        book_info = books_meta[b_idx]

        ar_text = str(ah.get("text", "")).strip()
        en_text = str(eh.get("text", "")).strip()
        if not ar_text and not en_text:
            continue

        record = {
            "collection_id": "muwatta-malik",
            "hadith_number": h_num,
            "book_number": b_idx,
            "section_id": sec_raw,
            "in_book_number": ref.get("hadith"),
            "book_title": book_info["title"],
            "arabic": ar_text,
            "translations": {"en": en_text, "ms": ""},
            "gradings": [],
            "numbering": {"universal": h_num, "malik": h_num},
            "source": "fawazahmed0/hadith-api",
        }
        books_hadiths[b_idx].append(record)
        book_info["hadith_count"] += 1
        numbering_map[h_num] = {"book_number": b_idx, "section_id": sec_raw}
        search_index.append({
            "hadith_number": h_num,
            "book_number": b_idx,
            "book_title_en": book_info["title"]["en"],
            "book_title_ar": book_info["title"]["ar"],
            "arabic_preview": ar_text[:200],
            "english_preview": en_text[:240],
        })

    for idx, b_meta in enumerate(books_meta):
        h_list = books_hadiths[idx]
        write_utf8_json(HADITHS_DIR / f"{idx:02d}.json", h_list)
        write_utf8_json(CHAPTERS_DIR / f"{idx:02d}.json", {
            "book_number": idx,
            "section_id": b_meta["section_id"],
            "title": b_meta["title"],
            "hadith_count": len(h_list),
            "hadith_numbers": [x["hadith_number"] for x in h_list],
        })

    write_utf8_json(DATA_DIR / "books.json", books_meta)
    write_utf8_json(DATA_DIR / "search-index.json", search_index)
    write_utf8_json(DATA_DIR / "numbering_index.json", {
        "collection_id": "muwatta-malik",
        "default_numbering": "malik",
        "total_hadiths": len(all_nums),
        "malik_to_book": numbering_map,
    })

    manifest = {
        "collection_id": "muwatta-malik",
        "source": "fawazahmed0/hadith-api",
        "editions": {
            k: {**v, "file": f"{k}.json", "count": len(json.loads((EDITIONS_DIR / f'{k}.json').read_text(encoding='utf-8')).get('hadiths', []))}
            for k, v in EDITIONS.items()
        },
    }
    write_utf8_json(EDITIONS_DIR / "manifest.json", manifest)

    write_utf8_json(DATA_DIR / "collection.json", {
        "collection": "muwatta-malik",
        "title": "Maktabah Maftoohah — Muwatta Malik",
        "title_ar": "موطأ الإمام مالك",
        "title_ms": "Muwatta Imam Malik",
        "seeded": True,
        "total_books": len(books_meta),
        "total_hadiths": len(all_nums),
        "default_numbering": "malik",
        "source": "fawazahmed0/hadith-api",
    })

    print(f"ETL complete: {len(books_meta)} books, {len(all_nums)} hadiths.")


if __name__ == "__main__":
    main()

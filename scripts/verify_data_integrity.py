#!/usr/bin/env python3
import json
from pathlib import Path


def test_data_integrity() -> None:
    root = Path(__file__).resolve().parent.parent
    hadiths_dir = root / "data" / "hadiths"
    assert hadiths_dir.exists(), "data/hadiths/ directory missing"

    book_files = sorted(hadiths_dir.glob("*.json"))
    assert len(book_files) > 0, "No book files found in data/hadiths/"

    total = 0
    non_empty_arabic = 0
    non_empty_english = 0
    for bf in book_files:
        raw = bf.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM detected in {bf.name}"
        items = json.loads(raw.decode("utf-8"))
        assert isinstance(items, list), f"Invalid book file format: {bf.name}"
        if bf.name != "00.json":
            assert len(items) > 0, f"Empty book file: {bf.name}"
        for h in items:
            assert h.get("collection_id") == "muwatta-malik", f"Invalid collection_id in {bf.name}"
            assert str(h.get("hadith_number", "")).strip(), f"Missing hadith_number in {bf.name}"
            assert isinstance(h.get("book_number"), int), f"Invalid book_number in {bf.name}"
            ar = str(h.get("arabic", "")).strip()
            en = str((h.get("translations") or {}).get("en", "")).strip()
            assert ar or en, f"Missing both arabic and english in {bf.name}"
            if ar:
                non_empty_arabic += 1
            if en:
                non_empty_english += 1
            total += 1

    assert non_empty_arabic > 0, "No Arabic texts found"
    assert non_empty_english > 0, "No English translations found"

    books = json.loads((root / "data/books.json").read_text(encoding="utf-8"))
    assert len(books) == len(book_files), "books.json count mismatch"
    assert sum(b.get("hadith_count", 0) for b in books) == total, "Book hadith_count sum mismatch"

    search_idx = json.loads((root / "data/search-index.json").read_text(encoding="utf-8"))
    assert len(search_idx) == total, "search-index.json count mismatch"

    num_idx = json.loads((root / "data/numbering_index.json").read_text(encoding="utf-8"))
    assert num_idx.get("default_numbering") == "malik"
    assert len(num_idx.get("malik_to_book", {})) == total, "numbering_index count mismatch"

    print(f"Data integrity verification PASSED ({total} hadiths across {len(book_files)} books; ar={non_empty_arabic}, en={non_empty_english}).")


if __name__ == "__main__":
    test_data_integrity()

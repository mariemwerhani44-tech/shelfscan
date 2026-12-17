import cv2
import numpy as np
import pytest

from app.books import best_match, clean, to_result

DOCS = [
    {
        "title": "Dune",
        "author_name": ["Frank Herbert"],
        "first_publish_year": 1965,
        "isbn": ["9780441172719"],
        "cover_i": 42,
    },
    {
        "title": "Dune Messiah",
        "author_name": ["Frank Herbert"],
        "first_publish_year": 1969,
    },
    {"title": "The Hobbit", "author_name": ["J.R.R. Tolkien"]},
]


def test_clean_drops_noise():
    assert clean("DUNE - F. Herbert!!") == "dune herbert"


def test_best_match_tolerates_ocr_errors():
    doc, score = best_match("DUNF FRANK HERBERT", DOCS)
    assert doc["title"] == "Dune"
    assert score > 0.55


def test_no_match_for_garbage():
    assert best_match("xqzv kwpl", DOCS) is None


def test_to_result_builds_cover_and_isbn():
    r = to_result(DOCS[0], 0.9)
    assert r["isbn"] == "9780441172719"
    assert r["cover_url"].endswith("/42-M.jpg")


def test_ocr_reads_rendered_text():
    pytest.importorskip("rapidocr_onnxruntime")
    from app.ocr import read_spine

    img = np.full((120, 480, 3), 255, np.uint8)
    cv2.putText(
        img, "DUNE HERBERT", (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 4
    )
    out = read_spine(img)
    assert out["text"] and "DUNE" in out["text"].upper()


def test_single_short_word_never_matches():
    docs = [{"title": "Omls of Paris", "author_name": ["Someone Else"]}]
    assert best_match("OMLS", docs) is None

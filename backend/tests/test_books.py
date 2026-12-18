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
<<<<<<< HEAD
    cv2.putText(img, "DUNE HERBERT", (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 4)
=======
    cv2.putText(
        img, "DUNE HERBERT", (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 0), 4
    )
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
    out = read_spine(img)
    assert out["text"] and "DUNE" in out["text"].upper()


def test_single_short_word_never_matches():
    docs = [{"title": "Omls of Paris", "author_name": ["Someone Else"]}]
    assert best_match("OMLS", docs) is None
<<<<<<< HEAD


def test_glued_words_still_match():
    doc = {"title": "The End of Airports", "author_name": ["Christian Jennings"]}
    found = best_match("the endof AIRPORTS Christian Jennings", [doc])
    assert found and found[0]["title"] == "The End of Airports"


def test_digit_noise_is_dropped():
    assert clean("IAGEEDISON 08107181 ER") == "iageedison er"


def test_lookup_falls_back_to_author_query():
    import asyncio

    import httpx

    from app.books import lookup_book

    calls = []

    def handler(request):
        q = request.url.params["q"]
        calls.append(q)
        docs = []
        if q == "tim ecott":
            docs = [
                {
                    "title": "Neutral Buoyancy",
                    "author_name": ["Tim Ecott"],
                    "first_publish_year": 2001,
                }
            ]
        return httpx.Response(200, json={"docs": docs})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await lookup_book(client, "neutralbuoyancy tim ecott")

    res = asyncio.run(run())
    assert res["title"] == "Neutral Buoyancy"
    assert calls == ["neutralbuoyancy tim ecott", "tim ecott"]
=======
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5

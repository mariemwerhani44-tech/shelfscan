"""Identify a book from noisy spine text using the Open Library search API."""

import asyncio
import difflib
import os
import re
from typing import Dict, List, Optional

import httpx

SEARCH_URL = os.getenv("OPENLIBRARY_URL", "https://openlibrary.org/search.json")
FIELDS = "key,title,author_name,first_publish_year,isbn,cover_i"
MIN_SCORE = float(os.getenv("MATCH_MIN_SCORE", "0.7"))
_cache: Dict[str, Optional[dict]] = {}


def clean(text: str) -> str:
    text = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    return " ".join(t for t in text.split() if len(t) > 1)


def _matched(tokens: List[str], pool: List[str]) -> List[str]:
    """Tokens that appear in `pool` (exactly, or approximately for tokens of 4+ letters)."""
    out = []
    for t in tokens:
        for p in pool:
            if t == p or (
                len(t) >= 4
                and len(p) >= 4
                and difflib.SequenceMatcher(None, t, p).ratio() >= 0.75
            ):
                out.append(t)
                break
    return out


def score_doc(ocr_text: str, doc: dict) -> float:
    ocr_tokens = clean(ocr_text).split()
    title_tokens = clean(doc.get("title", "")).split()
    author_tokens = clean(" ".join(doc.get("author_name", [])[:2])).split()
    if not ocr_tokens or not title_tokens:
        return 0.0
    in_book = _matched(ocr_tokens, title_tokens + author_tokens)
    in_ocr = _matched(title_tokens, ocr_tokens)
    # Not enough evidence: a single short word ("OMLS") is never a match.
    if len(in_book) < 2 and not any(len(t) >= 6 for t in in_book):
        return 0.0
    return 0.5 * len(in_book) / len(ocr_tokens) + 0.5 * len(in_ocr) / len(title_tokens)


def best_match(ocr_text: str, docs: List[dict], min_score: float = MIN_SCORE):
    scored = [(score_doc(ocr_text, d), d) for d in docs[:5]]
    if not scored:
        return None
    s, doc = max(scored, key=lambda x: x[0])
    return (doc, s) if s >= min_score else None


def to_result(doc: dict, score: float) -> dict:
    isbns = doc.get("isbn") or []
    cover = doc.get("cover_i")
    return {
        "title": doc.get("title"),
        "authors": doc.get("author_name", [])[:3],
        "year": doc.get("first_publish_year"),
        "isbn": isbns[0] if isbns else None,
        "cover_url": (
            f"https://covers.openlibrary.org/b/id/{cover}-M.jpg" if cover else None
        ),
        "match_score": round(score, 3),
    }


async def lookup_book(client: httpx.AsyncClient, text: str) -> Optional[dict]:
    query = clean(text)
    if len(query) < 3:
        return None
    if query in _cache:
        return _cache[query]
    result = None
    try:
        r = await client.get(
            SEARCH_URL, params={"q": query, "limit": 5, "fields": FIELDS}
        )
        r.raise_for_status()
        match = best_match(text, r.json().get("docs", []))
        result = to_result(*match) if match else None
        _cache[query] = result
    except (httpx.HTTPError, ValueError):
        return None  # network problem: do not cache, the book simply stays unidentified
    return result


async def identify_books(texts: List[Optional[str]]) -> List[Optional[dict]]:
    sem = asyncio.Semaphore(8)

    async def one(client, t):
        if not t:
            return None
        async with sem:
            return await lookup_book(client, t)

    async with httpx.AsyncClient(
        timeout=4.0, headers={"User-Agent": "ShelfScan/1.0 (student project)"}
    ) as client:
        return await asyncio.gather(*(one(client, t) for t in texts))

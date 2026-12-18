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
<<<<<<< HEAD
    """Lowercase, strip punctuation, drop 1-letter tokens and long digit runs (OCR noise)."""
    text = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    return " ".join(t for t in text.split() if len(t) > 1 and not (t.isdigit() and len(t) > 4))


def _with_pairs(tokens: List[str]) -> List[str]:
    """OCR often glues words together ("endof"), so also offer adjacent words joined."""
    return tokens + [a + b for a, b in zip(tokens, tokens[1:])]
=======
    text = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    return " ".join(t for t in text.split() if len(t) > 1)
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5


def _matched(tokens: List[str], pool: List[str]) -> List[str]:
    """Tokens that appear in `pool` (exactly, or approximately for tokens of 4+ letters)."""
<<<<<<< HEAD
    pool = _with_pairs(pool)
    out = []
    for t in tokens:
        for p in pool:
            if t == p or (len(t) >= 4 and len(p) >= 4 and difflib.SequenceMatcher(None, t, p).ratio() >= 0.75):
=======
    out = []
    for t in tokens:
        for p in pool:
            if t == p or (
                len(t) >= 4
                and len(p) >= 4
                and difflib.SequenceMatcher(None, t, p).ratio() >= 0.75
            ):
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
                out.append(t)
                break
    return out


<<<<<<< HEAD
def _coverage(ocr_tokens: List[str], title_tokens: List[str]) -> float:
    """Share of the title's letters found (in runs of 3+) in the OCR text, ignoring spaces."""
    a, b = "".join(ocr_tokens), "".join(title_tokens)
    if not b:
        return 0.0
    blocks = difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()
    return sum(x.size for x in blocks if x.size >= 3) / len(b)


=======
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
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
<<<<<<< HEAD
    title_found = max(len(in_ocr) / len(title_tokens), _coverage(ocr_tokens, title_tokens))
    return 0.5 * len(in_book) / len(ocr_tokens) + 0.5 * title_found
=======
    return 0.5 * len(in_book) / len(ocr_tokens) + 0.5 * len(in_ocr) / len(title_tokens)
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5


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
<<<<<<< HEAD
        "cover_url": (f"https://covers.openlibrary.org/b/id/{cover}-M.jpg" if cover else None),
=======
        "cover_url": (
            f"https://covers.openlibrary.org/b/id/{cover}-M.jpg" if cover else None
        ),
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
        "match_score": round(score, 3),
    }


<<<<<<< HEAD
async def _search(client: httpx.AsyncClient, q: str) -> List[dict]:
    r = await client.get(SEARCH_URL, params={"q": q, "limit": 5, "fields": FIELDS})
    r.raise_for_status()
    return r.json().get("docs", [])


=======
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
async def lookup_book(client: httpx.AsyncClient, text: str) -> Optional[dict]:
    query = clean(text)
    if len(query) < 3:
        return None
    if query in _cache:
        return _cache[query]
<<<<<<< HEAD
    tokens = query.split()
    # Full text first; if that finds nothing, retry on the author part (usually 2 words
    # at the end or at the start of the spine), because glued words break the full query.
    queries = [query]
    if len(tokens) >= 3:
        queries.append(" ".join(tokens[-2:]))
    if len(tokens) >= 4:
        queries.append(" ".join(tokens[:2]))
    try:
        result = None
        for q in queries:
            match = best_match(text, await _search(client, q))
            if match:
                result = to_result(*match)
                break
        _cache[query] = result
        return result
    except (httpx.HTTPError, ValueError):
        return None  # network problem: do not cache, the book simply stays unidentified
=======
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
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5


async def identify_books(texts: List[Optional[str]]) -> List[Optional[dict]]:
    sem = asyncio.Semaphore(8)

    async def one(client, t):
        if not t:
            return None
        async with sem:
            return await lookup_book(client, t)

<<<<<<< HEAD
    async with httpx.AsyncClient(timeout=4.0, headers={"User-Agent": "ShelfScan/1.0 (student project)"}) as client:
=======
    async with httpx.AsyncClient(
        timeout=4.0, headers={"User-Agent": "ShelfScan/1.0 (student project)"}
    ) as client:
>>>>>>> 1ebf13260006f1eb8f845846aa64992c0a6760b5
        return await asyncio.gather(*(one(client, t) for t in texts))

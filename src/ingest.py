"""Parse downloaded docs, chunk them, embed locally, and save the index.

Every chunk keeps doc_id, title, publisher, pub_date and page so answers can
cite their source and say how old the information is.

Usage:  python -m src.ingest
"""
import csv
import json
import re

import numpy as np

from src.config import (CHUNK_HEADERS, CHUNK_OVERLAP_WORDS, CHUNK_WORDS, EMBED_MODEL,
                        INDEX_DIR, RAW_DIR, RETRIEVER, SOURCES_CSV)
from src.backends import search_text


def normalize_date(value: str) -> str:
    """Return an ISO date (YYYY-MM-DD, or YYYY-MM / YYYY when that's all we know).

    Excel re-saves dates in the computer's local format (e.g. 30/08/2026), and
    '04/06/2026' is ambiguous. Slash dates are read day-first, as Excel writes
    them on a Nigerian/UK-locale computer.
    """
    v = (value or "").strip()
    if not v or re.fullmatch(r"\d{4}(-\d{2}){0,2}", v):
        return v
    m = re.fullmatch(r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})", v)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), m.group(3)
        if month > 12 and day <= 12:          # clearly month-first, e.g. 08/30/2026
            day, month = month, day
        return f"{year}-{month:02d}-{day:02d}"
    m = re.fullmatch(r"(\d{1,2})[/.](\d{4})", v)   # 03/2020
    if m:
        return f"{m.group(2)}-{int(m.group(1)):02d}"
    return v


def load_sources() -> dict:
    with open(SOURCES_CSV, newline="", encoding="utf-8") as f:
        rows = {r["doc_id"]: r for r in csv.DictReader(f)}
    for r in rows.values():
        r["pub_date"] = normalize_date(r["pub_date"])
    return rows


def read_pdf(path) -> list[tuple[int, str]]:
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    return [(i + 1, page.extract_text() or "") for i, page in enumerate(reader.pages)]


def read_html(path) -> list[tuple[int, str]]:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(path.read_bytes(), "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "form", "aside"]):
        tag.decompose()
    main = soup.find("main") or soup.find("article") or soup.body or soup
    return [(1, strip_page_furniture(main.get_text(" ")))]


# Text after these markers on WHO/AFRO pages is navigation (related publications,
# share buttons, newer reports), not the document itself. Keeping it lets a page
# 'mention' reports and dates it doesn't contain.
FURNITURE_MARKERS = ["Related Publications", "Related publications", "Related links",
                     "Related news", "See all →", "Download from IRIS"]


def strip_page_furniture(text: str) -> str:
    cut = min((i for i in (text.find(m) for m in FURNITURE_MARKERS) if i > 200), default=len(text))
    return text[:cut]


def clean(text: str) -> str:
    text = re.sub(r"-\n(\w)", r"\1", text)      # re-join hyphenated line breaks
    return re.sub(r"\s+", " ", text).strip()


def chunk_words(text: str, size: int = CHUNK_WORDS, overlap: int = CHUNK_OVERLAP_WORDS) -> list[str]:
    words = text.split()
    if not words:
        return []
    step = max(1, size - overlap)
    chunks = []
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
    return chunks


def build_chunks(sources: dict) -> list[dict]:
    chunks = []
    for path in sorted(RAW_DIR.glob("*")):
        doc_id = path.stem
        meta = sources.get(doc_id)
        if meta is None:
            print(f"skip {path.name}: doc_id not in sources.csv")
            continue
        pages = read_pdf(path) if path.suffix == ".pdf" else read_html(path)
        n_before = len(chunks)
        for page_no, page_text in pages:
            for text in chunk_words(clean(page_text)):
                if len(text.split()) < 25:       # drop headers/footers/fragments
                    continue
                chunks.append({
                    "chunk_id": f"{doc_id}#p{page_no}#{len(chunks)}",
                    "doc_id": doc_id,
                    "title": meta["title"],
                    "publisher": meta["publisher"],
                    "pub_date": meta["pub_date"],
                    "topic": meta["topic"],
                    "page": page_no,
                    "header": f"{meta['title']} ({meta['publisher']})" if CHUNK_HEADERS else "",
                    "text": text,
                })
        print(f"{doc_id:<22} {len(chunks) - n_before:>4} chunks")
    return chunks


def main() -> None:
    chunks = build_chunks(load_sources())
    if not chunks:
        raise SystemExit("No chunks - run scripts/download.py first.")
    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    if RETRIEVER in ("fastembed", "st", "hybrid"):
        from src.backends import dense_embed
        kind = "fastembed" if RETRIEVER == "hybrid" else RETRIEVER
        print(f"Embedding {len(chunks)} chunks with {kind} (first run downloads the model)...")
        np.save(INDEX_DIR / "embeddings.npy", dense_embed(kind, [search_text(c) for c in chunks]))
    (INDEX_DIR / "retriever.txt").write_text(RETRIEVER)
    (INDEX_DIR / "settings.json").write_text(json.dumps({
        "embed_model": EMBED_MODEL, "chunk_headers": CHUNK_HEADERS,
        "chunk_words": CHUNK_WORDS, "chunk_overlap_words": CHUNK_OVERLAP_WORDS}, indent=2))
    with open(INDEX_DIR / "chunks.jsonl", "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(f"\nSaved {len(chunks)} chunks to {INDEX_DIR} (retriever: {RETRIEVER})")


if __name__ == "__main__":
    main()

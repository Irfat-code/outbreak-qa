"""Find the chunks most relevant to a question, using the backend in config.

"hybrid" runs embedding search and BM25 keyword search separately, then merges
the two rankings with reciprocal rank fusion (RRF): a chunk scores
1/(60 + rank) in each list, summed. Embeddings catch paraphrases; BM25 catches
exact terms such as '246', 'INRB' or 'life-course' that embeddings blur.

Recency: outbreak figures go out of date. When a question asks about the current
situation without naming a date, the best passages from the newest report in that
outbreak's series are put first (see wants_latest and add_latest).
"""
import json
import re
from collections import Counter
from functools import lru_cache

import numpy as np

from src.config import (HYBRID_CANDIDATES, INDEX_DIR, LATEST_CHUNKS, RECENCY, RETRIEVER,
                        SERIES_TOPICS, TOP_K)

RRF_K = 60
# Which index each retriever can use. An index embedded with fastembed works for hybrid too.
COMPATIBLE = {"hybrid": {"hybrid", "fastembed"}, "fastembed": {"fastembed", "hybrid"}}


def check_index_settings() -> None:
    """Questions must be embedded with the same model the chunks were embedded with."""
    from src.config import EMBED_MODEL
    path = INDEX_DIR / "settings.json"
    built = json.loads(path.read_text()).get("embed_model") if path.exists() \
        else "sentence-transformers/all-MiniLM-L6-v2"
    if built != EMBED_MODEL:
        raise SystemExit(f"Index was embedded with '{built}' but EMBED_MODEL='{EMBED_MODEL}'. "
                         "Re-run: python -m src.ingest")


@lru_cache(maxsize=1)
def _load_index():
    built_with = (INDEX_DIR / "retriever.txt").read_text().strip() \
        if (INDEX_DIR / "retriever.txt").exists() else "st"
    if built_with not in COMPATIBLE.get(RETRIEVER, {RETRIEVER}):
        raise SystemExit(f"Index was built with '{built_with}' but RETRIEVER='{RETRIEVER}'. "
                         "Re-run: python -m src.ingest")
    with open(INDEX_DIR / "chunks.jsonl", encoding="utf-8") as f:
        chunks = [json.loads(line) for line in f]
    state = {}
    if RETRIEVER in ("bm25", "hybrid"):
        from src.backends import bm25_build, search_text
        state["bm25"] = bm25_build([search_text(c) for c in chunks])
    if RETRIEVER != "bm25":
        check_index_settings()
        state["vectors"] = np.load(INDEX_DIR / "embeddings.npy")
    return state, chunks


def _dense_scores(state, question: str) -> np.ndarray:
    from src.backends import dense_embed
    kind = "fastembed" if RETRIEVER == "hybrid" else RETRIEVER
    return state["vectors"] @ dense_embed(kind, [question])[0]


def rrf_merge(rankings: list[np.ndarray], k: int, n_candidates: int = HYBRID_CANDIDATES) -> list[int]:
    """Merge several score arrays into one ranking of chunk indices (highest first)."""
    fused: dict[int, float] = {}
    for scores in rankings:
        for rank, i in enumerate(np.argsort(-scores)[:n_candidates]):
            if scores[i] <= 0 and rank > 0:      # BM25 gives 0 to chunks sharing no words
                break
            fused[int(i)] = fused.get(int(i), 0.0) + 1.0 / (RRF_K + rank + 1)
    return sorted(fused, key=fused.get, reverse=True)[:k]


# A question "wants the latest" if it asks about the present ("still", "currently") or
# asks for a figure that changes over time, and doesn't anchor itself to a moment
# ("as of 21 June", "in 2014", "when WHO declared...").
_STATUS = re.compile(r"\b(still|current(ly)?|latest|now|so far|to date|ongoing|any more|anymore)\b", re.I)
_FIGURE = re.compile(r"\b(how many|number of|total|case fatality|cfr|death toll)\b", re.I)
_MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
_ANCHOR = re.compile(r"\b(when|what date|on what|initially|first|before|after|as of|by the time|"
                     r"during|at the time|(19|20)\d\d|week \d+|" + _MONTHS + r")\b", re.I)


def wants_latest(question: str) -> bool:
    if _ANCHOR.search(question):
        return False
    return bool(_STATUS.search(question) or _FIGURE.search(question))


def _rank_within(indices: list[int], score_arrays: list[np.ndarray]) -> list[int]:
    """Rank one report's chunks by the same scores the main search used, merged with RRF.
    (I tried re-scoring keywords inside the report, ignoring its shared title and the
    outbreak's name; it helped one test question and hurt another, so I kept this.)"""
    fused = {i: 0.0 for i in indices}
    for scores in score_arrays:
        for rank, i in enumerate(sorted(indices, key=lambda j: -scores[j])):
            fused[i] += 1.0 / (RRF_K + rank + 1)
    return sorted(fused, key=fused.get, reverse=True)


def latest_doc(topic: str, chunks: list[dict]) -> str | None:
    dated = {c["doc_id"]: c["pub_date"] for c in chunks if c.get("topic") == topic and c.get("pub_date")}
    return max(dated, key=dated.get) if dated else None


def add_latest(question: str, top: list[int], chunks: list[dict], k: int,
               score_arrays: list[np.ndarray]) -> tuple[list[int], set[int]]:
    """If the question wants the current picture and the retrieved passages are about an
    outbreak series, put the best LATEST_CHUNKS passages from the newest report first.
    Returns the new top-k and the indices that came from the newest report."""
    if not (RECENCY and top and wants_latest(question)):
        return top[:k], set()
    # the series is decided by what the normal search found (its top TOP_K), even when the
    # caller asks for a longer list, as the retrieval evaluation does
    topic = Counter(chunks[i].get("topic") for i in top[:TOP_K]).most_common(1)[0][0]
    if topic not in SERIES_TOPICS:
        return top[:k], set()
    newest = latest_doc(topic, chunks)
    in_doc = [i for i, c in enumerate(chunks) if c["doc_id"] == newest]
    best = _rank_within(in_doc, score_arrays)[:LATEST_CHUNKS]
    merged = best + [i for i in top if i not in best]
    return merged[:k], set(best)


def search(question: str, k: int = TOP_K, vectors=None, chunks=None, query_vec=None) -> list[dict]:
    """Return the top-k chunks. 'score' is the embedding (cosine) score where one exists,
    so the refusal threshold means the same thing for 'fastembed' and 'hybrid'.
    Arguments after k are for tests."""
    if vectors is not None and chunks is not None:
        scores = vectors @ query_vec
        top = np.argsort(-scores)[:k]
        return [{**chunks[i], "score": float(scores[i])} for i in top]

    state, chunks = _load_index()
    if RETRIEVER == "bm25":
        from src.backends import bm25_score
        scores = bm25_score(state["bm25"], question)
        top, latest = add_latest(question, list(np.argsort(-scores)[:k]), chunks, k, [scores])
        return [{**chunks[i], "score": float(scores[i]), "latest_report": i in latest} for i in top]

    dense = _dense_scores(state, question)
    if RETRIEVER == "hybrid":
        from src.backends import bm25_score
        arrays = [dense, bm25_score(state["bm25"], question)]
        top = rrf_merge(arrays, k)
    else:
        arrays = [dense]
        top = list(np.argsort(-dense)[:k])
    top, latest = add_latest(question, top, chunks, k, arrays)
    return [{**chunks[i], "score": float(dense[i]), "latest_report": i in latest} for i in top]

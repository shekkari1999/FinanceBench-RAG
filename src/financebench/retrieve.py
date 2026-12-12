"""Hybrid retrieval inside one filing:
metadata filter -> dense search + BM25 -> reciprocal rank fusion -> Cohere rerank."""
import hashlib
import json
import os
import re
import time
from functools import lru_cache
from threading import Lock

import cohere
import numpy as np
from rank_bm25 import BM25Okapi

from financebench.data import ROOT
from financebench.index import get_collection
from financebench.llm import embed

RERANK_MODEL = "rerank-v5.0-pro"
POOL = 100  # candidates per ranking, and candidates sent to the reranker
KEEP = 30  # chunks the reranker returns
RRF_K = 60
RERANK_GAP_S = 6.5  # Cohere trial keys allow 10 calls per minute
CACHE = ROOT / "data/rag/rerank_cache"

collection = get_collection()
rerank_lock = Lock()


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.lower())


@lru_cache(maxsize=None)
def load_filing(doc_name: str):
    """All chunks of one filing, plus a BM25 index over them."""
    d = collection.get(where={"doc_name": doc_name}, include=["documents", "metadatas"])
    return d["ids"], d["documents"], d["metadatas"], BM25Okapi([tokenize(t) for t in d["documents"]])


def fuse(*rankings: list[str]) -> list[str]:
    """Reciprocal rank fusion: a chunk scores 1 / (RRF_K + rank) in each ranking it appears in."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, 1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (RRF_K + rank)
    return sorted(scores, key=scores.get, reverse=True)


def rerank(query: str, ids: list[str], texts: list[str]) -> tuple[list, float]:
    """Returns ([(index, score), ...] best first, seconds). Cached on disk: Cohere calls are rate limited."""
    key = hashlib.sha1("|".join([RERANK_MODEL, query, str(KEEP), *ids]).encode()).hexdigest()
    path = CACHE / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text()), 0.0
    client = cohere.ClientV2(api_key=os.environ["COHERE_API_KEY"])
    with rerank_lock:
        start = time.perf_counter()
        response = client.rerank(model=RERANK_MODEL, query=query, documents=texts, top_n=KEEP)
        seconds = time.perf_counter() - start
        time.sleep(RERANK_GAP_S)
    order = [(r.index, r.relevance_score) for r in response.results]
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(order))
    return order, seconds


def retrieve(query: str, doc_name: str) -> tuple[list[dict], dict[str, float], float]:
    """Returns (best KEEP chunks, seconds per stage, embedding cost)."""
    ids, texts, metas, bm25 = load_filing(doc_name)
    position = {chunk_id: i for i, chunk_id in enumerate(ids)}
    n = min(POOL, len(ids))

    t0 = time.perf_counter()
    vectors, cost = embed([query])
    t1 = time.perf_counter()
    dense = collection.query(query_embeddings=vectors, n_results=n, where={"doc_name": doc_name}, include=[])["ids"][0]
    t2 = time.perf_counter()
    keyword = [ids[i] for i in np.argsort(-bm25.get_scores(tokenize(query)))[:n]]
    t3 = time.perf_counter()

    candidates = [position[c] for c in fuse(dense, keyword)[:POOL]]
    order, rerank_s = rerank(query, [ids[i] for i in candidates], [texts[i] for i in candidates])
    hits = [{"id": ids[candidates[i]], "pages": [int(p) for p in metas[candidates[i]]["pages"].split(",")],
             "rerank_score": round(score, 4), "text": texts[candidates[i]]} for i, score in order]
    return hits, {"embed": t1 - t0, "dense": t2 - t1, "bm25": t3 - t2, "rerank": rerank_s}, cost

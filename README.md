# RAG for SEC filings, measured against full context

Question answering over 84 SEC filings and earnings releases, evaluated on the 150 expert-written questions of [FinanceBench](https://github.com/patronus-ai/financebench). It asks one question: **how close can retrieval get to putting the whole filing in the prompt, and at what cost?**

## Results

All systems use the same model (`gpt-6.2-sol`, medium effort) on the same 150 questions.

| System | Correct (95% CI) | Cost / question |
|---|---|---|
| Closed book (no document) | 56.7% (49-65%) | $0.003 |
| RAG, top 10 chunks | 68.7% (61-76%) | $0.013 |
| **RAG, top 30 chunks** | **75.3% (68-82%)** | **$0.025** |
| Full context (whole filing) | 77.3% (71-83%) | $0.244 |

RAG gets within 2 points of full context at about a tenth of the cost. Median latency is about the same (5-6 s). More detail: [reports/results.md](reports/results.md).

**What moved the number:** going from 10 to 30 chunks. Page recall@10 was already 0.89, but financial statements are split across several chunks, and the chunk with the needed row often ranked 14-30 while another chunk of the same page was in the top 10.

## How it works

```
PDF -> Docling parse -> 512-token chunks (tables as markdown) -> embeddings + metadata in Chroma
question -> filter to the filing -> dense + BM25 -> rank fusion -> Cohere rerank -> top 30 -> LLM -> answer with page citations
```

| File (`src/financebench/`) | What it does |
|---|---|
| `download.py`, `parse.py` | Get the PDFs and parse them with Docling |
| `index.py` | Chunk and embed every filing |
| `retrieve.py` | Hybrid search and reranking within one filing |
| `run.py` | Answer the questions with `closed_book`, `full_context` or `rag` |
| `grade.py` | Label answers: code for plain numbers, an LLM judge for the rest |
| `report.py`, `view.py` | Results table, and an HTML page to read answers next to the gold |
| `data.py`, `llm.py`, `schemas.py` | Shared paths, model settings and output formats |
| `split.py` | How the dev/test split (by company) was made |

## Run it

Needs [uv](https://docs.astral.sh/uv/), an OpenAI key and a Cohere key.

```bash
uv sync
cp .env.example .env      # then add your keys
make data index           # download, parse, chunk, embed
make run grade report     # RAG; add SYSTEM=closed_book or SYSTEM=full_context for the others
```

`full_context` costs about $37 for all 150 questions. To try a few questions first: `uv run python -m financebench.run rag --limit 5 --name try`.

## Limitations

- The filing is known in advance: retrieval is filtered to the document named by the benchmark.
- The top-30 setting was chosen using all 150 questions, so the test split is not a clean holdout for it.
- The LLM judge has not been checked against human labels.
- The numeric check is strict about rounding (8.738 against a gold of 8.70 counts as wrong). With the judge alone, RAG scores 81.3% and full context 82.0%.

`docs/BUILD_LOG.md` is the working log, including experiments whose code is no longer in the repo.

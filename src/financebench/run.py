"""Answer all 150 questions with one system and save the answers to runs/<name>.jsonl.

  closed_book    question only, no document
  full_context   the whole filing in the prompt
  rag            the best chunks of the filing (--top-k, default 30)

Questions already in the file are skipped, so a stopped or partly failed run can simply be restarted.
Run: python -m financebench.run rag [--top-k 10] [--limit 5] [--name my_run]"""
import argparse
import time
from concurrent.futures import ThreadPoolExecutor

from financebench.data import PARSED, RUNS, append_jsonl, load_questions, read_jsonl
from financebench.llm import EFFORT, MODEL, client, llm_cost
from financebench.schemas import ClosedBookAnswer, FinalAnswer, RunRecord

NUMBERS = ("If you compute something, put the expression in calculation. "
           "For numeric answers, also fill answer_value (a number) and answer_unit.")
CITE = "For every fact you use, add an evidence item with the exact verbatim quote and its page. "
INSTRUCTIONS = {
    "closed_book": "Answer the question from your own knowledge only. No documents are provided. "
                   "If you do not know the answer, set found=false and say so; do not invent figures. " + NUMBERS,
    "full_context": "Answer the question using ONLY the filing text below. Pages are labeled [page N]. "
                    "Set found=false if the filing does not contain the answer. " + CITE + NUMBERS,
    "rag": "Answer the question using ONLY the filing excerpts below. Each excerpt is labeled with its document and page. "
           "Set found=false if the excerpts do not contain the answer. " + CITE + NUMBERS,
}
# One filing is ~115K tokens, so full_context goes one at a time to stay under 1M tokens per minute.
WORKERS = {"closed_book": 8, "full_context": 1, "rag": 8}


def load_filing_text(doc_name: str) -> str:
    n_pages = len(list((PARSED / doc_name).glob("page_*.md")))
    return "\n\n".join(f"[page {n}]\n{(PARSED / doc_name / f'page_{n}.md').read_text()}" for n in range(1, n_pages + 1))


def format_chunk(doc_name: str, chunk: dict) -> str:
    first, last = chunk["pages"][0], chunk["pages"][-1]
    pages = f"page {first}" if first == last else f"pages {first}-{last}"
    return f"[doc {doc_name}, {pages}]\n{chunk['text']}"


def answer(q: dict, system: str, top_k: int) -> RunRecord:
    hits, timings, cost = [], {}, 0.0
    if system == "closed_book":
        prompt = q["question"]
    elif system == "full_context":
        prompt = f"<filing>\n{load_filing_text(q['doc_name'])}\n</filing>\n\nQuestion: {q['question']}"
    else:
        from financebench.retrieve import retrieve  # imported here: only RAG needs the index
        hits, timings, cost = retrieve(q["question"], q["doc_name"])
        prompt = "\n\n".join(format_chunk(q["doc_name"], h) for h in hits[:top_k]) + f"\n\nQuestion: {q['question']}"

    start = time.perf_counter()
    response = client.responses.parse(
        model=MODEL, instructions=INSTRUCTIONS[system], input=prompt, reasoning={"effort": EFFORT}, store=False,
        text_format=ClosedBookAnswer if system == "closed_book" else FinalAnswer)
    timings["llm"] = time.perf_counter() - start

    usage = response.usage
    cached = usage.input_tokens_details.cached_tokens
    return RunRecord(
        id=q["id"], split=q["split"], system=system, question=q["question"], **response.output_parsed.model_dump(),
        retrieved=[{k: h[k] for k in ("id", "pages", "rerank_score")} for h in hits], timings=timings, model=response.model,
        tokens_in=usage.input_tokens, tokens_out=usage.output_tokens, cached_tokens=cached,
        cost=cost + llm_cost(usage.input_tokens, cached, usage.output_tokens), latency_s=sum(timings.values()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("system", choices=INSTRUCTIONS)
    parser.add_argument("--top-k", type=int, default=30, help="chunks given to the LLM (rag only, at most 30)")
    parser.add_argument("--limit", type=int, help="answer only the first N questions")
    parser.add_argument("--name", help="output name (default: the system name)")
    args = parser.parse_args()

    path = RUNS / f"{args.name or args.system}.jsonl"
    done = {r["id"] for r in read_jsonl(path)}
    todo = [q for q in load_questions()[:args.limit] if q["id"] not in done]
    print(f"{path.name}: {len(done)} done, {len(todo)} to run")

    def work(q):
        try:
            return answer(q, args.system, args.top_k)
        except Exception as e:
            print(f"{q['id']} FAILED {e!r}", flush=True)

    total, failed = 0.0, 0
    with ThreadPoolExecutor(WORKERS[args.system]) as pool:
        for record in pool.map(work, todo):
            if record is None:
                failed += 1
                continue
            append_jsonl(path, record.model_dump())
            total += record.cost
            print(f"{record.id} ${record.cost:.4f} {record.latency_s:.1f}s found={record.found}", flush=True)
    print(f"cost ${total:.2f}, {failed} failed" + (" (run again to retry them)" if failed else ""))


if __name__ == "__main__":
    main()

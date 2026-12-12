"""Paths and JSONL helpers shared by every script."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PDFS = ROOT / "data/pdfs"
PARSED = ROOT / "data/parsed/docling"
RUNS = ROOT / "runs"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(row) + "\n")


def load_questions() -> list[dict]:
    """All 150 questions, each with `id`, its dev/test `split` and 1-based `gold_pages`."""
    split = {q["financebench_id"]: name for name in ("dev", "test") for q in read_jsonl(ROOT / f"data/splits/{name}.jsonl")}
    questions = read_jsonl(ROOT / "data/questions.jsonl")
    for q in questions:
        q["id"] = q["financebench_id"]
        q["split"] = split[q["id"]]
        q["gold_pages"] = {e["evidence_page_num"] + 1 for e in q["evidence"]}  # FinanceBench pages are 0-based
    return questions

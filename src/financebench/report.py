"""Compare graded runs: accuracy, cost, latency and retrieval. Prints and saves reports/results.md.
Run: python -m financebench.report [run names, default: every graded run]"""
import random
import sys
from statistics import mean, median

from financebench.data import ROOT, RUNS, load_questions, read_jsonl


def bootstrap_ci(flags: list[bool], samples: int = 2000) -> tuple[float, float]:
    """95% confidence interval for the mean, by resampling the questions."""
    rng = random.Random(0)
    means = sorted(mean(rng.choices(flags, k=len(flags))) for _ in range(samples))
    return means[int(0.025 * samples)], means[int(0.975 * samples)]


def page_recall(record: dict, gold_pages: set[int], k: int) -> float:
    """Share of the gold pages covered by the top k chunks."""
    found = {page for chunk in record["retrieved"][:k] for page in chunk["pages"]}
    return len(gold_pages & found) / len(gold_pages)


def main():
    questions = {q["id"]: q for q in load_questions()}
    names = sys.argv[1:] or sorted(p.stem for p in (RUNS / "grades").glob("*.jsonl"))
    types = sorted({q["question_type"] for q in questions.values()})

    results = ["| Run | Correct (95% CI) | Judge only | Refused | Cost / question | Median latency |", "|---|---|---|---|---|---|"]
    by_slice = ["| Run | " + " | ".join(types) + " | dev | test |", "|---" * (len(types) + 3) + "|"]
    retrieval = ["| Run | Recall@10 | Recall@30 |", "|---|---|---|"]
    for name in names:
        records = read_jsonl(RUNS / f"{name}.jsonl")
        grades = {g["id"]: g for g in read_jsonl(RUNS / f"grades/{name}.jsonl")}
        correct = {i: g["label"] == "correct" for i, g in grades.items()}
        low, high = bootstrap_ci(list(correct.values()))
        judged = mean(g["judge_label"] == "correct" for g in grades.values())
        refused = sum(g["label"] == "refused" for g in grades.values())
        results.append(f"| {name} | {mean(correct.values()):.1%} ({low:.0%}-{high:.0%}) | {judged:.1%} | {refused} "
                       f"| ${mean(r['cost'] for r in records):.4f} | {median(r['latency_s'] for r in records):.1f}s |")

        slices = [[correct[i] for i in correct if questions[i]["question_type"] == t] for t in types]
        slices += [[correct[i] for i in correct if questions[i]["split"] == s] for s in ("dev", "test")]
        by_slice.append(f"| {name} | " + " | ".join(f"{mean(s):.1%}" if s else "-" for s in slices) + " |")

        if records[0]["retrieved"]:
            at_k = [mean(page_recall(r, questions[r["id"]]["gold_pages"], k) for r in records) for k in (10, 30)]
            retrieval.append(f"| {name} | {at_k[0]:.2f} | {at_k[1]:.2f} |")

    text = "\n".join(["# Results", "", "Refusals count as not correct. \"Judge only\" uses the LLM judge for numeric answers too.", "",
                      *results, "", "## Accuracy by question type and split", "", *by_slice, "",
                      "## Retrieval (share of gold pages found in the top k chunks)", "", *retrieval, ""])
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports/results.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()

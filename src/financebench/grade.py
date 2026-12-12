"""Label every answer in a run as correct, incorrect or refused, and save to runs/grades/<name>.jsonl.

  found=False           -> refused
  gold is a bare number -> compared in code with the gold value
  anything else         -> an LLM judge, which is not told which system wrote the answer

The judge also labels the numeric answers (`judge_label`), as a check on the code.
Run: python -m financebench.grade rag [more run names]"""
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import Literal

from pydantic import BaseModel

from financebench.data import RUNS, append_jsonl, load_questions, read_jsonl
from financebench.llm import JUDGE_MODEL, client

BARE_NUMBER = re.compile(r"-?\$?\s?[\d,]+(\.\d+)?%?")
UNITS = {"thousand": 1e3, "million": 1e6, "billion": 1e9}

JUDGE_INSTRUCTIONS = (
    "You grade an answer to a financial-filing question against a gold answer. You see the question, the gold answer with "
    "its justification, and one candidate answer. You do not know how the candidate was produced.\n"
    "Labels:\n"
    "- correct: the candidate reaches the same conclusion as the gold answer. Numbers must match the gold after rounding "
    "(for example 1,577 vs 1577.0, or 12.3% vs 12.34%) and use compatible units. Extra correct detail is fine. For yes/no or "
    "judgement questions, the candidate must give the same verdict and a reasonable basis.\n"
    "- incorrect: it gives a different number or conclusion, contradicts the gold, answers a different question, or omits the "
    "key content the gold requires.\n"
    "- refused: it says it cannot answer, does not know, or the information is not available, without committing to an answer.\n"
    "Judge against the gold answer, not against your own knowledge. Give a one-sentence reason."
)


class Verdict(BaseModel):
    label: Literal["correct", "incorrect", "refused"]
    reason: str


def unit_in(text: str) -> float | None:
    """'USD millions' -> 1e6. None if no unit word is present."""
    return next((scale for word, scale in UNITS.items() if word in text.lower()), None)


def is_number(gold: str) -> bool:
    return bool(BARE_NUMBER.fullmatch(gold.strip()))


def numeric_label(value: float, unit: str, gold: str, question: str) -> str | None:
    """Correct if the value equals the gold after rounding to the gold's decimals. None if the units are unclear."""
    number = re.sub(r"[$,%\s]", "", gold)
    decimals = len(number.partition(".")[2])
    gold_scale, value_scale = unit_in(question), unit_in(unit)
    value_is_percent = "%" in unit or "percent" in unit.lower()

    if "%" in gold:
        comparable = value_scale is None
    elif "$" in gold or gold_scale:  # money, in the unit the question asks for
        comparable = not value_is_percent
        if value_scale:
            value = value * value_scale / (gold_scale or 1)
    else:  # plain ratio
        comparable = value_scale is None
        if value_is_percent:
            value = value / 100

    if comparable and abs(value - float(number)) <= 0.5 * 10 ** -decimals + 1e-9:
        return "correct"
    if comparable and "$" in gold and not gold_scale and not value_scale:
        return None
    return "incorrect"


def judge(q: dict, answer: str) -> Verdict:
    return client.responses.parse(
        model=JUDGE_MODEL, instructions=JUDGE_INSTRUCTIONS, reasoning={"effort": "low"}, store=False, text_format=Verdict,
        input=f"Question: {q['question']}\n\nGold answer: {q['answer']}\nGold justification: {q.get('justification') or ''}"
              f"\n\nCandidate answer: {answer}").output_parsed


def grade(record: dict, q: dict) -> dict:
    numeric = is_number(q["answer"])
    label, method = None, "judge"
    if not record["found"]:
        label, method = "refused", "found_flag"
    elif numeric and record["answer_value"] is not None:
        label = numeric_label(record["answer_value"], record["answer_unit"] or "", q["answer"], q["question"])
        method = "code" if label else "judge"

    verdict = judge(q, record["answer"]) if numeric or label is None else None
    return {"id": record["id"], "label": label or verdict.label, "method": method,
            "judge_label": verdict.label if verdict else label, "reason": verdict.reason if verdict else ""}


def main():
    questions = {q["id"]: q for q in load_questions()}
    for name in sys.argv[1:]:
        path = RUNS / f"grades/{name}.jsonl"
        done = {g["id"] for g in read_jsonl(path)}
        todo = [r for r in read_jsonl(RUNS / f"{name}.jsonl") if r["id"] not in done]
        with ThreadPoolExecutor(8) as pool:
            for row in pool.map(lambda r: grade(r, questions[r["id"]]), todo):
                append_jsonl(path, row)
        print(f"{name}: graded {len(todo)}, {len(done)} already done")


if __name__ == "__main__":
    main()

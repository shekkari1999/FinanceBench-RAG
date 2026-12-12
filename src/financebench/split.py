"""Split the questions into dev and test BY COMPANY, so no company appears in both.
Run: python -m financebench.split"""
import json
import random
from collections import Counter

from financebench.data import ROOT, read_jsonl

TEST_SIZE = 45
SEED = 42


def main():
    questions = read_jsonl(ROOT / "data/questions.jsonl")
    per_company = Counter(q["company"] for q in questions)
    companies = sorted(per_company)
    random.Random(SEED).shuffle(companies)

    test_companies, count = set(), 0
    for company in companies:
        if count >= TEST_SIZE:
            break
        test_companies.add(company)
        count += per_company[company]

    out = ROOT / "data/splits"
    out.mkdir(parents=True, exist_ok=True)
    for name, in_test in (("dev", False), ("test", True)):
        rows = [q for q in questions if (q["company"] in test_companies) == in_test]
        (out / f"{name}.jsonl").write_text("".join(json.dumps(q) + "\n" for q in rows))
        print(name, len(rows))


if __name__ == "__main__":
    main()

import re
from financebench.data_utils import ROOT, load_questions

dev = load_questions(ROOT / 'data/splits/dev.jsonl')
num = re.compile(r'\d[\d,]*\.?\d*')

rows = []
for q in dev:
    for ev in q['evidence']:
        page = ev['evidence_page_num'] + 1
        md = (ROOT / f"data/parsed/docling/{ev['doc_name']}/page_{page}.md").read_text()
        gold_nums = set(num.findall(ev['evidence_text']))
        missing = {n for n in gold_nums if n not in md}
        rows.append((q['financebench_id'], ev['doc_name'], page, len(gold_nums), len(missing), missing))

bad = [r for r in rows if r[4] > 0]
print(len(rows), 'evidence items;', len(bad), 'with missing numbers')
for r in bad:
    print(r)
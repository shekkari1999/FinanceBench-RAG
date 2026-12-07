from financebench.data_utils import ROOT, load_questions

dev = load_questions(ROOT / 'data/splits/dev.jsonl')

gold = set()
for q in dev:
    for ev in q['evidence']:
        gold.add((ev['doc_name'], ev['evidence_page_num'] + 1))
#print(len(gold), 'gold (doc, page) pairs')
#print(gold)

bad = {

('AMERICANEXPRESS_2022_10K', 254),
('CORNING_2020_10K', 64),
('CORNING_2020_10K', 83),
('GENERALMILLS_2022_10K', 116),
('GENERALMILLS_2022_10K', 126),
('JPMORGAN_2021Q1_10Q', 67),
('JPMORGAN_2022Q2_10Q', 76),
('Pfizer_2023Q2_10Q', 53)

}

hits = gold & bad 
print(len(hits), 'overlap:', hits)

print(sorted(bad)[:3])
print(sorted(gold)[:3])
print(all((ROOT/f'data/parsed/docling/{d}/page_{p}.md').exists() for d, p in gold))
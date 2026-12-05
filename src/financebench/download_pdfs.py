import json
import os
import urllib.request

records = []
with open('/Users/shekkari/FinanceBench/financebench_merged.jsonl') as f:
    for line in f:
        records.append(json.loads(line))

doc_names = []
for record in records:
    doc_names.append(record['doc_name'])

## remove any duplicates
doc_names = set(doc_names)


## download 
os.makedirs('data/pdfs', exist_ok=True)
for name in doc_names:
    url = f'https://raw.githubusercontent.com/patronus-ai/financebench/main/pdfs/{name}.pdf'
    urllib.request.urlretrieve(url, f'data/pdfs/{name}.pdf')



from financebench.data_utils import load_records
import os 
import json
import random
from collections import Counter
records = load_records('data/questions.jsonl')
## split data

## we have a list of companies and we need to add 45 questions 
company_counts = Counter(r['company'] for r in records)
#print(company_counts)
companies = sorted(company_counts)
#print(companies)
random.Random(42).shuffle(companies)
testset = []
count = 0
#print(company_counts['Amazon'])
for company in (companies):
    if count >= 45:
        break
    else:
        testset.append(company)
        count += company_counts[company]

test = [r for r in records if r['company'] in testset]
dev = [r for r in records if r['company'] not in testset]

#print(len(dev), len(test))
#print(Counter(r['question_type'] for r in dev))
#print(Counter(r['question_type'] for r in test))


os.makedirs('data/splits', exist_ok = True)
for name, rows in  [('dev', dev), ('test', test)]:
    with open(f'data/splits/{name}.jsonl', 'w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')


from financebench.data_utils import load_questions, ROOT
import json
import random
from collections import Counter
questions = load_questions(ROOT/'data/questions.jsonl')
## split data

## we have a list of companies and we need to add 45 questions 
company_counts = Counter(q['company'] for q in questions)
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

test = [q for q in questions if q['company'] in testset]
dev = [q for q in questions if q['company'] not in testset]

#print(len(dev), len(test))
#print(Counter(r['question_type'] for r in dev))
#print(Counter(r['question_type'] for r in test))

split_dir = ROOT / 'data/splits'
split_dir.makedir(parents = True, exist_ok = True)
for name, rows in  [('dev', dev), ('test', test)]:
    with open(split_dir/f'{name}.jsonl', 'w') as f:
        for q in rows:
            f.write(json.dumps(q) + '\n')


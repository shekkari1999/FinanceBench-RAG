import json
from pathlib import Path 
ROOT = Path(__file__).resolve().parents[2]

def load_questions(path):
    records = []
    with open(path) as f:
        for line in f:
            records.append(json.loads(line))
    return records

# print(Path(__file__).resolve().parents[2])
# print(Path(__file__))
# print(ROOT)

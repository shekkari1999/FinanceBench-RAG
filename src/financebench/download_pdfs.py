"""
Helps download pdfs 
"""
import json
import os
import urllib.request
from financebench.data_utils import ROOT, load_questions
from pathlib import Path


questions = load_questions(ROOT/'data/questions.jsonl')
doc_names = {q['doc_name'] for q in questions}

## download 
os.makedirs('data/pdfs', exist_ok=True)
for name in doc_names:
    url = f'https://raw.githubusercontent.com/patronus-ai/financebench/main/pdfs/{name}.pdf'
    urllib.request.urlretrieve(url, f'data/pdfs/{name}.pdf')



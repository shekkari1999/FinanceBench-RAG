from pathlib import Path 
from pypdf import PdfReader

pages = []
for path in Path('data/pdfs').glob('*pdf'):
    pages.append(len(PdfReader(path).pages))

print(sum(pages)/len(pages))
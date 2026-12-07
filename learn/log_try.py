from docling.document_converter import DocumentConverter
from financebench.data_utils import ROOT
converter = DocumentConverter()

result = converter.convert('/Users/shekkari/FinanceBench/data/pdfs/3M_2018_10K.pdf', page_range=(1, 3))
doc = result.document

out = ROOT/ 'data/parsed/test'

out.mkdir(parents=True, exist_ok=True)
for n in doc.pages:
    md = doc.export_to_markdown(page_no=n)
    (out/f'page_{n}.md').write_text(md)
print(len(doc.pages), len(list(out.glob('page_*.md'))))
# print(doc.pages)
# print(list(doc.pages)[:5])

# print(doc.export_to_markdown(page_no=2)[:300])
 
# write the result 

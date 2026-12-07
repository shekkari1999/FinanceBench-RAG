from docling.document_converter import DocumentConverter
from financebench.data_utils import ROOT 

pdf = ROOT / 'data/pdfs/3M_2018_10K.pdf'

result = DocumentConverter().convert(pdf, page_range=(60,60))
print(result.document.export_to_markdown())
doc = result.document
print(len)
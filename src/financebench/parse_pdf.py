import time
from docling.document_converter import DocumentConverter
from financebench.data_utils import ROOT 
import logging 

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(name)s | %(message)s',
    handlers=[logging.FileHandler(ROOT / 'parse.log'), logging.StreamHandler()],
    force=True,
)
log = logging.getLogger('parse')
OUT_DIR = ROOT/'data/parsed/docling'
converter = DocumentConverter()


for pdf in sorted((ROOT/'data/pdfs').glob('*.pdf')):

    #doc = converter.convert(pdf)
    out = OUT_DIR / pdf.stem
    done = out/'done'
    if done.exists():
        log.info('SKIP %s', pdf.stem)
        continue
    out.mkdir(parents=True, exist_ok=True)
    log.info('START %s', pdf.stem)
    start = time.perf_counter()
    try:
        doc = converter.convert(pdf).document
        doc.save_as_json(out / 'doc.json')
        for n in doc.pages:  # keys are 1-based ints
            (out / f'page_{n}.md').write_text(doc.export_to_markdown(page_no=n), encoding='utf-8')
        done.touch()
        log.info('DONE %s %d pages %.1fs', pdf.stem, len(doc.pages), time.perf_counter() - start)
    except Exception:
        log.exception('FAILED %s', pdf.stem)


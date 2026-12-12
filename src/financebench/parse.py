"""Parse every PDF with Docling into doc.json (structure) and page_<n>.md (text).
Finished documents are skipped. Run: python -m financebench.parse"""
import time

from docling.document_converter import DocumentConverter

from financebench.data import PARSED, PDFS


def main():
    converter = DocumentConverter()
    for pdf in sorted(PDFS.glob("*.pdf")):
        out = PARSED / pdf.stem
        if (out / "done").exists():
            continue
        out.mkdir(parents=True, exist_ok=True)
        start = time.perf_counter()
        try:
            doc = converter.convert(pdf).document
            doc.save_as_json(out / "doc.json")
            for n in doc.pages:  # 1-based page numbers
                (out / f"page_{n}.md").write_text(doc.export_to_markdown(page_no=n))
            (out / "done").touch()  # written last, so a crash means the document is redone
            print(f"{pdf.stem}: {len(doc.pages)} pages in {time.perf_counter() - start:.0f}s")
        except Exception as e:
            print(f"{pdf.stem}: FAILED {e!r}")


if __name__ == "__main__":
    main()

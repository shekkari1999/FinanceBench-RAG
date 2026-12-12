"""Download the filings the questions refer to. Run: python -m financebench.download"""
import urllib.request

from financebench.data import PDFS, load_questions

URL = "https://raw.githubusercontent.com/patronus-ai/financebench/main/pdfs/{}.pdf"


def main():
    PDFS.mkdir(parents=True, exist_ok=True)
    for name in sorted({q["doc_name"] for q in load_questions()}):
        path = PDFS / f"{name}.pdf"
        if not path.exists():
            print("downloading", name)
            urllib.request.urlretrieve(URL.format(name), path)


if __name__ == "__main__":
    main()

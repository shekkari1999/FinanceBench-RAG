.PHONY: download check split data

download:
	uv run src/financebench/download_pdfs.py

check:
	uv run src/financebench/check_pdfs.py

split:
	uv run src/financebench/split_data.py

data: download check

.PHONY: data index run grade report

# Download the 84 filings and parse them (about 2 hours)
data:
	uv run python -m financebench.download
	uv run python -m financebench.parse

# Chunk and embed (about $1.30)
index:
	uv run python -m financebench.index

# Answer all 150 questions with RAG (about $4). Other systems: make run SYSTEM=closed_book
SYSTEM ?= rag
run:
	uv run python -m financebench.run $(SYSTEM)

grade:
	uv run python -m financebench.grade $(SYSTEM)

report:
	uv run python -m financebench.report
	uv run python -m financebench.view

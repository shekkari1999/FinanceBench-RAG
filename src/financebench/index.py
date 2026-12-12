"""Chunk every parsed filing and embed the chunks into one Chroma collection with metadata.
Finished documents are skipped. Run: python -m financebench.index"""
import json

import chromadb
import tiktoken
from docling_core.transforms.chunker.hierarchical_chunker import ChunkingDocSerializer, ChunkingSerializerProvider
from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
from docling_core.transforms.chunker.tokenizer.openai import OpenAITokenizer
from docling_core.transforms.serializer.markdown import MarkdownTableSerializer
from docling_core.types.doc import DoclingDocument
from docling_core.types.doc.document import RichTableCell

from financebench.data import PARSED, ROOT, load_questions
from financebench.llm import EMBED_MODEL, embed

MAX_TOKENS = 512
BATCH = 128
CHUNKS = ROOT / "data/rag/chunks"


def get_collection():
    client = chromadb.PersistentClient(path=str(ROOT / "data/rag/chroma"))
    return client.get_or_create_collection("financebench_512", metadata={"hnsw:space": "cosine"})


class TableSerializer(MarkdownTableSerializer):
    """Markdown tables where a cell spanning several columns is written once.
    Docling's default repeats its text in every column it covers."""

    def serialize(self, *, item, doc_serializer, doc, **kwargs):
        item = item.model_copy(deep=True)
        cells = []
        for c in item.data.table_cells:
            if isinstance(c, RichTableCell) or (c.row_span == 1 and c.col_span == 1):
                cells.append(c)
                continue
            for row in range(c.start_row_offset_idx, c.end_row_offset_idx):
                for col in range(c.start_col_offset_idx, c.end_col_offset_idx):
                    is_first = (row, col) == (c.start_row_offset_idx, c.start_col_offset_idx)
                    cells.append(c.model_copy(update={
                        "text": c.text if is_first else "", "row_span": 1, "col_span": 1,
                        "start_row_offset_idx": row, "end_row_offset_idx": row + 1,
                        "start_col_offset_idx": col, "end_col_offset_idx": col + 1}))
        item.data.table_cells = cells
        return super().serialize(item=item, doc_serializer=doc_serializer, doc=doc, **kwargs)


class SerializerProvider(ChunkingSerializerProvider):
    def get_serializer(self, doc):
        return ChunkingDocSerializer(doc=doc, table_serializer=TableSerializer())


def chunk_document(doc_name: str) -> list[dict]:
    """Split on document structure, at most MAX_TOKENS per chunk, headings prepended. Cached on disk."""
    path = CHUNKS / f"{doc_name}.json"
    if path.exists():
        return json.loads(path.read_text())
    encoding = tiktoken.encoding_for_model(EMBED_MODEL)
    chunker = HybridChunker(tokenizer=OpenAITokenizer(tokenizer=encoding, max_tokens=MAX_TOKENS),
                            serializer_provider=SerializerProvider())
    chunks = []
    for i, chunk in enumerate(chunker.chunk(DoclingDocument.load_from_json(PARSED / doc_name / "doc.json"))):
        items = chunk.meta.doc_items
        text = chunker.contextualize(chunk)
        chunks.append({"i": i, "text": text, "tokens": len(encoding.encode(text)),
                       "pages": sorted({p.page_no for item in items for p in item.prov}) or [0],
                       "has_table": any(item.self_ref.startswith("#/tables/") for item in items),
                       "headings": chunk.meta.headings})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(chunks))
    return chunks


def main():
    collection = get_collection()
    docs = {q["doc_name"]: {k: str(q[k]) for k in ("doc_name", "company", "doc_type", "doc_period", "gics_sector")}
            for q in load_questions()}
    total_cost = 0.0
    for doc_name, doc_meta in sorted(docs.items()):
        chunks = chunk_document(doc_name)
        if len(collection.get(where={"doc_name": doc_name}, include=[])["ids"]) == len(chunks):
            continue
        for start in range(0, len(chunks), BATCH):
            batch = chunks[start:start + BATCH]
            vectors, cost = embed([c["text"] for c in batch])
            total_cost += cost
            collection.upsert(
                ids=[f"{doc_name}::{c['i']}" for c in batch], documents=[c["text"] for c in batch], embeddings=vectors,
                metadatas=[{**doc_meta, "pages": ",".join(map(str, c["pages"])), "tokens": c["tokens"],
                            "has_table": c["has_table"]} for c in batch])
        print(f"{doc_name}: {len(chunks)} chunks", flush=True)
    print(f"{collection.count()} chunks from {len(docs)} documents | embedding cost ${total_cost:.2f}")


if __name__ == "__main__":
    main()

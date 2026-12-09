"""Lab 5, Steps 1-2: load the clinic documents, split them into chunks, embed and store them in Chroma.

The RAG pipeline so far:  load -> split -> embed -> store   (retrieve + generate are in rag_agent.py)

Usage (run from inside lab05/):
    python ingest.py                          # size 500, overlap 100, collection "clinic"
    python ingest.py --size 250               # tuning task: collection "clinic_250"
    python ingest.py --size 1000              # tuning task: collection "clinic_1000"
    python ingest.py --show opening_hours.md  # also print every chunk of one document

Re-running replaces the collection, so an edited document never leaves old chunks
behind (belief revision: replace the outdated document and re-ingest).
"""
import argparse
from pathlib import Path

import chromadb

HERE = Path(__file__).parent
DOCS = HERE / "docs"
DB_PATH = HERE / "db"          # ignored by git (.gitignore: **/db/)


# ---------------------------------------------------------------- Step 1: load and split
def load_docs(folder: Path = DOCS) -> list[dict]:
    """Every .md and .txt file in docs/, with its file name."""
    files = sorted(list(folder.glob("*.md")) + list(folder.glob("*.txt")))
    return [{"source": f.name, "text": f.read_text(encoding="utf-8")} for f in files]


def split(text: str, size: int = 500, overlap: int = 100) -> list[str]:
    """Fixed-size character chunks; each chunk starts `size - overlap` characters after
    the previous one, so the last `overlap` characters are repeated at the start of the
    next chunk and a sentence cut at a boundary still appears whole in one of them.
    A chunk end is moved back to the nearest space so words are not cut in half."""
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    text = text.strip()
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            space = text.rfind(" ", start + size // 2, end)   # don't shrink below half a chunk
            if space != -1:
                end = space
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
        # start the next chunk on a word boundary too
        while start < end and not text[start - 1].isspace():
            start += 1
    return [c for c in chunks if c]


def make_chunks(docs: list[dict], size: int, overlap: int) -> list[dict]:
    """Split every document; each chunk keeps its source file name."""
    chunks = []
    for d in docs:
        for i, text in enumerate(split(d["text"], size, overlap)):
            chunks.append({"source": d["source"], "index": i, "text": text})
    return chunks


# ---------------------------------------------------------------- Step 2: embed and store
def store(chunks: list[dict], name: str) -> chromadb.Collection:
    client = chromadb.PersistentClient(path=str(DB_PATH))
    try:
        client.delete_collection(name)          # start clean: no stale chunks
    except Exception:
        pass
    # Chroma's default embedding model (all-MiniLM-L6-v2) runs locally; no key needed.
    # Cosine distance: 0 = same meaning, larger = less related.
    col = client.get_or_create_collection(name, metadata={"hnsw:space": "cosine"})
    col.upsert(
        ids=[f"{c['source']}-{c['index']}" for c in chunks],
        documents=[c["text"] for c in chunks],
        metadatas=[{"source": c["source"], "chunk": c["index"]} for c in chunks],
    )
    return col


def collection_name(size: int) -> str:
    return "clinic" if size == 500 else f"clinic_{size}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--size", type=int, default=500)
    ap.add_argument("--overlap", type=int, default=100)
    ap.add_argument("--collection", help="default: clinic (size 500) or clinic_<size>")
    ap.add_argument("--show", metavar="FILE", help="print the chunks of this document")
    args = ap.parse_args()
    name = args.collection or collection_name(args.size)

    docs = load_docs()
    chunks = make_chunks(docs, args.size, args.overlap)
    print(f"size={args.size} overlap={args.overlap} collection={name}")
    for d in docs:
        n = sum(1 for c in chunks if c["source"] == d["source"])
        print(f"  {d['source']:<28} {len(d['text']):>5} characters -> {n} chunks")
    if args.show:
        for c in chunks:
            if c["source"] == args.show:
                print(f"\n--- {c['source']}-{c['index']} ({len(c['text'])} chars) ---\n{c['text']}")

    col = store(chunks, name)
    print(col.count(), "chunks stored")


if __name__ == "__main__":
    main()

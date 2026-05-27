"""Read every PDF from data/pdfs/, chunk it, embed it, store in Chroma."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import chromadb
from pypdf import PdfReader

from core.embeddings import embed

PDF_DIR = ROOT / "data" / "pdfs"
CHROMA_DIR = ROOT / "data" / "chroma"
COLLECTION = "hr_policies"

CHUNK_SIZE = 800       # characters
CHUNK_OVERLAP = 120


def read_pdf(path):
    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        text = re.sub(r"[ \t]+", " ", text).strip()
        if text:
            pages.append((i, text))
    return pages


def chunk(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    text = text.strip()
    if len(text) <= size:
        return [text]
    out = []
    i = 0
    while i < len(text):
        out.append(text[i:i + size])
        i += size - overlap
    return out


def main():
    pdfs = sorted(PDF_DIR.glob("*.pdf"))
    if not pdfs:
        print(f"No PDFs found in {PDF_DIR}. Drop policy PDFs there and rerun.")
        return

    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    # Wipe and rebuild — these collections are tiny.
    try:
        client.delete_collection(COLLECTION)
    except Exception:
        pass
    coll = client.create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})

    docs, metas, ids = [], [], []
    for pdf in pdfs:
        print(f"reading {pdf.name}")
        for page_no, text in read_pdf(pdf):
            for j, c in enumerate(chunk(text)):
                docs.append(c)
                metas.append({"source": pdf.name, "page": page_no})
                ids.append(f"{pdf.stem}-p{page_no}-c{j}")

    if not docs:
        print("No extractable text in the PDFs.")
        return

    print(f"embedding {len(docs)} chunks...")
    # Encode in batches so memory stays sensible on larger PDF sets.
    batch = 64
    for i in range(0, len(docs), batch):
        sl = slice(i, i + batch)
        coll.add(documents=docs[sl], metadatas=metas[sl],
                 embeddings=embed(docs[sl]), ids=ids[sl])
    print(f"done. collection size = {coll.count()}")


if __name__ == "__main__":
    main()

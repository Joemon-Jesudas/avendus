"""RAG over the policy PDF collection."""
from pathlib import Path
import chromadb

from core.embeddings import embed
from core.llm import chat

CHROMA_DIR = Path(__file__).resolve().parent.parent / "data" / "chroma"
COLLECTION = "hr_policies"
TOP_K = 5

_client = None


def _collection():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return _client.get_collection(COLLECTION)


def retrieve(question, k=TOP_K):
    coll = _collection()
    res = coll.query(query_embeddings=embed(question), n_results=k)
    docs = res["documents"][0]
    metas = res["metadatas"][0]
    out = []
    for d, m in zip(docs, metas):
        out.append({"text": d, "source": m.get("source"), "page": m.get("page")})
    return out


SYSTEM = """You answer HR policy questions using ONLY the supplied context snippets.
- Quote or paraphrase the policy faithfully. Do not invent rules.
- If the context does not cover the question, say so plainly.
- Cite sources at the end as: [source.pdf p.X].
"""


def answer(question, contexts=None):
    if contexts is None:
        contexts = retrieve(question)
    if not contexts:
        return "I couldn't find anything in the policy documents about that.", []

    context_block = "\n\n".join(
        f"[{i+1}] ({c['source']} p.{c['page']})\n{c['text']}"
        for i, c in enumerate(contexts)
    )
    msg = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Context:\n{context_block}\n\nQuestion: {question}"},
    ]
    return chat(msg, temperature=0.1), contexts

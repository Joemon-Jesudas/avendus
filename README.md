# HR & Ops Assistant

Internal AI assistant that answers HR questions from two sources:

- **Policy PDFs** (handbook, leave policy, benefits) via RAG over ChromaDB
- **HR database** (employees, leave balances, check-ins) via text-to-SQL on SQLite

The router classifies each query as `pdf`, `sql`, or `both` and pulls from the
right source(s) before the LLM composes a final answer.

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then add your Groq API key
```

## Initialise data

```bash
python scripts/init_db.py            # creates SQLite DB + seed rows
# drop policy PDFs into data/pdfs/ then:
python scripts/ingest_pdfs.py        # builds the Chroma index
```

## Run

```bash
streamlit run app.py
```

## Layout

```
app.py                  Streamlit UI
agents/
  router.py             classifies query: pdf / sql / both
  rag.py                retrieval + answering over policy PDFs
  sql_agent.py          NL -> SQL -> result -> NL
  synthesizer.py        merges RAG + SQL answers for cross-source queries
core/
  llm.py                Groq client
  embeddings.py         sentence-transformers wrapper
  db.py                 SQLite helpers
scripts/
  init_db.py            schema + seed
  ingest_pdfs.py        PDF -> chunks -> Chroma
data/
  pdfs/                 source policy PDFs
  hr.db                 SQLite (gitignored)
  chroma/               vector store (gitignored)
```

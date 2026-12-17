# RAG End to End

Upload your documents, ask questions in plain English, and get answers grounded in the retrieved text.

Built with FastAPI, ChromaDB, sentence-transformers, LangChain and an LLM served through OpenRouter, with a single-file HTML frontend.

## Features

- **Multi-file upload** of PDF, DOCX, TXT and Markdown, with a per-file success or error report
- **File validation:** extension allow-list, magic-byte check for PDF and DOCX, UTF-8 check for text files, and filename sanitising
- **Duplicate detection:** documents are identified by the SHA-256 hash of their content, so the same file is not indexed twice
- **Retrieval with a keyword fallback:** vector search first; if no chunk is within cosine distance 0.8, BM25 and vector rankings are merged with Reciprocal Rank Fusion
- **Grounded prompt:** the model is told to answer only from the retrieved context, cite chunks, and treat document text as data rather than instructions

## How it works

```mermaid
flowchart LR
    subgraph Ingestion
        A[Upload] --> B[Validate] --> C[Hash] --> D[Load] --> E[Chunk] --> F[Embed] --> G[(ChromaDB)]
    end
    subgraph Query
        Q[Question] --> R[Vector search]
        R -->|match within 0.8| P[Prompt]
        R -->|no match| H[BM25 + vector fusion] --> P
        P --> L[LLM via OpenRouter] --> Ans[Answer]
    end
    G --> R
    G --> H
```

## Tech stack

| Layer | Choice |
| --- | --- |
| API | FastAPI, Uvicorn |
| Vector store | ChromaDB (persistent, cosine distance) |
| Embeddings | `all-MiniLM-L6-v2`, runs locally |
| Chunking | LangChain `RecursiveCharacterTextSplitter` |
| Keyword search | `rank-bm25` |
| LLM | OpenRouter, default `liquid/lfm-3-1.7b:free` |
| Frontend | Static HTML, CSS and JavaScript |
| Packaging | uv, Python 3.12+ |

## Getting started

### Prerequisites

- [uv](https://docs.astral.sh/uv/)
- An [OpenRouter](https://openrouter.ai/) API key
- Internet access on first run, to download the embedding model

### Install

```bash
git clone https://github.com/Vikash9570/Rag_Project_self.git
cd Rag_Project_self
uv sync
```

Create a `.env` file in the project root:

```env
OPENROUTER_API_KEY=your-key-here
```

### Run

From the project root:

```bash
uv run uvicorn backend.app.main:app --reload
```

- Health check: <http://localhost:8000/health>
- Interactive API docs: <http://localhost:8000/docs>
- UI: open `frontend/index.html` in a browser and keep "Demo mode" unticked

> Your question and the retrieved document chunks are sent to OpenRouter. Do not upload confidential files.

## Configuration

Set any of these in `.env`. Defaults are in `backend/app/config.py`.

| Variable | Default | Purpose |
| --- | --- | --- |
| `OPENROUTER_API_KEY` | required | LLM access |
| `LLM_MODEL` | `liquid/lfm-3-1.7b:free` | OpenRouter model id |
| `EMBEDDING_MODEL` | `all-MiniLM-L6-v2` | sentence-transformers model |
| `CHUNK_SIZE` | `1000` | Characters per chunk |
| `CHUNK_OVERLAP` | `200` | Characters shared between neighbouring chunks |
| `COLLECTION_NAME` | `Sample` | Chroma collection |

If you change the embedding model or chunk settings, delete `backend/data/vector_db/` and upload your documents again.

## API

### `POST /upload`

Multipart form data with one or more `files` fields.

```bash
curl -F "files=@report.pdf" -F "files=@notes.md" http://localhost:8000/upload
```

```json
{
  "message": "file has been added successfully",
  "uploaded_count": 2,
  "failed_count": 0,
  "uploaded": [
    { "filename": "report.pdf", "chunk_count": 12, "skipped": false },
    { "filename": "notes.md", "chunk_count": 3, "skipped": false }
  ],
  "errors": []
}
```

The request returns `200` even if some files fail, so check `errors`.

### `POST /ask`

```bash
curl -H "Content-Type: application/json" \
     -d '{"question": "What are the key findings?"}' \
     http://localhost:8000/ask
```

```json
{ "answer": "..." }
```

### `GET /health`

Returns `{ "status": "ok" }`.

### `POST /test_evaluation`

A debugging route that returns the top retrieved chunk for a question, without calling the LLM.

## Project structure

```
backend/
  app/
    main.py            app setup, CORS, routers
    config.py          settings
    schemas.py         request and response models
    api/               /upload and /ask routes
    services/          loader, chunker, embedder, vector_store,
                       ingestion, rag_pipeline, generator
    test_api/          experimental and debugging routes
  exception/           custom exceptions
  data/                uploads and vector index (gitignored)
frontend/index.html    web UI
scripts/smoke.py       manual end-to-end script
tests/                 tests
```

## Tests

The upload API tests use a fake vector store:

```bash
uv run pytest tests/test_upload_api.py
```

`OPENROUTER_API_KEY` must be set, because settings are loaded on import. Other files in `tests/` are manual checks that need local documents or call the real model.

## Known limitations

- `/ask` returns only the answer. Sources are not included, so citation markers cannot be traced to a chunk.
- Retrieval always uses 4 chunks; the `TOP_K` setting is not wired in.
- There is no upload size limit, and a file with the same name overwrites the earlier copy on disk.
- CORS allows all origins and there is no authentication. For local use only.
- There is no evaluation set yet, so retrieval quality is unmeasured.

## Roadmap

- Evaluation set and request logging
- Structured citations and streaming
- Reranking and chunking experiments
- Docker, CI and deployment

See `RAG Project Improvement Roadmap.pdf` for details.
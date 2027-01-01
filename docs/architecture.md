# Architecture

```mermaid
flowchart LR
    A[Official PDFs or local upload] --> B[PyMuPDF page extraction]
    B --> C[Page-aware overlapping chunks]
    C --> D[(SQLite: metadata, text, vectors)]
    D --> E[MiniLM embeddings and Chroma cache]
    U[React workspace] --> F[FastAPI]
    F --> R[Top-K retrieval]
    D --> R
    E --> R
    R --> G{Provider configured?}
    G -->|No| H[Retrieval-only passages]
    G -->|Yes| I[Gemini, OpenAI or local Ollama]
    I --> J[Numeric citation guard or fallback]
    H --> U
    J --> U
```

## Index and retrieval

`scripts/ingest.py` reads the source manifest and fetches only the named official HTTPS hosts. Uploads enter through FastAPI and run ingestion in a worker thread so the event loop remains responsive. A per-process lock serializes PDF extraction and embedding; the SQLite document ID constraint also guards duplicate inserts across processes. The store checks PDF signature, size, encryption, page count, extractable text and a 1,000,000-character normalized text ceiling; SHA-256 identifies duplicates. Text is split without crossing page boundaries and stored with one-based PDF page numbers and document metadata in SQLite. The MiniLM option embeds locally. SQLite is the source of truth; Chroma is a rebuildable persistent vector cache. A fingerprint of SQLite chunk IDs and serialized vectors, together with the row count, triggers a rebuild when the source changes. If Chroma fails, local cosine scoring uses SQLite vectors. If the model is unavailable or vectors are incomplete, retrieval falls back to lexical BM25. `scripts/reindex.py` fills missing vectors.

Top-K results above a threshold become context and source cards. With no provider, the response explicitly displays passages rather than synthesizing an answer. Provider output must contain valid numeric source references; otherwise the app falls back to retrieval-only. This guard checks reference shape and range, not factual entailment or completeness. Snippets can be irrelevant, and a score threshold is not a reliable proof of support.

## Trust boundaries

The browser stores conversation history in localStorage; the backend stores extracted user document text and metadata locally in `data/`. User upload bytes are parsed locally, not used as filesystem paths. The original upload is not served as a PDF. Configured external models receive the question and retrieved passages; do not enable them for content that should remain local. Source text is untrusted and the provider prompt instructs the model not to obey it, but prompt injection cannot be fully prevented by instructions or citation checks.

The service is intended for a single local user. CORS is restricted to local Vite origins and startup binds loopback, but there is no authentication, rate limiting, OCR, adversarial document sandbox, multi-user isolation or production deployment hardening. Do not expose it to an untrusted network. Documents and the index may contain private data; do not commit them. The project uses a small direct retrieval pipeline rather than LangChain and does not run autonomous tools or agents.

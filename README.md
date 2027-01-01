# CampusGPT
### AI Academic Assistant for ABV-IIITM Gwalior

CampusGPT helps students navigate academic documents through page-aware retrieval. It is an independent student project, not an official institute service. Always verify the full, current source with ABV-IIITM before relying on a policy.

- Ask questions in a responsive chat workspace; browse suggested questions and local conversation history.
 - Retrieve passages with document titles, dates, categories and one-based PDF page citations.
 - Search the document library, upload PDFs, copy replies and inspect real index statistics.
 - Run locally without a paid API. Retrieval-only mode shows evidence, not a synthesized policy answer.
 - Optional MiniLM embeddings and persistent Chroma cache, with SQLite/cosine and lexical fallbacks.
 - Optional Gemini, OpenAI or Ollama adapters with a numeric citation guard and retrieval-only fallback.

## Sources

`source-manifest.json` records the official URLs and years for four collected documents: Undergraduate Ordinance 2025, Postgraduate Ordinances 2025 MBA Programme, and Ordinances and Regulations Doctor of Philosophy 2026, and the January-July 2027 Academic Calendar. Source PDFs and generated indexes are excluded from Git; use the ingestion script to fetch them from the institute. The corpus is not exhaustive and may be superseded.

## Architecture

```mermaid
flowchart LR
  PDF[Official or uploaded PDF] --> Extract[Page extraction and chunks]
  Extract --> Store[(SQLite metadata, text, vectors)]
  Store --> Vector[MiniLM and Chroma]
  UI[React and Vite] --> API[FastAPI]
  Store --> API
  Vector --> API
  API --> Output[Evidence or guarded provider answer]
```

See [architecture](docs/architecture.md) for trust boundaries and fallbacks.


## Windows setup

Prerequisites: Python, Node.js and npm. From the project directory in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-semantic.txt
cd frontend
npm ci
cd ..
$env:CAMPUS_EMBEDDINGS="minilm"
.\.venv\Scripts\python scripts\ingest.py
```

The PDF fetch and first MiniLM model download need network access. For lexical-only use `requirements.txt` and set `CAMPUS_EMBEDDINGS=lexical`. If indexed before MiniLM was enabled, run `.\.venv\Scripts\python scripts\reindex.py` to fill missing vectors.

Start the backend and frontend in separate terminals:

```powershell
$env:CAMPUS_EMBEDDINGS="minilm"
.\.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
```powershell
cd frontend
npm run dev
```

Open http://127.0.0.1:5173. `start-backend.ps1` and `start-frontend.ps1` are equivalent local entry points.


## Configuration

The backend reads environment variables from the process, not automatically from `.env`. `.env.example` lists their names. `CAMPUS_EMBEDDINGS` is `minilm` or `lexical`. `CAMPUS_PROVIDER` is `retrieval` (default), `ollama`, `openai` or `gemini`; `CAMPUS_MODEL` selects a model. OpenAI and Gemini also require `OPENAI_API_KEY` or `GEMINI_API_KEY`. Ollama is fixed to loopback port 11434. External providers receive the question and retrieved passages and may incur charges. No credentials are supplied or needed for retrieval. Live provider integrations have not been verified in this build.


## API

| Method and path | Purpose |
| --- | --- |
| GET `/api/health` | Status, retrieval mode and configured provider |
| GET `/api/documents` | Indexed document metadata and chunk counts |
| GET `/api/stats` | Real document, page and passage counts |
| POST `/api/documents/upload` | Multipart `file`: PDF up to 20 MB, maximum 300 pages |
| POST `/api/chat` | JSON `{"question":"What is attendance?","top_k":4}`; returns answer, mode and sources |

`question` is 1-1000 characters and `top_k` is 1-8. API schema is available at http://127.0.0.1:8000/docs. Uploads are hashed for duplicate detection; malformed, encrypted and image-only PDFs are rejected. Limits are 20 MiB, 300 pages and 1,000,000 normalized extracted characters per PDF.

## Stack and tests

React, Vite, Tailwind CSS, Lucide React, Python, FastAPI, PyMuPDF, SQLite, Sentence Transformers, ChromaDB and Pytest. A small direct RAG pipeline replaces LangChain to keep the local application lightweight.

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python scripts\evaluate.py
cd frontend
npm run lint
npm run build
```

On 2027-01-01: 15 backend test cases passed with the optional Chroma dependency installed (one test skips without it), including mocked provider adapters and the frontend production build passed. A small semantic retrieval smoke set scored 6/7 Hit@4; two synthetic unsupported questions returned no sources. See [evaluation](docs/evaluation.md) for methodology and limitations. Frontend ESLint passes; there is no automated browser suite.

## Limitations

This is a local development prototype, not a policy authority. The corpus does not cover every calendar, scholarship or current amendment. OCR is not implemented. A retrieval score or valid page number does not prove an answer is correct; verify the complete source. Instructions in documents are untrusted, but prompt-injection and factual errors cannot be eliminated by a citation guard. No authentication, rate limiting or production deployment hardening is provided. Do not expose the service to an untrusted network.



## Official source links
- [Undergraduate Ordinance 2025](https://www.iiitm.ac.in/public/uploads/media_uploads/1768561107_UP-IPG-ordinances-2025.pdf) - 2025, Undergraduate
- [Postgraduate Ordinances 2025 MBA Programme](https://www.iiitm.ac.in/public/uploads/media_uploads/1768561422_MBA-PG-Ordinance--revised-July-2025.pdf) - 2025, MBA
- [Ordinances and Regulations Doctor of Philosophy 2026](https://iiitm.ac.in/public/uploads/media_uploads/1790225296_Ph-D-Ordinance-2026-final.pdf) - 2026, PhD


- [Academic Calendar: Even Semester and Summer Term (January 2027 - July 2027)](https://iiitm.ac.in/public/uploads/media_uploads/1789447534_Ac-Calender-even-summer-Jan-July-2027.pdf) - 2027, Academic Calendar

## Screenshots
![Desktop workspace](docs/screenshots/desktop.png)

[Mobile layout, 400 CSS px](docs/screenshots/mobile.png). Manually checked the desktop chat and the library search at 400 x 832 emulated viewport; this is not an automated cross-browser or accessibility audit.

# CampusGPT delivery report

## Locations and startup

- Private repository: https://github.com/invinciblearyan/CampusGPT
 - Local directory: `C:\Users\hitik\OneDrive\Documents\CampusGPT`
 - Existing installation: from that directory run `.\start-backend.ps1` and `.\start-frontend.ps1` in separate PowerShell windows, then open http://127.0.0.1:5173. The backend binds to 127.0.0.1:8000.
 - For a fresh clone, install dependencies and ingest the official sources as described in [README](../README.md). No source PDFs, local index, model cache, environment secrets or user uploads are committed.

## Implemented

React/Vite workspace with suggested questions, local conversation history, copy, upload, searchable library, real statistics, responsive styles, loading and error states, and page citations. The interface identifies this as an independent student project. Retrieval-only is the default; it returns evidence rather than inventing an answer.

The FastAPI service extracts pages with PyMuPDF, hashes documents for duplicates, splits page-aware passages, persists metadata and vectors in SQLite, and uses MiniLM with a rebuildable Chroma index and cosine/lexical fallbacks. Optional Gemini, OpenAI and local Ollama adapters require explicit configuration and guard numeric citations. API endpoints and trust boundaries are documented in the README and [architecture](architecture.md). A small direct pipeline replaces LangChain.

## Corpus and screenshots

Four official sources were ingested locally: Undergraduate Ordinance 2025, Postgraduate Ordinances 2025 MBA Programme, Ordinances and Regulations Doctor of Philosophy 2026, and the January-July 2027 Academic Calendar. The observed local index contains 128 pages and 381 passages. Titles, dates, categories and official URLs are recorded in [source-manifest.json](../source-manifest.json). [Desktop](screenshots/desktop.png) and [mobile](screenshots/mobile.png) screenshots are included.

## Verification

- On 2027-01-01: 17 Pytest cases passed, including upload event-loop responsiveness, concurrent duplicate control, extracted-text cap and PDF cleanup, Chroma cache consistency with the optional dependency installed, mocked OpenAI, Gemini and Ollama transports, and failure fallback, frontend ESLint passed, and the Vite production build passed. The build reported Lucide module-directive warnings. The tests cover upload, retrieval, persistence, invalid inputs, citation validation, a mocked provider, upload limits and concurrent model initialization.
 - A small hand-selected MiniLM evaluation scored 6/7 Hit@4; the examination query missed its designated page. Two synthetic unsupported questions returned no passages. This is not a general accuracy or hallucination guarantee. Details and reproduction: [evaluation](evaluation.md).
 - Manually exercised a desktop attendance query with an official page citation and library search at a 400 x 832 emulated viewport. Also checked keyboard navigation to the library, filtering, and visible focus on the search and chat inputs in Chromium. This is not an automated browser, cross-browser or accessibility audit.

## Remaining work and configuration

- Live Gemini, OpenAI and Ollama calls were not tested. No API key or paid service was used. Configure a provider only after reviewing its privacy and cost implications; see `.env.example` and README. The backend reads process environment variables, not `.env` automatically.
 - Official coverage is limited to the four collected documents. Documents may be superseded; verify complete current sources with the institute. No OCR, authentication, rate limiting or production deployment hardening is provided. The service is intended for loopback use.
 - Valid citation numbers do not prove entailment; document text is untrusted and no prompt-injection defense is perfect. Broaden the evaluation and test generated answers before relying on an LLM provider.
 - ESLint 9 was selected for current React plugin peer compatibility; npm reports that version as unsupported. Upgrade the lint toolchain when compatible. There is no automated browser suite.

## Git identity

The initial private repository push used repository-local identity `invinciblearyan` for both author and committer with the existing GitHub Primary Verified email, and authenticated GitHub CLI account `invinciblearyan`. The target did not exist before creation. PDFs, user data and generated artifacts are excluded by `.gitignore`.

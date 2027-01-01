import os, re
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from backend import store
from backend.providers import answer_with_provider

app = FastAPI(title="CampusGPT API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=4, ge=1, le=8)

@app.get("/api/health")
def health():
    return {"status": "ok", "retrieval": store.mode(), "provider": os.getenv("CAMPUS_PROVIDER", "retrieval")}

@app.get("/api/documents")
def documents():
    return store.documents()

@app.get("/api/stats")
def stats():
    return store.stats()

@app.post("/api/documents/upload")
async def upload(file: UploadFile = File(...)):
    name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
    if not name.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are accepted.")
    title = re.sub(r"[^a-zA-Z0-9 ._-]", "_", name)[:180].strip(" .") or "Uploaded PDF"
    content = await file.read(store.MAX_BYTES + 1)
    await file.close()
    try:
        return await run_in_threadpool(store.ingest, content, title)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

@app.post("/api/chat")
def chat(req: ChatRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(400, "Please enter a question.")
    sources = store.search(question, req.top_k)
    if not sources:
        return {"answer": "I could not find enough evidence in the indexed documents. Try a more specific question or consult the institute directly.", "mode": "retrieval-only", "sources": []}
    generated = answer_with_provider(question, sources)
    if generated:
        return {"answer": generated, "mode": "generated", "sources": sources}
    return {"answer": "Relevant passages are shown below. This is retrieval-only mode, not a synthesized policy answer. Verify the full pages and applicability with the institute.", "mode": "retrieval-only", "sources": sources}

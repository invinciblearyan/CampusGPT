import hashlib, json, math, os, re, sqlite3, threading
from collections import Counter
from pathlib import Path
import pymupdf as fitz

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.getenv("CAMPUS_DATA_DIR", str(ROOT / "data"))).resolve()
DATA.mkdir(parents=True, exist_ok=True)
DB = DATA / "campus.db"
MAX_BYTES = 20 * 1024 * 1024
MAX_TEXT_CHARS = 1_000_000
STOP = set("a an and are as at be by can do does for from how in is it of on or the to what when where which who why with i my me".split())
_model = None
_model_error = None
_model_lock = threading.Lock()

def tokens(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOP]

def model():
    global _model, _model_error
    if os.getenv("CAMPUS_EMBEDDINGS", "lexical") != "minilm":
        return None
    with _model_lock:
        if _model is None and _model_error is None:
            try:
                from sentence_transformers import SentenceTransformer
                _model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
            except Exception as exc:
                _model_error = str(exc)
        return _model

def mode():
    if model():
        init()
        with connect() as con:
            total, missing = con.execute("SELECT COUNT(*), SUM(CASE WHEN vector IS NULL THEN 1 ELSE 0 END) FROM chunks").fetchone()
        if total and not missing:
            return "semantic-minilm"
    return "lexical-bm25"

def connect():
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init():
    with connect() as con:
        con.executescript("""CREATE TABLE IF NOT EXISTS documents(id TEXT PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL, url TEXT NOT NULL, date TEXT NOT NULL, pages INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY, doc_id TEXT NOT NULL REFERENCES documents(id), page INTEGER NOT NULL, text TEXT NOT NULL, vector TEXT); CREATE INDEX IF NOT EXISTS chunk_doc ON chunks(doc_id);""")

# Serialize PDF extraction and embedding within this process.
_ingest_lock = threading.Lock()

def ingest(content, title, category="Upload", url="", date="Unknown"):
    with _ingest_lock:
        return _ingest(content, title, category, url, date)

def _ingest(content, title, category="Upload", url="", date="Unknown"):
    if len(content) > MAX_BYTES or not content.startswith(b"%PDF-"):
        raise ValueError("A valid PDF under 20 MB is required.")
    digest = hashlib.sha256(content).hexdigest()
    init()
    with connect() as con:
        if con.execute("SELECT 1 FROM documents WHERE id=?", (digest,)).fetchone():
            raise ValueError("This document is already indexed.")
    pdf = None
    try:
        pdf = fitz.open(stream=content, filetype="pdf")
        if pdf.needs_pass or pdf.page_count < 1 or pdf.page_count > 300:
            raise ValueError("Encrypted, empty, or over 300-page PDFs are not supported.")
        pages = pdf.page_count
        chunks = []
        total_chars = 0
        for page in pdf:
            cleaned = re.sub(r"\s+", " ", page.get_text()).strip()
            total_chars += len(cleaned)
            if total_chars > MAX_TEXT_CHARS:
                raise ValueError("PDF contains too much extracted text.")
            for start in range(0, len(cleaned), 850):
                part = cleaned[start:start + 1000].strip()
                if len(part) >= 40:
                    chunks.append((page.number + 1, part))
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError("Could not read this PDF.") from exc
    finally:
        if pdf is not None:
            pdf.close()
    if not chunks:
        raise ValueError("No extractable text found. Scanned PDFs need OCR.")
    embedder = model()
    vectors = embedder.encode([c[1] for c in chunks], normalize_embeddings=True).tolist() if embedder else [None] * len(chunks)
    with connect() as con:
        try:
            con.execute("INSERT INTO documents VALUES(?,?,?,?,?,?)", (digest, title[:180], category[:80], url[:2000], date[:40], pages))
        except sqlite3.IntegrityError as exc:
            if con.execute("SELECT 1 FROM documents WHERE id=?", (digest,)).fetchone():
                raise ValueError("This document is already indexed.") from exc
            raise
        con.executemany("INSERT INTO chunks(doc_id,page,text,vector) VALUES(?,?,?,?)", [(digest, p, t, json.dumps(v) if v is not None else None) for (p,t),v in zip(chunks,vectors)])
    return {"id": digest, "title": title, "pages": pages, "chunks": len(chunks)}

def documents():
    init()
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT d.*, COUNT(c.id) AS chunks FROM documents d LEFT JOIN chunks c ON c.doc_id=d.id GROUP BY d.id ORDER BY d.title")]

def stats():
    docs = documents()
    return {"documents": len(docs), "pages": sum(d["pages"] for d in docs), "chunks": sum(d["chunks"] for d in docs), "retrieval": mode()}

def search(question, k=4):
    q = tokens(question)
    if not q:
        return []
    init()
    with connect() as con:
        rows = [dict(r) for r in con.execute("SELECT c.id AS chunk_id,c.page,c.text,c.vector,d.title,d.category,d.url,d.date,d.id AS document_id FROM chunks c JOIN documents d ON d.id=c.doc_id")]
    if not rows:
        return []
    embedder = model()
    use_semantic = embedder is not None and all(r["vector"] for r in rows)
    if use_semantic:
        query = embedder.encode(question, normalize_embeddings=True).tolist()
        for r, score in zip(rows, semantic_scores(rows, query)):
            r["score"] = score
        threshold = 0.30
    else:
        bags = [Counter(tokens(r["text"])) for r in rows]
        avg = sum(sum(b.values()) for b in bags) / len(bags) or 1
        df = {term: sum(term in b for b in bags) for term in set(q)}
        for r, bag in zip(rows, bags):
            length = sum(bag.values())
            r["score"] = sum(math.log(1 + (len(rows)-df[t]+0.5)/(df[t]+0.5)) * (bag[t]*2.2)/(bag[t]+1.2*(0.25+0.75*length/avg)) for t in set(q) if bag[t])
        threshold = 1.0
    ranked = sorted(rows, key=lambda r: r["score"], reverse=True)
    result, seen = [], set()
    for r in ranked:
        if r["score"] < threshold or (r["document_id"],r["page"]) in seen:
            continue
        seen.add((r["document_id"],r["page"]))
        r.pop("vector")
        r["score"] = round(r["score"], 3)
        result.append(r)
        if len(result) == k:
            break
    return result


# SQLite is the source of truth; Chroma is a rebuildable local vector index.
def _semantic_scores(rows, query):
    try:
        import chromadb
        from chromadb.config import Settings
        client = chromadb.PersistentClient(path=str(DATA / "chroma"), settings=Settings(anonymized_telemetry=False))
        col = client.get_or_create_collection(name="campusgpt", metadata={"hnsw:space": "cosine"}, embedding_function=None)
        # SQLite is authoritative; count alone cannot detect changed vectors or IDs.
        digest = hashlib.sha256()
        for row in sorted(rows, key=lambda item: item["chunk_id"]):
            digest.update((str(row["chunk_id"]) + ":" + row["vector"] + "\n").encode("utf-8"))
        fingerprint = digest.hexdigest()
        if col.count() != len(rows) or (col.metadata or {}).get("source_hash") != fingerprint:
            client.delete_collection("campusgpt")
            col = client.create_collection(name="campusgpt", metadata={"hnsw:space": "cosine", "source_hash": fingerprint}, embedding_function=None)
            for start in range(0, len(rows), 256):
                batch = rows[start:start + 256]
                col.add(ids=[str(r["chunk_id"]) for r in batch], embeddings=[json.loads(r["vector"]) for r in batch])
        result = col.query(query_embeddings=[query], n_results=len(rows), include=["distances"])
        scores = {int(i): 1.0 - float(d) for i, d in zip(result["ids"][0], result["distances"][0])}
        return [scores.get(r["chunk_id"], -1.0) for r in rows]
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("Chroma unavailable; using local cosine: %s", type(exc).__name__)
        return [sum(a*b for a,b in zip(query, json.loads(r["vector"]))) for r in rows]

_chroma_lock = threading.Lock()
def semantic_scores(rows, query):
    with _chroma_lock:
        return _semantic_scores(rows, query)

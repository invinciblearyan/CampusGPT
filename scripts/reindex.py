"""Build missing MiniLM vectors for the existing local corpus."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["CAMPUS_EMBEDDINGS"] = "minilm"
from backend import store

store.init()
encoder = store.model()
if encoder is None:
    raise RuntimeError("MiniLM unavailable: " + str(store._model_error))
with store.connect() as con:
    rows = con.execute("SELECT id, text FROM chunks WHERE vector IS NULL ORDER BY id").fetchall()
for start in range(0, len(rows), 32):
    batch = rows[start:start + 32]
    vectors = encoder.encode([row["text"] for row in batch], normalize_embeddings=True).tolist()
    with store.connect() as con:
        con.executemany("UPDATE chunks SET vector=? WHERE id=?", [(json.dumps(v), row["id"]) for row, v in zip(batch, vectors)])
    print("Embedded", min(start + len(batch), len(rows)), "/", len(rows), flush=True)
print("Vector indexing complete.")

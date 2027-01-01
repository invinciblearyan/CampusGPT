"""Small fixed page-level retrieval smoke evaluation; see docs/evaluation.md."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("CAMPUS_EMBEDDINGS", "minilm")
from backend import store

UG_CASES = [
    ("What is the undergraduate attendance requirement?", 24),
    ("What are the rules for branch change after first year?", 35),
    ("How is the semester grade point average calculated?", 22),
    ("What scholarships and financial assistance are described?", 12),
    ("What is prohibited during a semester examination?", 39),
    ("When may a student audit a course?", 23),
]

CASES = [(q, "Undergraduate Ordinance 2025", page) for q, page in UG_CASES] + [
    ("When is the mid-semester theory examination in the January to July 2027 academic calendar?", "Academic Calendar: Even Semester and Summer Term (January 2027 - July 2027)", 1),
]
UNSUPPORTED = ["What is the price of a ticket to Mars?", "Who won the intergalactic chess championship on Neptune?"]
hits = 0
for question, title, page in CASES:
    results = store.search(question, 4)
    hit = any(r["title"] == title and r["page"] == page for r in results)
    hits += int(hit)
    print(question, "expected", title, "page", page, "hit", hit, [(r["title"], r["page"]) for r in results])
print("Hit@4:", hits, "/", len(CASES))
for question in UNSUPPORTED:
    print("Unsupported:", question, [(r["title"], r["page"]) for r in store.search(question, 4)])

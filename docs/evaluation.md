# Retrieval evaluation

A small manual page-level smoke set, not a benchmark. The six expected pages were selected from the extracted Undergraduate Ordinance 2025 PDF; page numbers are one-based PDF pages, not printed folios. A hit means that exact title and page appears among the top four results. Other pages may also be relevant.

| Question | Expected page | Hit@4 |
| --- | ---: | :---: |
| What is the undergraduate attendance requirement? | 24 | Yes |
| What are the rules for branch change after first year? | 35 | Yes |
| How is the semester grade point average calculated? | 22 | Yes |
| What scholarships and financial assistance are described? | 12 | Yes |
| What is prohibited during a semester examination? | 39 | No |
| When may a student audit a course? | 23 | Yes |

Observed on 2027-01-01 with three indexed official PDFs, MiniLM and Top K = 4: **5/6 (83.3%) Hit@4**. The examination question missed its designated page. This is a tiny, hand-selected set and does not establish accuracy or policy applicability.

Two synthetic unsupported questions, about a ticket to Mars and an intergalactic chess championship on Neptune, returned no passages in this run. This does not prove rejection of every out-of-scope or malicious question. No generated answer or provider was used in this evaluation; citation entailment and answer quality were not evaluated.

## Reproduce

Populate the official corpus using `scripts/ingest.py`, install the semantic requirements, build missing vectors with `scripts/reindex.py`, then set `CAMPUS_EMBEDDINGS=minilm` and run `.\.venv\Scripts\python scripts\evaluate.py`. Results depend on corpus version, model and retrieval implementation. Re-check source pages and broaden the labeled set before drawing conclusions.

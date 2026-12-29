# Arabic retrieval: BM25 vs embeddings vs hybrid

A small evaluation of three retrieval methods over 20 Arabic Wikipedia articles (science, technology, AI), plus a FastAPI search service that uses the method chosen in advance by written rules.

## Result

The chosen system is **BM25**. On the 25 held-out test questions it ranked the correct passage in the top 5 for 22 questions (Hit@5 0.88, MRR 0.772). Embeddings and hybrid looked as good or better on the dev questions but did not hold up on test. With 25 questions per split, small differences are noise.

| Method                    | Dev Hit@1 | Dev Hit@5 | Dev MRR | Test Hit@1 | Test Hit@5 | Test MRR |
| ------------------------- | --------- | --------- | ------- | ---------- | ---------- | -------- |
| BM25                      | 0.68      | 0.88      | 0.769   | 0.72       | 0.88       | 0.772    |
| E5 (multilingual-e5-base) | 0.68      | 0.88      | 0.783   | 0.48       | 0.76       | 0.610    |
| Hybrid (RRF, k=60)        | 0.68      | 0.96      | 0.806   | 0.52       | 0.80       | 0.645    |

## Method

- **Corpus:** 20 Arabic Wikipedia articles, fetched on 2026-11-28 (see `SOURCES.md`). Each article is capped at 3,700 words and split into chunks of at most 150 words along paragraphs; chunks under 20 words are merged into the previous one. Result: 509 chunks (median 96 words).
- **Questions:** 50 questions written by hand (no language model), 25 dev and 25 test, 15 direct and 10 indirect in each. Chunks were sampled at random (seed 42, chunks of 60+ words, at most 4 per article).
- **Methods:** BM25 (`rank-bm25`, k1=1.5, b=0.75, light Arabic normalization, no tuning); `intfloat/multilingual-e5-base` without fine-tuning, with the `query:` / `passage:` prefixes; hybrid by Reciprocal Rank Fusion (k=60).
- **Rules written before running:** a hit means any correct chunk in the top k; hybrid is adopted only if its dev MRR beats the best single method by more than 0.05; otherwise BM25. The fallback rule between BM25 and E5 was added after seeing their dev results and before hybrid and test. The test set was opened once.
- **Predictions:** I wrote Hit@5 predictions before each run. On dev they were too low (65/70/75% vs 88/88/96%). On test, BM25 was close (87% vs 88%) and hybrid too high (97% vs 80%).

## Limits

- 25 questions per split: differences of a few questions are not reliable.
- Dev and test cover different article mixes (5 articles have only test questions, 5 only dev questions).
- While writing questions I used a word-overlap check, which resembles BM25 scoring and may favor it.
- Each question has one labelled correct chunk (plus 3 extra ones). Overlapping articles (AI, generative AI, deep learning, neural networks) contain near-identical passages, so correct retrievals may be undercounted.
- 9 articles hit the word cap and hold 334 of the 509 chunks.
- Text came through the API and may include edits not yet reviewed; Wikipedia changes over time, so rebuilding the corpus may give different numbers.
- Latency numbers are local measurements with 5 repeated queries.
- The test run was displayed incompletely because the connection dropped; the saved results file was read instead, and a guard file blocked a second run.

## Error analysis

BM25 missed the top 5 on 6 of 50 questions. See `docs/ERROR_ANALYSIS_SUMMARY.md`.

## Search service

```
GET /search?q=<query>&k=5     (q: 2-300 characters, k: 1-20)
GET /health
```

Each result includes `source_url` (link to the Wikipedia article).

Run locally:

```
pip install -r requirements.txt
$env:RAG_DB_PATH="data/arabic_rag.db"
uvicorn app.main:create_app --factory --port 8000
```

Docker (the database is mounted, not part of the image):

```
docker build -t arabic-rag-search:0.1 .
docker run --rm -p 8000:8000 -v "$PWD/data:/data:ro" arabic-rag-search:0.1
```

Tests: `pip install -r requirements-dev.txt` then `pytest -q`. They use a tiny synthetic database. Local measurements: about 1 ms inside the service and about 2 ms round trip per query; image size 290 MB on disk.

## Data and licensing

- The repository contains no Wikipedia text and no database. The service needs a SQLite file with the tables `documents` and `chunks` (see `app/search.py`).
- Wikipedia text is available under CC BY-SA; check the footer of each page. Sources and links: `SOURCES.md`.
- Code license: MIT.
- Experiment scripts are in `experiments/` (fetch, chunking, database, evaluation), with the 50 questions and the saved results. They need the original frozen corpus, which is not distributed: a fresh fetch gives different text, so chunk ids will not line up with the question labels.

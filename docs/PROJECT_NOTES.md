# Arabic RAG: project notes (2026-12-04)

## Corpus
- Arabic Wikipedia, science/technology/AI, 20 articles (docs.json: title, URL, fetch date)
- Wikipedia text: check the license terms and attribution before publishing
- Replaced "التعلم العميق" (it was the educational meaning) with "تعلم عميق"
- Replaced "أمن الحاسوب" (fetched text did not match the page readers see) with "إنترنت"
- Texts came through the API and may include edits not yet reviewed

## Chunking
- Cap 3,700 words per article; chunks up to 150 words; chunks under 20 words merged into the previous one (up to 200)
- A line wrapped in = markers counts as a paragraph only if it has a period and more than 12 words
- Final: 509 chunks, 48,328 words, min/median/max 20/96/275

## Evaluation rules (written before results)
- Metrics: Hit@k, MRR; a hit if ANY relevant chunk is in the top k
- hybrid is adopted only if MRR on dev beats the best single method by more than 0.05; then confirm on test once
- Predictions before running (Hit@5): BM25 65%, embeddings 70%, hybrid 75%

## Questions
- Written by hand, no LLM; chunks sampled at random (seed 42, chunks of 60+ words, at most 4 per article)
- Dev: 25 questions (15 direct, 10 indirect), FROZEN
- Extra relevant chunks: 332 -> 322; 384 -> 380, 367
- Limit: only chunks of 60+ words were sampled
- Test: 25 questions (15 direct, 10 indirect), written; NOT opened until the end of week 2, then once

## Results log (dev only; test not opened)
- BM25 (k1=1.5, b=0.75, text only, normalize + strip the prefix ال): Hit@1 0.68, Hit@5 0.88, Hit@10 0.92, MRR 0.769 (prediction was Hit@5 65%)
- Direct questions Hit@5 0.93, indirect 0.80; mean word overlap with the chunk: direct 0.71, indirect 0.51
- Misses at top 5: chunks 278 (rank 12), 128 (rank 8), 156 (rank 15); 128 and 156 are both from the big data article
- Limit: the overlap check used while writing the questions resembles BM25 scoring, so BM25 may be favored
- Embeddings prediction: 1 of the 3 BM25 misses will enter the top 5 (Hit@5 prediction stays 70%)
- E5 (intfloat/multilingual-e5-base, no tuning, query:/passage: prefixes, text only, normalized, dot product): Hit@1 0.68, Hit@5 0.88, Hit@10 0.96, MRR 0.783 on dev (prediction was Hit@5 70%); no chunk over 512 tokens (max 499)
- BM25 vs E5: MRR difference 0.014, below the 0.05 noise margin, so not confirmed which is better; they miss different questions
- Question 156 is missed by both (BM25 rank 15, E5 rank 24): known weak question, not edited
- Rule added after seeing BM25 and E5 dev results (before hybrid and before test): if hybrid is not adopted, choose BM25 unless E5 beats it by more than 0.05 MRR
- Hybrid threshold on dev: MRR above 0.833 (E5 0.783 + 0.05); hybrid = Reciprocal Rank Fusion, k=60, no tuning
- Hybrid (Reciprocal Rank Fusion, k=60, no tuning) on dev: Hit@1 0.68, Hit@5 0.96, Hit@10 0.96, MRR 0.806 (predictions: Hit@5 75%, 20 questions at rank 1; actual 96% and 17)
- Decision by the written rule: hybrid not adopted (MRR 0.806 below threshold 0.833), so BM25 is the chosen system; the metric was not changed after seeing results
- Hybrid Hit@5 is higher on dev (2 questions), not confirmed: only 25 questions
- Question 156 is missed by BM25, E5 and hybrid: known weak question
- Test plan: opened once, all three methods together, chosen system stays BM25 whatever the test shows; others reported as description only
- SQLite done (arabic_rag.db, sql_practice.md with 8 queries); SQL metrics matched saved results for all three methods
- Limits: 9 articles hit the 3,700-word cap and hold 334 of 509 chunks; at most 4 questions per article, so articles weigh roughly equally whatever their size
- Coverage: only "تعلم الآلة" has no question; 5 articles have only test questions (7) and 5 only dev questions (10), so dev and test cover different article mixes
- Test predictions: to be written before the run
## Test results (opened once on 2026-12-11; 25 questions)
- BM25: Hit@1 0.72, Hit@5 0.88 (22/25), Hit@10 0.92, MRR 0.772
- E5: Hit@1 0.48, Hit@5 0.76 (19/25), Hit@10 0.80, MRR 0.610
- Hybrid RRF (k=60): Hit@1 0.52, Hit@5 0.80 (20/25), Hit@10 0.92, MRR 0.645
- Predictions: BM25 87% (actual 88%), hybrid 97% (actual 80%)
- The connection dropped during the single run, so the output was read from the saved results file; the guard file blocked a second run
- Chosen system: BM25, as decided on dev before opening the test; the hybrid advantage and the E5 tie seen on dev did not hold on test
- On test, E5 was weak on direct questions (Hit@5 0.60) and perfect on indirect ones (1.00); cause not checked; small samples
- Limits: 25 questions per split; dev and test cover different article mixes; the overlap check used while writing questions resembles BM25 and may favor it
- Error analysis done: 6 BM25 misses, codes A=2 B=3 C=1 D=0; see ERROR_ANALYSIS_SUMMARY.md; nothing changed because of it

# Error analysis summary (BM25, descriptive only)

BM25 missed the top 5 on 6 of 50 questions (3 dev, 3 test). Nothing was changed because of this analysis: the system, the questions and the labels stay as they were.

| Question | Split | Type | Code | Short reason (draft, edit in your own words) |
|---|---|---|---|---|
| Q8 | dev | direct | C | Question too general; "big data" appears in every chunk of the article |
| Q18 | dev | indirect | A | Question words almost absent from the correct chunk (overlap 0.20) |
| Q19 | dev | indirect | B | Other chunks of the same article share more question words |
| Q35 | test | indirect | A | Correct chunk lacks the question words (censorship written in a different form) |
| Q28 | test | direct | B | A chunk from the generative AI article matches more words |
| Q39 | test | indirect | B | The phrase "the trend toward" pulled a chunk from another article |

Counts: A = 2, B = 3, C = 1, D = 0.

Observations (descriptive, small numbers):
- 3 of the 6 misses are in the big data article, where the phrase "big data" appears throughout.
- 4 of the 6 misses are indirect questions.
- Two cases involve word forms the light normalization does not handle (الرقابية / الرقابة, المكفوفين / المكفوفيين).
- Overlapping articles (AI, generative AI, deep learning, neural networks) contain near-identical passages, so a single correct chunk per question may undercount correct retrievals.

Not tested (test set already opened): stronger Arabic stemming, other fusion settings, other embedding models. Listed as future work.

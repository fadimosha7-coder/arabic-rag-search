# SQL practice: Arabic RAG database

Database: arabic_rag.db (SQLite). Tables: documents, chunks, questions, question_relevant, results.
Results are dev only; test questions are stored but not evaluated yet.

## 1. Row counts

Sanity check: each table holds what we loaded.

```sql
SELECT 'documents' AS tbl, COUNT(*) AS n FROM documents
UNION ALL SELECT 'chunks', COUNT(*) FROM chunks
UNION ALL SELECT 'questions', COUNT(*) FROM questions
UNION ALL SELECT 'question_relevant', COUNT(*) FROM question_relevant
UNION ALL SELECT 'results', COUNT(*) FROM results;
```

Output:

| tbl | n |
|---|---|
| documents | 20 |
| chunks | 509 |
| questions | 50 |
| question_relevant | 53 |
| results | 75 |

## 2. Chunks per article

How the 509 chunks are spread over the 20 articles.

```sql
SELECT d.title, COUNT(c.id) AS chunks, SUM(c.words) AS chunk_words
FROM documents d JOIN chunks c ON c.doc_id = d.id
GROUP BY d.id ORDER BY chunks DESC;
```

Output:

| title | chunks | chunk_words |
|---|---|---|
| نظام تشغيل | 43 | 3695 |
| ذكاء اصطناعي | 40 | 3628 |
| ذكاء اصطناعي توليدي | 40 | 3694 |
| بيانات ضخمة | 39 | 3685 |
| إنترنت الأشياء | 38 | 3655 |
| حوسبة سحابية | 38 | 3587 |
| تعلم عميق | 35 | 3661 |
| شبكة عصبونية اصطناعية | 33 | 3685 |
| روبوت | 28 | 3682 |
| واقع معزز | 27 | 2194 |
| إنترنت | 26 | 2437 |
| برمجة | 23 | 1999 |
| معالجة اللغات الطبيعية | 20 | 1732 |
| خوارزمية | 17 | 1588 |
| رؤية حاسوبية | 16 | 1181 |
| هندسة البرمجيات | 14 | 1212 |
| قاعدة بيانات | 11 | 1232 |
| علم البيانات | 10 | 1022 |
| تمييز الأنماط | 6 | 390 |
| تعلم الآلة | 5 | 369 |

## 3. Questions per split and type

Check the 15 direct / 10 indirect balance.

```sql
SELECT split, type, COUNT(*) AS n FROM questions
GROUP BY split, type ORDER BY split, type;
```

Output:

| split | type | n |
|---|---|---|
| dev | g | 10 |
| dev | m | 15 |
| test | g | 10 |
| test | m | 15 |

## 4. Metrics per method (dev)

Recompute Hit@1, Hit@5 and MRR with SQL.

```sql
SELECT method,
  ROUND(AVG(CASE WHEN rank_pos = 1 THEN 1.0 ELSE 0 END), 2) AS hit1,
  ROUND(AVG(CASE WHEN rank_pos <= 5 THEN 1.0 ELSE 0 END), 2) AS hit5,
  ROUND(AVG(CASE WHEN rank_pos IS NULL THEN 0 ELSE 1.0 / rank_pos END), 3) AS mrr
FROM results GROUP BY method ORDER BY method;
```

Output:

| method | hit1 | hit5 | mrr |
|---|---|---|---|
| bm25 | 0.68 | 0.88 | 0.769 |
| e5 | 0.68 | 0.88 | 0.783 |
| hybrid_rrf | 0.68 | 0.96 | 0.806 |

## 5. BM25 missed the top 5, E5 found it

Two joins on the same table.

```sql
SELECT q.chunk_id, q.type, b.rank_pos AS bm25, e.rank_pos AS e5,
  substr(q.question, 1, 45) AS question
FROM questions q
JOIN results b ON b.question_id = q.id AND b.method = 'bm25'
JOIN results e ON e.question_id = q.id AND e.method = 'e5'
WHERE b.rank_pos > 5 AND e.rank_pos <= 5;
```

Output:

| chunk_id | type | bm25 | e5 | question |
|---|---|---|---|---|
| 278 | g | 12 | 1 | كيف يمكن لتقنية شاشات العرض اللمسية ان تقدم ف |
| 128 | g | 8 | 1 | ما هي المسؤولية التي يجب ان تتحملها الشركات ت |

## 6. Missed by all three methods

GROUP BY with HAVING.

```sql
SELECT q.chunk_id, substr(q.question, 1, 45) AS question,
  MIN(r.rank_pos) AS best_rank
FROM questions q JOIN results r ON r.question_id = q.id
GROUP BY q.id HAVING MIN(r.rank_pos) > 5;
```

Output:

| chunk_id | question | best_rank |
|---|---|---|
| 156 | من يستطيع التعامل مع البيانات الضخمة | 15 |

## 7. Average hybrid rank per article

Four-table join.

```sql
SELECT d.title, COUNT(*) AS questions, ROUND(AVG(r.rank_pos), 2) AS avg_hybrid_rank
FROM results r
JOIN questions q ON q.id = r.question_id
JOIN chunks c ON c.id = q.chunk_id
JOIN documents d ON d.id = c.doc_id
WHERE r.method = 'hybrid_rrf'
GROUP BY d.id ORDER BY avg_hybrid_rank DESC;
```

Output:

| title | questions | avg_hybrid_rank |
|---|---|---|
| بيانات ضخمة | 2 | 8.5 |
| تعلم عميق | 1 | 4.0 |
| إنترنت الأشياء | 3 | 1.67 |
| حوسبة سحابية | 2 | 1.5 |
| واقع معزز | 2 | 1.5 |
| شبكة عصبونية اصطناعية | 3 | 1.33 |
| نظام تشغيل | 4 | 1.25 |
| تمييز الأنماط | 1 | 1.0 |
| ذكاء اصطناعي توليدي | 1 | 1.0 |
| هندسة البرمجيات | 1 | 1.0 |
| خوارزمية | 2 | 1.0 |
| علم البيانات | 1 | 1.0 |
| معالجة اللغات الطبيعية | 1 | 1.0 |
| ذكاء اصطناعي | 1 | 1.0 |

## 8. Biggest rank gap between BM25 and E5

Where the two methods disagree most.

```sql
SELECT q.chunk_id, b.rank_pos AS bm25, e.rank_pos AS e5,
  ABS(b.rank_pos - e.rank_pos) AS gap
FROM questions q
JOIN results b ON b.question_id = q.id AND b.method = 'bm25'
JOIN results e ON e.question_id = q.id AND e.method = 'e5'
ORDER BY gap DESC LIMIT 5;
```

Output:

| chunk_id | bm25 | e5 | gap |
|---|---|---|---|
| 278 | 12 | 1 | 11 |
| 156 | 15 | 24 | 9 |
| 128 | 8 | 1 | 7 |
| 54 | 1 | 6 | 5 |
| 350 | 5 | 1 | 4 |

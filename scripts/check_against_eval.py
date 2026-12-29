import json

import httpx2 as httpx

qs = json.load(open("data/questions.json", encoding="utf-8"))["questions"]
dev = [q for q in qs if q["split"] == "dev"]
saved = json.load(open("data/results_bm25_dev.json", encoding="utf-8"))["ranks"]
assert len(dev) == len(saved) == 25
same = 0
with httpx.Client(base_url="http://127.0.0.1:8000") as c:
    for q, r in zip(dev, saved):
        res = c.get("/search", params={"q": q["question"], "k": 20}).json()["results"]
        rel = {q["chunk_id"]} | set(q.get("extra_relevant", []))
        got = next((x["rank"] for x in res if x["chunk_id"] in rel), None)
        expected = r if (r is not None and r <= 20) else None
        same += (got == expected)
print("matches saved BM25 ranks (dev):", same, "/ 25")
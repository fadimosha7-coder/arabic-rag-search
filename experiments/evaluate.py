import argparse
import json
import pathlib
import sys

import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from app.search import tokenize  # same tokenizer as the service

K_RRF = 60


def order(scores):
    return np.argsort(-np.asarray(scores), kind="stable")


def rank_of(o, relevant, ids):
    for pos, i in enumerate(o, 1):
        if ids[i] in relevant:
            return pos
    return None


def hit(rs, k):
    return sum(1 for r in rs if r and r <= k) / len(rs)


def mrr(rs):
    return sum(1 / r for r in rs if r) / len(rs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunks", default="data/chunks.json")
    ap.add_argument("--questions", default="experiments/questions.json")
    ap.add_argument("--split", choices=["dev", "test"], default="dev")
    ap.add_argument("--out")
    args = ap.parse_args()
    if args.split == "test":
        print("NOTE: the official test run happened once (2026-12-11). "
              "This rerun is not an independent test.")
    chunks = json.load(open(args.chunks, encoding="utf-8"))
    ids = [c["id"] for c in chunks]
    qs = [q for q in json.load(open(args.questions, encoding="utf-8"))["questions"]
          if q["split"] == args.split]

    bm25 = BM25Okapi([tokenize(c["text"]) for c in chunks], k1=1.5, b=0.75)
    model = SentenceTransformer("intfloat/multilingual-e5-base")
    doc_emb = model.encode(["passage: " + c["text"] for c in chunks], batch_size=32,
                           normalize_embeddings=True)
    q_emb = model.encode(["query: " + q["question"] for q in qs], normalize_embeddings=True)

    ranks = {"bm25": [], "e5": [], "hybrid_rrf": []}
    for qi, q in enumerate(qs):
        rel = {q["chunk_id"]} | set(q.get("extra_relevant", []))
        o_bm = order(bm25.get_scores(tokenize(q["question"])))
        o_e5 = order(q_emb[qi] @ doc_emb.T)
        fused = np.zeros(len(chunks))
        for o in (o_bm, o_e5):
            for pos, i in enumerate(o, 1):
                fused[i] += 1.0 / (K_RRF + pos)
        ranks["bm25"].append(rank_of(o_bm, rel, ids))
        ranks["e5"].append(rank_of(o_e5, rel, ids))
        ranks["hybrid_rrf"].append(rank_of(order(fused), rel, ids))

    out = {"split": args.split, "methods": {}}
    for m, rs in ranks.items():
        out["methods"][m] = {"ranks": rs, "hit1": hit(rs, 1), "hit5": hit(rs, 5),
                             "hit10": hit(rs, 10), "mrr": mrr(rs)}
        print(f"{m:10s} | Hit@1={hit(rs,1):.2f} Hit@5={hit(rs,5):.2f} "
              f"Hit@10={hit(rs,10):.2f} MRR={mrr(rs):.3f}")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
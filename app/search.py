import re
import sqlite3

from rank_bm25 import BM25Okapi


def norm(s):
    s = re.sub(r"[\u064B-\u0652]", "", s.lower())
    return s.translate(str.maketrans("أإآةى", "اااهي"))


def tokenize(s):
    out = []
    for w in re.findall(r"\w+", norm(s)):
        if w.startswith("ال") and len(w) > 4:
            w = w[2:]
        out.append(w)
    return out


class SearchIndex:
    def __init__(self, db_path):
        con = sqlite3.connect(db_path)
        self.rows = con.execute(
            "SELECT c.id, c.text, c.heading, d.title, d.url "
            "FROM chunks c JOIN documents d ON d.id = c.doc_id ORDER BY c.id"
        ).fetchall()
        con.close()
        if not self.rows:
            raise ValueError("no chunks found in the database")
        self.bm25 = BM25Okapi([tokenize(r[1]) for r in self.rows], k1=1.5, b=0.75)

    def search(self, query, k=5):
        tokens = tokenize(query)
        if not tokens:
            return []
        scores = self.bm25.get_scores(tokens)
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        results = []
        for i in order[:k]:
            if scores[i] <= 0:
                break
            cid, text, heading, title, url = self.rows[i]
            results.append({"rank": len(results) + 1, "chunk_id": cid,
                            "score": round(float(scores[i]), 4), "title": title,
                            "source_url": url, "heading": heading, "text": text})
        return results
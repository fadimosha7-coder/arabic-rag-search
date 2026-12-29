import argparse
import json
import os
import sqlite3

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL UNIQUE,
    url TEXT NOT NULL,
    fetched TEXT NOT NULL,
    words INTEGER NOT NULL
);
CREATE TABLE chunks (
    id INTEGER PRIMARY KEY,
    doc_id INTEGER NOT NULL REFERENCES documents(id),
    heading TEXT,
    text TEXT NOT NULL,
    words INTEGER NOT NULL
);
CREATE INDEX idx_chunks_doc ON chunks(doc_id);
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", default="data/docs.json")
    ap.add_argument("--chunks", default="data/chunks.json")
    ap.add_argument("--out", default="data/arabic_rag.db")
    args = ap.parse_args()
    docs = json.load(open(args.docs, encoding="utf-8"))
    chunks = json.load(open(args.chunks, encoding="utf-8"))
    if os.path.exists(args.out):
        os.remove(args.out)
    con = sqlite3.connect(args.out)
    con.executescript(SCHEMA)
    ids = {}
    for i, d in enumerate(docs, 1):
        con.execute("INSERT INTO documents VALUES (?,?,?,?,?)",
                    (i, d["title"], d["url"], d["fetched"], len(d["text"].split())))
        ids[d["title"]] = i
    for c in chunks:
        con.execute("INSERT INTO chunks VALUES (?,?,?,?,?)",
                    (c["id"], ids[c["doc_title"]], c["heading"], c["text"], c["words"]))
    con.commit()
    con.close()
    print("documents:", len(docs), "| chunks:", len(chunks))


if __name__ == "__main__":
    main()
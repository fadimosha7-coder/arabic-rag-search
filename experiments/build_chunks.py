import argparse
import json
import re
import statistics

CAP, MAX_WORDS = 3700, 150
HEAD = re.compile(r"^=+\s*(.*?)\s*=+$")


def build(docs):
    chunks = []

    def flush(d, heading, buf):
        if buf:
            chunks.append({"doc_title": d["title"], "url": d["url"], "heading": heading,
                           "text": "\n".join(buf),
                           "words": sum(len(x.split()) for x in buf)})

    for d in docs:
        heading, chunk_heading = "", ""
        buf, n, used = [], 0, 0
        for line in (x.strip() for x in d["text"].split("\n")):
            if not line:
                continue
            m = HEAD.match(line)
            para, is_head = line, False
            if m:
                inner = m.group(1)
                if not inner:
                    continue
                para = inner
                is_head = not ("." in inner and len(inner.split()) > 12)
            if is_head:
                flush(d, chunk_heading, buf)
                buf, n = [], 0
                heading = para
                continue
            w = len(para.split())
            if used + w > CAP:
                break
            used += w
            if buf and n + w > MAX_WORDS:
                flush(d, chunk_heading, buf)
                buf, n = [], 0
            if not buf:
                chunk_heading = heading
            buf.append(para)
            n += w
        flush(d, chunk_heading, buf)

    merged = []
    for c in chunks:
        prev = merged[-1] if merged else None
        if (c["words"] < 20 and prev and prev["doc_title"] == c["doc_title"]
                and prev["words"] + c["words"] <= 200):
            prev["text"] += "\n" + c["text"]
            prev["words"] += c["words"]
        else:
            merged.append(c)
    for i, c in enumerate(merged):
        c["id"] = i
    return merged


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docs", default="data/docs.json")
    ap.add_argument("--out", default="data/chunks.json")
    args = ap.parse_args()
    docs = json.load(open(args.docs, encoding="utf-8"))
    chunks = build(docs)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=1)
    sizes = [c["words"] for c in chunks]
    print("chunks:", len(chunks), "| total words:", sum(sizes))
    print("min/median/max:", min(sizes), statistics.median(sizes), max(sizes))


if __name__ == "__main__":
    main()
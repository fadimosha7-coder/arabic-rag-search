import argparse
import json
import time

import requests

API = "https://ar.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "ArabicRAGStudy/0.1 (student project; contact: YOUR_CONTACT)"}

# Final list and order used in the experiments (two articles were replaced and appended at the end)
TITLES = [
    "ذكاء اصطناعي", "تعلم الآلة", "الشبكات العصبية الاصطناعية", "معالجة اللغات الطبيعية",
    "رؤية حاسوبية", "علم البيانات", "البيانات الضخمة", "الروبوتات", "إنترنت الأشياء",
    "خوارزميات", "البرمجة", "الواقع المعزز", "قواعد البيانات", "نظام التشغيل",
    "الحوسبة السحابية", "هندسة البرمجيات", "الذكاء الاصطناعي التوليدي",
    "التعرف على الأنماط", "تعلم عميق", "إنترنت",
]


def fetch(title):
    params = {"action": "query", "format": "json", "prop": "extracts|info|revisions",
              "explaintext": 1, "inprop": "url", "rvprop": "ids|timestamp",
              "titles": title, "redirects": 1}
    r = requests.get(API, params=params, headers=HEADERS, timeout=30)
    r.raise_for_status()
    page = next(iter(r.json()["query"]["pages"].values()))
    if "missing" in page:
        return None
    rev = (page.get("revisions") or [{}])[0]
    return {"title": page["title"], "url": page["fullurl"], "text": page.get("extract", ""),
            "fetched": time.strftime("%Y-%m-%d"),
            "revid": rev.get("revid"), "rev_timestamp": rev.get("timestamp")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/docs.json")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()
    docs = []
    for t in TITLES[: args.limit]:
        d = fetch(t)
        print(t, "->", "missing" if d is None else f"{len(d['text'].split())} words")
        if d:
            docs.append(d)
        time.sleep(1)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(docs, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
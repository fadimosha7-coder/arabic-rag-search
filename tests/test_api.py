import sqlite3

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.search import tokenize

TEXTS = [
    "الزرافة حيوان طويل العنق يعيش في السافانا الإفريقية ويأكل أوراق الأشجار العالية",
    "الفراشة حشرة جميلة تمر بمراحل البيضة واليرقة والشرنقة قبل أن تصبح بالغة",
    "القمر يدور حول الأرض ويؤثر في المد والجزر في البحار والمحيطات",
    "الخبز يُصنع من الدقيق والماء والخميرة ويُخبز في الفرن الساخن",
    "القطار وسيلة نقل تسير على السكك الحديدية وتحمل الركاب والبضائع بين المدن",
    "الشمس نجم ضخم يمد الأرض بالضوء والحرارة ويقع في مركز المجموعة الشمسية",
    "النحلة تصنع العسل من رحيق الأزهار وتعيش في خلية مع ملكة واحدة",
    "الجبل مرتفع من الأرض تغطي قمته الثلوج في فصل الشتاء",
]


@pytest.fixture()
def client(tmp_path):
    db = tmp_path / "test.db"
    con = sqlite3.connect(db)
    con.executescript(
        "CREATE TABLE documents (id INTEGER PRIMARY KEY, title TEXT, url TEXT, fetched TEXT, words INTEGER);"
        "CREATE TABLE chunks (id INTEGER PRIMARY KEY, doc_id INTEGER, heading TEXT, text TEXT, words INTEGER);"
    )
    con.execute("INSERT INTO documents VALUES (1, 'مقالة تجريبية', 'https://example.org/test', '2026-01-01', 0)")
    for i, t in enumerate(TEXTS):
        con.execute("INSERT INTO chunks VALUES (?,?,?,?,?)", (i, 1, "", t, len(t.split())))
    con.commit()
    con.close()
    return TestClient(create_app(str(db)))


def test_tokenize_normalizes():
    assert tokenize("الكِتَابُ") == ["كتاب"]
    assert tokenize("المدرسة") == ["مدرسه"]


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "chunks": 8}


def test_search_finds_expected_chunk(client):
    r = client.get("/search", params={"q": "كيف تصنع النحلة العسل"})
    assert r.status_code == 200
    assert r.json()["results"][0]["chunk_id"] == 6


def test_search_second_example(client):
    r = client.get("/search", params={"q": "القطار السكك الحديدية"})
    assert r.json()["results"][0]["chunk_id"] == 4


def test_result_fields(client):
    res = client.get("/search", params={"q": "القمر المد والجزر"}).json()["results"][0]
    assert set(res) == {"rank", "chunk_id", "score", "title", "source_url", "heading", "text"}
    assert res["rank"] == 1
    assert res["source_url"] == "https://example.org/test"


def test_k_limits_results(client):
    r = client.get("/search", params={"q": "الأرض", "k": 1})
    assert len(r.json()["results"]) <= 1


@pytest.mark.parametrize("params", [
    {"q": "ا"}, {}, {"q": "   "}, {"q": "الأرض", "k": 0}, {"q": "الأرض", "k": 21},
    {"q": "ا" * 301},
])
def test_invalid_input_is_rejected(client, params):
    assert client.get("/search", params=params).status_code == 422


def test_no_match_returns_empty(client):
    r = client.get("/search", params={"q": "zzzzzz"})
    assert r.status_code == 200
    assert r.json()["count"] == 0


def test_timing_header(client):
    r = client.get("/search", params={"q": "الشمس"})
    assert float(r.headers["X-Process-Time-ms"]) >= 0
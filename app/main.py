import os
import time

from fastapi import FastAPI, HTTPException, Query, Request

from app.search import SearchIndex


def create_app(db_path=None):
    path = db_path or os.environ.get("RAG_DB_PATH", "data/arabic_rag.db")
    if not os.path.exists(path):
        raise FileNotFoundError(f"database not found: {path}")
    index = SearchIndex(path)
    app = FastAPI(title="Arabic RAG search (BM25)", version="0.1.0")

    @app.middleware("http")
    async def add_timing(request: Request, call_next):
        t0 = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Process-Time-ms"] = f"{(time.perf_counter() - t0) * 1000:.2f}"
        return response

    @app.get("/health")
    def health():
        return {"status": "ok", "chunks": len(index.rows)}

    @app.get("/search")
    def search(q: str = Query(..., min_length=2, max_length=300),
               k: int = Query(5, ge=1, le=20)):
        if not q.strip():
            raise HTTPException(status_code=422, detail="query must not be blank")
        results = index.search(q.strip(), k)
        return {"query": q, "k": k, "count": len(results), "results": results}

    return app
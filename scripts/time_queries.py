import statistics
import time

import httpx2 as httpx

QUERIES = ["ما هي النظم الموزعة", "الحوسبة السحابية", "الشبكات العصبونية",
           "الواقع المعزز", "قواعد البيانات"]
server_ms, total_ms = [], []
with httpx.Client(base_url="http://127.0.0.1:8000") as c:
    c.get("/health")
    for _ in range(20):
        for q in QUERIES:
            t0 = time.perf_counter()
            r = c.get("/search", params={"q": q, "k": 5})
            total_ms.append((time.perf_counter() - t0) * 1000)
            server_ms.append(float(r.headers["X-Process-Time-ms"]))


def stats(xs):
    xs = sorted(xs)
    return (f"median={statistics.median(xs):.1f} ms | "
            f"p95={xs[int(len(xs) * 0.95) - 1]:.1f} ms | max={xs[-1]:.1f} ms")


print("server side:", stats(server_ms))
print("round trip :", stats(total_ms))
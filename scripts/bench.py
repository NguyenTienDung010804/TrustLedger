"""Do thoi gian khoi dong lanh + tung endpoint demo (TestClient). Chay: backend/.venv/bin/python scripts/bench.py"""
import os, sys, time, tempfile, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{tmp}/bench.db"
sys.path.insert(0, os.path.join(ROOT, "backend"))
t0 = time.perf_counter()
from app.main import app, boot  # noqa
t1 = time.perf_counter()
boot()
t2 = time.perf_counter()
print(f"import {1000*(t1-t0):.0f}ms  boot {1000*(t2-t1):.0f}ms")
from fastapi.testclient import TestClient
c = TestClient(app)

def tm(label, fn, n=2):
    out = []
    for _ in range(n):
        s = time.perf_counter(); r = fn(); out.append(1000 * (time.perf_counter() - s))
    print(f"{label:34s} {r.status_code} first {out[0]:7.1f}ms  repeat {min(out[1:] or out):7.1f}ms")
    return r

for who in ("cafe", "produce", "fashion", "grocery"):
    r = tm(f"login {who}", lambda: c.post("/api/v1/auth/login", json={"email": f"{who}@demo.trustledger.app", "password": "Demo1234"}), 1)
    h = {"Authorization": "Bearer " + r.json()["access_token"]}
    for p in ("dashboard", "transactions", "forecast", "trust", "passport", "passport/summary", "passport/suggestions",
              "consents", "audit", "debts", "cic", "books/s1a", "agents/status"):
        tm(f"  {who} {p}", lambda: c.get("/api/v1/" + p, headers=h))
r = tm("login bank", lambda: c.post("/api/v1/auth/login", json={"email": "banker@greenbank.demo", "password": "Demo1234"}), 1)
h = {"Authorization": "Bearer " + r.json()["access_token"]}
r = tm("  bank profiles", lambda: c.get("/api/v1/bank/profiles", headers=h))
for p in r.json()[:3] if isinstance(r.json(), list) else []:
    tm(f"  bank profile {p.get('business_id') or p.get('id')}", lambda: c.get(f"/api/v1/bank/profiles/{p.get('business_id') or p.get('id')}", headers=h))
tm("health", lambda: c.get("/api/v1/health"))
shutil.rmtree(tmp)

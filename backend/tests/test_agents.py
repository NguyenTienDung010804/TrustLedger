import os
import tempfile
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
import httpx
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services import llm, tax_rules as R, agents as AG

P = "/api/v1"
KEYS = ("GROQ_API_KEY", "CEREBRAS_API_KEY", "CLOUDFLARE_ACCOUNT_ID", "CLOUDFLARE_API_TOKEN", "CF_ACCOUNT_ID", "CF_API_TOKEN")


@pytest.fixture(autouse=True)
def no_keys(monkeypatch):
    for k in KEYS + ("WORKER_SECRET",):
        monkeypatch.delenv(k, raising=False)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def H(c, email="cafe@demo.trustledger.app"):
    r = c.post(f"{P}/auth/login", json={"email": email, "password": "Demo1234"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}


def test_tax_math():
    r = R.compute(100_000_000, 600_000_000, 2)
    assert (r["vat"], r["pit"], r["total"]) == (5_000_000, 2_000_000, 7_000_000)
    assert R.compute(100_000_000, 600_000_000, 1)["total"] == 1_500_000
    assert R.compute(100_000_000, 600_000_000, 3)["total"] == 4_500_000
    assert R.compute(100_000_000, 600_000_000, 4)["total"] == 3_000_000
    assert R.compute(100_000_000, 400_000_000, 2)["total"] == 0


def test_threshold_env(monkeypatch):
    monkeypatch.setenv("REVENUE_EXEMPT", "1000000000")
    assert R.compute(100_000_000, 900_000_000, 2)["exempt"] is True
    assert R.threshold_rule()["needs_verification"] is True


def test_deadlines():
    d = {x["id"]: x["due"] for x in R.deadlines(2026)}
    assert d["Q1"] == "2026-04-30" and d["Q4"] == "2027-01-31" and d["Y"] == "2027-01-31"
    assert AG.period_months("Q2") == [4, 5, 6] and AG.period_months("year") == list(range(1, 13))


def test_router_no_keys():
    assert llm.providers() == [] and llm.complete([{"role": "user", "content": "hi"}]) is None
    assert llm.status()["enabled"] is False


def test_router_fallback(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setenv("CEREBRAS_API_KEY", "y")
    seen = []

    def h(req):
        seen.append((req.url.host, req.content.decode()))
        if "groq" in req.url.host:
            return httpx.Response(429)
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok [PHONE_1]"}}]})
    out = llm.complete([{"role": "user", "content": "goi 0912345678 nhe"}], transport=httpx.MockTransport(h))
    assert out["provider"] == "cerebras" and out["text"] == "ok 0912345678"
    assert all("0912345678" not in body for _, body in seen)


def test_router_all_fail(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "x")
    out = llm.complete([{"role": "user", "content": "a"}], transport=httpx.MockTransport(lambda r: httpx.Response(503)))
    assert out is None


def test_mask():
    t, tb = llm.mask("MST 0101234567, TK 19034567890123, a@b.vn")
    assert "0101234567" not in t and "19034567890123" not in t and "a@b.vn" not in t
    assert llm.unmask(t, tb) == "MST 0101234567, TK 19034567890123, a@b.vn"


def test_agent_endpoints(client):
    h = H(client)
    s = client.get(f"{P}/agents/status", headers=h).json()
    assert s["ai"]["enabled"] is False and s["worker"]["mode"] == "inline"
    r = client.post(f"{P}/agents/cashflow/run", json={"lang": "en"}, headers=h)
    assert r.status_code == 200 and r.json()["status"] == "done"
    res = r.json()["result"]
    assert res["summary"]["source"] == "template" and "reconciliation" in res and "forecast" in res
    last = client.get(f"{P}/agents/cashflow", headers=h).json()["last"]
    assert last["id"] == r.json()["id"]
    t = client.get(f"{P}/agents/tax?period=Q1&year=2026&lang=en", headers=h)
    assert t.status_code == 200
    tj = t.json()
    assert "not tax advice" in tj["disclaimer"] and len(tj["deadlines"]) == 5
    assert abs(tj["totals"]["total"] - sum(x["total"] for x in tj["rows"])) <= 2 * len(tj["rows"])
    assert client.get(f"{P}/agents/tax?period=bad", headers=h).status_code == 422
    a = client.post(f"{P}/agents/tax/ask", json={"question": "Thuế suất dịch vụ bao nhiêu?", "lang": "vi"}, headers=h).json()
    assert a["source"] == "template" and a["citations"]
    assert client.get(f"{P}/agents/status").status_code in (401, 403)


def test_worker_secret(client, monkeypatch):
    assert client.post(f"{P}/agents/worker").status_code == 403
    monkeypatch.setenv("WORKER_SECRET", "s3")
    assert client.post(f"{P}/agents/worker", headers={"X-Worker-Secret": "no"}).status_code == 401
    r = client.post(f"{P}/agents/worker", headers={"X-Worker-Secret": "s3"})
    assert r.status_code == 200 and "processed" in r.json()

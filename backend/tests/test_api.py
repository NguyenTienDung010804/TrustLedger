import os
import tempfile
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
import pytest
from fastapi.testclient import TestClient
from app.main import app

P = "/api/v1"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def login(c, email, pw="Demo1234"):
    r = c.post(f"{P}/auth/login", json={"email": email, "password": pw})
    return r


def H(c, email):
    return {"Authorization": "Bearer " + login(c, email).json()["access_token"]}


def test_login(client):
    r = login(client, "cafe@demo.vn")
    assert r.status_code == 200 and r.json()["user"]["role"] == "hkd"
    assert login(client, "cafe@demo.vn", "sai").status_code == 401
    assert client.get(f"{P}/dashboard", headers=H(client, "cafe@demo.vn")).json()["revenue_12m"] > 0


def test_nongsan_over_1_ty(client):
    d = client.get(f"{P}/dashboard", headers=H(client, "nongsan@demo.vn")).json()
    assert d["revenue_12m"] > 1_000_000_000


def test_consent_over_180_rejected(client):
    r = client.post(f"{P}/consents", json={"bank_id": 2, "scopes": ["passport"], "purpose": "x", "days": 181}, headers=H(client, "thoitrang@demo.vn"))
    assert r.status_code == 422


def test_revoke_blocks_bank(client):
    bank, hkd = H(client, "canbo@nganhangxanh.vn"), H(client, "cafe@demo.vn")
    profs = client.get(f"{P}/bank/profiles", headers=bank).json()
    assert len(profs) == 1
    bid = profs[0]["business_id"]
    assert client.get(f"{P}/bank/profiles/{bid}", headers=bank).status_code == 200
    # bank khác không có quyền
    assert client.get(f"{P}/bank/profiles/{bid}", headers=H(client, "canbo@nganhangsao.vn")).status_code == 403
    cid = client.get(f"{P}/consents", headers=hkd).json()[0]["id"]
    assert client.post(f"{P}/consents/{cid}/revoke", headers=hkd).status_code == 200
    assert client.get(f"{P}/bank/profiles/{bid}", headers=bank).status_code == 403
    assert client.get(f"{P}/bank/profiles", headers=bank).json() == []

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
    r = login(client, "cafe@demo.trustledger.app")
    assert r.status_code == 200 and r.json()["user"]["role"] == "hkd"
    assert login(client, "cafe@demo.trustledger.app", "sai").status_code == 401
    assert client.get(f"{P}/dashboard", headers=H(client, "cafe@demo.trustledger.app")).json()["revenue_12m"] > 0


def test_nongsan_over_1_ty(client):
    d = client.get(f"{P}/dashboard", headers=H(client, "produce@demo.trustledger.app")).json()
    assert d["revenue_12m"] > 1_000_000_000


def test_consent_over_180_rejected(client):
    r = client.post(f"{P}/consents", json={"bank_id": 2, "scopes": ["passport"], "purpose": "x", "days": 181}, headers=H(client, "produce@demo.trustledger.app"))
    assert r.status_code == 422


def test_revoke_blocks_bank(client):
    bank, hkd = H(client, "banker@greenbank.demo"), H(client, "cafe@demo.trustledger.app")
    profs = client.get(f"{P}/bank/profiles", headers=bank).json()
    assert len(profs) == 1
    bid = profs[0]["business_id"]
    assert client.get(f"{P}/bank/profiles/{bid}", headers=bank).status_code == 200
    # bank khác không có quyền
    assert client.get(f"{P}/bank/profiles/{bid}", headers=H(client, "banker@starbank.demo")).status_code == 403
    cid = client.get(f"{P}/consents", headers=hkd).json()[0]["id"]
    assert client.post(f"{P}/consents/{cid}/revoke", headers=hkd).status_code == 200
    assert client.get(f"{P}/bank/profiles/{bid}", headers=bank).status_code == 403
    assert client.get(f"{P}/bank/profiles", headers=bank).json() == []


# ---- bổ sung: bảo mật, phạm vi, nghiệp vụ ----
from datetime import timedelta, date
import jwt as pyjwt
from app.db import SessionLocal
from app.models import Consent, AuditLog, Transaction, Business, User, now_utc
from app.services import analytics as A


def biz_id(email):
    with SessionLocal() as db:
        return db.query(User).filter_by(email=email).first().business_id


def test_cross_tenant(client):
    cafe = biz_id("cafe@demo.trustledger.app")
    with SessionLocal() as db:
        tid = db.query(Transaction.id).filter_by(business_id=cafe).first()[0]
    r = client.patch(f"{P}/transactions/{tid}", json={"category": "Khác"}, headers=H(client, "produce@demo.trustledger.app"))
    assert r.status_code == 404
    assert client.get(f"{P}/bank/profiles/{cafe}", headers=H(client, "banker@starbank.demo")).status_code == 403


def test_scope_enforcement_and_single_active(client):
    hkd, bank = H(client, "produce@demo.trustledger.app"), H(client, "banker@starbank.demo")
    bid = biz_id("produce@demo.trustledger.app")
    assert client.post(f"{P}/consents", json={"bank_id": 2, "scopes": [], "days": 30}, headers=hkd).status_code == 422
    assert client.post(f"{P}/consents", json={"bank_id": 2, "scopes": ["all"], "days": 30}, headers=hkd).status_code == 422
    assert client.post(f"{P}/consents", json={"bank_id": 2, "scopes": ["passport", "health"], "days": 30}, headers=hkd).status_code == 200
    r = client.post(f"{P}/consents", json={"bank_id": 2, "scopes": ["passport", "passport"], "days": 30}, headers=hkd)
    assert r.status_code == 200 and r.json()["scopes"] == ["passport"] and r.json()["expires_at"].endswith("Z")
    assert sum(c["active"] for c in client.get(f"{P}/consents", headers=hkd).json() if c["bank_id"] == 2) == 1
    d = client.get(f"{P}/bank/profiles/{bid}", headers=bank).json()
    assert "passport" in d and "monthly" not in d and "health" not in d
    s = client.post(f"{P}/bank/profiles/{bid}/stress", json={"loan_amount": 1e8, "months": 12, "rate_pct": 10}, headers=bank)
    assert s.status_code == 403
    audit = client.get(f"{P}/audit", headers=hkd).json()
    assert any(a["action"] == "bank.view_profile" and a["actor_name"] == "Star Bank (Demo)" for a in audit)


def test_expired_consent_denied(client):
    hkd, bank = H(client, "produce@demo.trustledger.app"), H(client, "banker@greenbank.demo")
    bid = biz_id("produce@demo.trustledger.app")
    cid = client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["passport"], "days": 5}, headers=hkd).json()["id"]
    with SessionLocal() as db:
        db.get(Consent, cid).expires_at = now_utc() - timedelta(days=1)
        db.commit()
    assert client.get(f"{P}/bank/profiles/{bid}", headers=bank).status_code == 403
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(business_id=bid, action="bank.access_denied").count() >= 1


def test_days_bounds(client):
    hkd = H(client, "produce@demo.trustledger.app")
    for d in (0, 181):
        assert client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["passport"], "days": d}, headers=hkd).status_code == 422


def test_s2a_rates(client):
    for email, (vr, pr) in (("produce@demo.trustledger.app", (1.0, 0.5)), ("fashion@demo.trustledger.app", (5.0, 2.0))):
        s = client.get(f"{P}/books/s2a", headers=H(client, email)).json()
        assert s["vat_rate"] == vr and s["pit_rate"] == pr and s["legal_basis"]
        if s["year_revenue"] > A.REVENUE_EXEMPT:
            for r in s["rows"]:
                assert r["vat"] == round(r["revenue"] * vr / 100) and r["pit"] == round(r["revenue"] * pr / 100)
    q = client.get(f"{P}/books/s2a?quarter=1", headers=H(client, "produce@demo.trustledger.app")).json()
    assert len(q["rows"]) <= 3


def test_s2a_exempt_threshold(client):
    with SessionLocal() as db:
        b = Business(name="Nhỏ", tax_code="0100000000", industry_group=2)
        db.add(b); db.flush()
        db.add(Transaction(business_id=b.id, date=A.today_vn(), amount=10_000_000, direction="in", category="Doanh thu bán hàng", dedup_key="x"))
        db.commit()
        s = A.books_s2a(db, b.id)
    assert s["total_tax"] == 0 and s["note"] == "Doanh thu dưới ngưỡng chịu thuế"


def test_loan_inflow_not_revenue(client):
    bid = biz_id("cafe@demo.trustledger.app")
    with SessionLocal() as db:
        before = A.passport(db, bid)
        db.add(Transaction(business_id=bid, date=A.today_vn() - timedelta(days=40), amount=2_200_000_000, direction="in",
                           description="Giải ngân vay vốn", category="Vốn vay", dedup_key="loan-test"))
        db.commit()
        after = A.passport(db, bid)
        assert after["suggested_limit"] == before["suggested_limit"] and after["revenue_12m"] == before["revenue_12m"]
        assert any(m["loan_in"] == 2_200_000_000 for m in A.monthly(db, bid))
        db.query(Transaction).filter_by(dedup_key="loan-test").delete(); db.commit()


def test_no_data_grade_e(client):
    with SessionLocal() as db:
        b = Business(name="Mới", tax_code="0100000001", industry_group=1)
        db.add(b); db.commit()
        p = A.passport(db, b.id)
    assert p["grade"] == "E" and p["suggested_limit"] == 0 and "Chưa đủ dữ liệu" in p["reasons"][0]


def test_stress_validation_and_dscr(client):
    hkd = H(client, "cafe@demo.trustledger.app")
    for body in ({"loan_amount": 1e8, "months": 12, "rate_pct": -1200}, {"loan_amount": -5, "months": 12, "rate_pct": 10},
                 {"loan_amount": 1e8, "months": 0, "rate_pct": 10}):
        r = client.post(f"{P}/passport/stress", json=body, headers=hkd)
        assert r.status_code == 422 and r.json()["detail"].startswith("Dữ liệu không hợp lệ")
    with SessionLocal() as db:
        b = Business(name="DSCR", tax_code="0100000002", industry_group=1)
        db.add(b); db.flush()
        for i, k in enumerate(A.month_keys(today=A.today_vn())[:-1]):
            d = date.fromisoformat(k + "-10")
            db.add_all([Transaction(business_id=b.id, date=d, amount=100_000_000, direction="in", category="Doanh thu bán hàng", dedup_key=f"r{i}"),
                        Transaction(business_id=b.id, date=d, amount=60_000_000, direction="out", category="Nguyên vật liệu", dedup_key=f"o{i}"),
                        Transaction(business_id=b.id, date=d, amount=10_000_000, direction="out", category="Trả nợ vay", dedup_key=f"d{i}")])
        db.commit()
        s = A.stress(db, b.id, 120_000_000, 12, 0)
    # (100tr - 60tr) / (10tr khoản mới + 10tr nợ cũ) = 2.0
    assert s["scenarios"][0]["dscr"] == 2.0 and s["scenarios"][2]["dscr"] == 0.0


def test_csv_dedupe(client):
    hkd = H(client, "produce@demo.trustledger.app")
    csv = "Ngày;Số tiền;Diễn giải\n01/03/2026;150000;Bán áo test\n02/03/2026;-50000;Mua túi test\n03/03/2026;275000;Bán váy test\n".encode()
    r1 = client.post(f"{P}/ingest/file", files={"file": ("a.csv", csv, "text/csv")}, headers=hkd).json()
    r2 = client.post(f"{P}/ingest/file", files={"file": ("a.csv", csv, "text/csv")}, headers=hkd).json()
    assert r1["added"] == 3 and r2 == {"added": 0, "duplicates": 3}
    r = client.post(f"{P}/ingest/file", files={"file": ("b.csv", b"x;y\n1;2\n", "text/csv")}, headers=hkd)
    assert r.status_code == 422


def test_forged_jwt(client):
    tok = pyjwt.encode({"sub": "1", "role": "hkd"}, "wrong-secret-wrong-secret-wrong-secret!!", algorithm="HS256")
    assert client.get(f"{P}/dashboard", headers={"Authorization": f"Bearer {tok}"}).status_code == 401
    from app.security import SECRET
    tok = pyjwt.encode({"sub": "1", "role": "bank", "exp": 9999999999}, SECRET, algorithm="HS256")  # vai trò không khớp
    assert client.get(f"{P}/auth/me", headers={"Authorization": f"Bearer {tok}"}).status_code == 401


def test_ai_validation(client, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr("app.services.ai.load_dotenv", lambda *a, **k: None)
    hkd = H(client, "cafe@demo.trustledger.app")
    assert client.post(f"{P}/ai/chat", json={"messages": [{"role": "user", "content": "chào"}]}, headers=hkd).status_code == 503
    assert client.post(f"{P}/ai/chat", json={"messages": [{"role": "user", "content": "x" * 2001}]}, headers=hkd).status_code == 422
    assert client.post(f"{P}/ai/chat", json={"messages": [{"content": "x"}]}, headers=hkd).status_code == 422


def test_forecast_points(client):
    hkd = H(client, "cafe@demo.trustledger.app")
    for days in (30, 90):
        f = client.get(f"{P}/forecast?days={days}", headers=hkd).json()
        fut = [p for p in f["points"] if "actual" not in p]
        assert len(fut) == days and f["confidence"] == "80%"


def test_health_public_and_errors_vi(client):
    h = client.get(f"{P}/health").json()
    assert "boot_error" not in h and h["status"] in ("ok", "degraded")
    assert client.get(f"{P}/khong-co").json()["detail"] == "Không tìm thấy"
    assert client.post(f"{P}/auth/register", json={}).json()["detail"].startswith("Dữ liệu không hợp lệ")


def test_login_rate_limit(client, monkeypatch):
    from app import ratelimit as RL
    monkeypatch.setenv("RATE_LIMIT_SCALE", "1")
    RL.reset()
    xf = {"X-Forwarded-For": "203.0.113.7"}
    for _ in range(10):
        r = client.post(f"{P}/auth/login", json={"email": "nobody@demo.vn", "password": "sai"}, headers=xf)
        assert r.status_code == 401
    r = client.post(f"{P}/auth/login", json={"email": "nobody@demo.vn", "password": "sai"}, headers=xf)
    assert r.status_code == 429 and r.headers.get("retry-after")
    # Lockout theo IP + email: người dùng khác IP vẫn đăng nhập được (không khóa được tài khoản demo của người khác)
    other = {"X-Forwarded-For": "198.51.100.9"}
    assert client.post(f"{P}/auth/login", json={"email": "nobody@demo.vn", "password": "sai"}, headers=other).status_code == 401
    ok = client.post(f"{P}/auth/login", json={"email": "cafe@demo.trustledger.app", "password": "Demo1234"}, headers=other)
    assert ok.status_code == 200
    # Email không tồn tại không ghi AuditLog
    with SessionLocal() as db:
        assert db.query(AuditLog).filter(AuditLog.detail == "nobody@demo.vn").count() == 0
    RL.reset()


def test_register_rate_limit_and_long_password(client, monkeypatch):
    from app import ratelimit as RL
    monkeypatch.setenv("RATE_LIMIT_SCALE", "1")
    RL.reset()
    xf = {"X-Forwarded-For": "192.0.2.44"}
    body = {"email": "longpw@example.com", "password": "ạ" * 40, "name": "A", "business_name": "B", "tax_code": "0123456789",
            "industry_group": 1, "agree": True}
    r = client.post(f"{P}/auth/register", json=body, headers=xf)
    assert r.status_code == 422 and "72" in r.json()["detail"]
    for _ in range(4):
        client.post(f"{P}/auth/register", json={**body, "password": "x"}, headers=xf)
    assert client.post(f"{P}/auth/register", json=body, headers=xf).status_code == 429
    RL.reset()


def test_verify_rate_limit_db_backed(client, monkeypatch):
    from app import ratelimit as RL
    from app.models import RateHit
    monkeypatch.setenv("RATE_LIMIT_SCALE", "0.1")  # 30 * 0.1 = 3 lượt/phút
    RL.reset()
    xf = {"X-Forwarded-For": "192.0.2.99"}
    codes = [client.get(f"{P}/verify/TL-2026-NOPE", headers=xf).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]
    RL.reset()  # xóa bộ nhớ: lớp CSDL vẫn chặn (giống instance serverless khác)
    assert client.get(f"{P}/verify/TL-2026-NOPE", headers=xf).status_code == 429
    with SessionLocal() as db:
        assert db.query(RateHit).filter(RateHit.key.like("verify:192.0.2.99|%")).count() == 1


def test_error_messages_localized(client):
    r = client.get(f"{P}/dashboard", headers={"X-Lang": "en"})
    assert r.status_code == 401 and r.json()["detail"] == "You are not signed in"
    assert client.get(f"{P}/dashboard").json()["detail"] == "Chưa đăng nhập"
    assert client.post(f"{P}/auth/register?lang=en", json={}).json()["detail"].startswith("Invalid input")
    h = client.get(f"{P}/health")
    assert h.json() == {"status": "ok"} and h.headers["x-content-type-options"] == "nosniff" and h.headers["cache-control"] == "no-store"


def test_idor_other_business_objects(client):
    a, b = H(client, "cafe@demo.trustledger.app"), H(client, "produce@demo.trustledger.app")
    tid = client.get(f"{P}/transactions", headers=a).json()["items"][0]["id"]
    assert client.patch(f"{P}/transactions/{tid}", json={"category": "Khác"}, headers=b).status_code == 404
    d = client.post(f"{P}/debts", json={"lender": "IDOR Lender", "outstanding": 1000, "monthly_payment": 10, "debt_group": 1}, headers=a)
    did = d.json()["id"]
    assert client.delete(f"{P}/debts/{did}", headers=b).status_code == 404
    assert client.delete(f"{P}/debts/{did}", headers=a).status_code == 200
    items = client.get(f"{P}/consents", headers=a).json()
    assert items and client.post(f"{P}/consents/{items[0]['id']}/revoke", headers=b).status_code == 404
    # Ngân hàng không xem được hồ sơ chưa cấp quyền; hộ kinh doanh không gọi được API ngân hàng
    bank = H(client, "banker@starbank.demo")
    assert client.get(f"{P}/bank/profiles/999999", headers=bank).status_code in (403, 404)
    assert client.get(f"{P}/bank/profiles", headers=a).status_code == 403


def test_tampered_token_rejected(client):
    import jwt
    forged = jwt.encode({"sub": "1", "role": "bank"}, "trustledger-demo|local", algorithm="HS256")
    assert client.get(f"{P}/auth/me", headers={"Authorization": "Bearer " + forged}).status_code == 401


def test_audit_chain_verify(client):
    r = client.get(f"{P}/audit/verify", headers=H(client, "cafe@demo.trustledger.app")).json()
    assert r["ok"] is True and r["checked"] > 0 and r["first_broken_id"] is None
    with SessionLocal() as db:
        from app.models import verify_audit_chain
        a = db.query(AuditLog).order_by(AuditLog.id.desc()).offset(1).first()
        orig = a.detail
        a.detail = "tampered"
        db.commit()
        bad = verify_audit_chain(db)
        assert bad["ok"] is False and bad["first_broken_id"] is not None
        a.detail = orig
        db.commit()
    assert verify_audit_chain(SessionLocal())["ok"]


def test_simulate_only_for_demo_accounts(client):
    from app.services import cic as CIC
    body = {"email": "realowner@example.com", "password": "Strongpass1", "name": "R", "business_name": "Real Shop",
            "tax_code": "0123456780", "industry_group": 1, "agree": True}
    tok = client.post(f"{P}/auth/register", json=body).json()["access_token"]
    h = {"Authorization": "Bearer " + tok}
    q = client.post(f"{P}/cic/request", json={"consent": True, "consent_version": CIC.CONSENT_VERSION}, headers=h).json()
    assert q["demo_mode"] is False
    assert client.post(f"{P}/cic/request/{q['request']['id']}/simulate", headers=h).status_code == 404


def test_xlsx_bomb_and_bad_files_rejected(client):
    import io
    import zipfile
    h = H(client, "cafe@demo.trustledger.app")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("xl/worksheets/sheet1.xml", b"<a>" + b"0" * 40_000_000 + b"</a>")
    r = client.post(f"{P}/ingest/file", files={"file": ("bomb.xlsx", buf.getvalue(), "application/octet-stream")}, headers=h)
    assert r.status_code == 422
    r = client.post(f"{P}/ingest/file", files={"file": ("junk.xlsx", b"not a zip at all", "application/octet-stream")}, headers=h)
    assert r.status_code == 422
    deep = b"<a>" * 50000 + b"</a>" * 50000
    assert client.post(f"{P}/ingest/file", files={"file": ("deep.xml", deep, "text/xml")}, headers=h).status_code == 422
    many = "Ngay,So tien,Mo ta\n" + "".join(f"2025-01-01,{i + 1000},x{i}\n" for i in range(6000))
    assert client.post(f"{P}/ingest/file", files={"file": ("many.csv", many.encode(), "text/csv")}, headers=h).status_code == 413


def _mk_biz(db, name, kinds):
    """Tạo HKD 6 tháng dữ liệu; kinds: danh sách source_kind luân phiên cho doanh thu."""
    b = Business(name=name, tax_code="0109999999", industry_group=2)
    db.add(b); db.flush()
    today = A.today_vn()
    n = 0
    for d in range(0, 180):
        day = today - timedelta(days=d)
        db.add(Transaction(business_id=b.id, date=day, amount=3_000_000 + (d % 7) * 137_000, direction="in",
                           category="Doanh thu bán hàng", source_kind=kinds[d % len(kinds)], dedup_key=f"{name}-in-{d}"))
        if d % 3 == 0:
            db.add(Transaction(business_id=b.id, date=day, amount=4_100_000 + (d % 5) * 53_000, direction="out",
                               category="Nhập hàng", source_kind=kinds[d % len(kinds)], dedup_key=f"{name}-out-{d}"))
        n += 1
    db.commit()
    return b.id


def test_evidence_bank_beats_photo(client):
    with SessionLocal() as db:
        bank_id = _mk_biz(db, "Bank Heavy", ["bank"] * 9 + ["photo"])
        photo_id = _mk_biz(db, "Photo Heavy", ["photo"] * 9 + ["bank"])
        pb, pp = A.passport(db, bank_id, lang="en"), A.passport(db, photo_id, lang="en")
    assert pb["evidence"]["score"] > pp["evidence"]["score"] + 20
    assert pb["score"] > pp["score"]
    assert pb["suggested_limit"] >= pp["suggested_limit"]
    assert ORDER_G.index(pb["grade"]) <= ORDER_G.index(pp["grade"])
    tiers = {s["kind"]: s["tier"] for s in pb["evidence"]["sources"]}
    assert tiers == {"bank": "B", "photo": "D"}
    assert pp["evidence"]["score"] < 40 and pp["suggested_limit"] == 0 and "Insufficient evidence" in pp["reasons"][0]
    assert "photos" in pp["evidence"]["sources"][0]["rationale"]


ORDER_G = "ABCDE"


def test_passport_contract_and_lang(client):
    hkd = H(client, "cafe@demo.trustledger.app")
    vi = client.get(f"{P}/passport", headers=hkd).json()
    en = client.get(f"{P}/passport?lang=en", headers=hkd).json()
    for p in (vi, en):
        for k in ("business", "score", "grade", "revenue_12m", "avg_monthly_net", "reasons", "suggested_limit",
                  "evidence", "metrics", "pillars", "monthly", "document", "methodology_version"):
            assert k in p
        assert len(p["monthly"]) == 12 and set(p["monthly"][0]) >= {"month", "income", "expense", "net"}
        d = p["document"]
        assert d["id"].startswith("TL-") and d["issued_at"].endswith("Z") and len(d["sha256"]) == 64
        assert d["verify_url"].endswith(f"/verify/{d['id']}") and d["verify_url"].startswith("http")
        e = p["evidence"]
        assert 0 <= e["score"] <= 100 and e["grade"] in "ABCDE" and e["sources"]
        assert {"kind", "label", "tier", "weight", "tx_count", "amount_share_pct", "rationale"} <= set(e["sources"][0])
        assert {"months_of_data", "dscr_at_limit", "cash_buffer_days", "max_monthly_drawdown"} <= set(p["metrics"])
        assert {"key", "name", "score", "max", "weight_pct", "reason"} <= set(p["pillars"][0])
    assert vi["pillars"][0]["name"] != en["pillars"][0]["name"]
    assert any(s["label"].startswith("Sao kê") for s in vi["evidence"]["sources"])
    assert any(s["label"].startswith("Bank statement") for s in en["evidence"]["sources"])
    # nội dung không đổi -> dùng lại tài liệu
    assert client.get(f"{P}/passport", headers=hkd).json()["document"]["id"] == vi["document"]["id"]
    assert client.get(f"{P}/passport?lang=fr", headers=hkd).status_code == 422


def test_passport_pdf_and_verify(client):
    hkd = H(client, "cafe@demo.trustledger.app")
    for lang in ("vi", "en"):
        r = client.get(f"{P}/passport/pdf?lang={lang}", headers=hkd)
        assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
        assert r.content[:4] == b"%PDF" and "attachment" in r.headers["content-disposition"]
    doc = client.get(f"{P}/passport", headers=hkd).json()["document"]
    v = client.get(f"{P}/verify/{doc['id']}").json()
    assert v["valid"] is True and v["sha256"] == doc["sha256"] and v["revoked"] is False and v["grade"]
    assert "***" in v["business_name_masked"] and set(v) == {"valid", "status", "id", "issued_to", "copy_no", "copy_issued_at", "pdf_sha256", "copies_issued",
                                                 "business_name_masked", "issued_at", "valid_until", "sha256", "grade", "revoked", "expired", "model_version",
                                                     "methodology_version", "supersedes", "superseded_by"}
    assert v["model_version"] == "TL-SCORE-3.0" and v["expired"] is False
    u = client.get(f"{P}/verify/TL-2026-DEADBEEF").json()
    assert u["valid"] is False
    assert client.get(f"{P}/passport/pdf").status_code == 401
    with SessionLocal() as db:
        assert db.query(AuditLog).filter_by(action="passport.pdf").count() >= 2


def test_bank_pdf_scope(client):
    hkd = H(client, "produce@demo.trustledger.app")
    bank = H(client, "banker@greenbank.demo")
    bid = biz_id("produce@demo.trustledger.app")
    assert client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["monthly"], "days": 10}, headers=hkd).status_code == 200
    assert client.get(f"{P}/bank/profiles/{bid}/pdf", headers=bank).status_code == 403
    assert client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["passport"], "days": 10}, headers=hkd).status_code == 200
    r = client.get(f"{P}/bank/profiles/{bid}/pdf?lang=en", headers=bank)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    p = client.get(f"{P}/bank/profiles/{bid}?lang=en", headers=bank).json()["passport"]
    assert p["document"]["id"].startswith("TL-") and p["evidence"]["sources"][0]["label"]

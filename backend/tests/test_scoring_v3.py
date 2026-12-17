"""TL-SCORE-3.0: bộ kiểm tra toàn vẹn (từng họ quy tắc), hạng bằng chứng, bộ gợi ý, hồ sơ seed và luồng chặn chia sẻ."""
from datetime import date, datetime, timedelta
import pytest
from app.services import integrity as IG, passport as PS, analytics as A
from app.services.evidence import tier_of
from app.services.suggest import suggest
from tests.test_api import client, H, P, biz_id  # noqa: F401
from app.db import SessionLocal
from app.models import AuditLog, audit_hash

TODAY = date(2026, 12, 16)
Row = A.Row
ORDER = "ABCDE"


def base(days=210, src="bank", amt=2_000_000, created_lag=0):
    rows = []
    for d in range(days, -1, -1):
        day = TODAY - timedelta(days=d)
        ca = datetime.combine(day, datetime.min.time()) + timedelta(days=created_lag, hours=10)
        rows.append(Row(day, amt + (d % 9) * 37_000, "in", "Doanh thu bán hàng", src, False, f"Khach {d % 12}", "Ban hang", ca, None, len(rows)))
        if d % 7 == 0:
            rows.append(Row(day, 6_000_000, "out", "Nguyên vật liệu", "bank", False, "Nha cung cap", "Nhap hang", ca, None, len(rows)))
    return rows


def ctx(**kw):
    c = {"name": "Test", "tax_code": "", "industry_group": 2, "sector": "services", "owner_name": "Pham Van Owner",
         "cash_balance": None, "declared_revenue_12m": None, "tax_filing_date": None, "debts": [],
         "representation": {"at": "2026-01-01T00:00:00Z", "version": "REP-1.0"}, "recent_edits": 0, "passport_history": [], "sim": {}}
    c.update(kw)
    return c


def run(rows, **kw):
    rows = sorted(rows, key=lambda r: r.date)
    return IG.run(rows, ctx(**kw), TODAY, "en")


def ids(res, sev=None):
    return {s["id"] for s in res["signals"] if sev is None or s["severity"] == sev}


def add(rows, d, amt, direction, cp, src="bank", desc="x", lag=0, cat=None):
    day = TODAY - timedelta(days=d)
    rows.append(Row(day, amt, direction, cat or ("Doanh thu bán hàng" if direction == "in" else "Khác"), src, False, cp, desc,
                    datetime.combine(day, datetime.min.time()) + timedelta(days=lag, hours=9), None, len(rows)))


def test_clean_ledger_has_23_checks_and_I_1():
    r = run(base())
    assert len(r["checks"]) == 23 and [c["id"] for c in r["checks"]] == IG.RULES
    assert r["I"] == 1.0 and r["status"] == "clear"
    na = {c["id"] for c in r["checks"] if c["result"] == "n/a"}
    assert {"IG07", "IG17", "IG20", "IG21"} <= na  # dữ liệu chưa thu thập vẫn hiện trong danh sách
    assert all(c["detail"] for c in r["checks"])


def test_round_trip_pair_excluded():
    rows = base()
    for k, d in enumerate((20, 40, 60)):
        add(rows, d, 60_000_000, "in", "Nguyễn Văn Hải")
        add(rows, d - 2, 59_000_000, "out", "NGUYEN VAN HAI")  # chuẩn hóa: bỏ dấu, chữ thường
    r = run(rows, sector="other")
    assert "IG01" in ids(r, "high") and "IG02" in ids(r)
    assert sum(1 for v in r["excluded"].values() if v == "IG01") == 3
    assert r["I"] == pytest.approx(1 - 0.15 - 0.05)


def test_window_dressing_spike():
    rows = base()
    for k in range(10):
        add(rows, 2 + k * 2, 15_000_000, "in", f"Khach moi {k}")
    r = run(rows)
    assert "IG04" in ids(r, "high")
    assert any(v == "IG04" for v in r["excluded"].values())


def test_structuring_six_9_8m_inflows():
    rows = base(amt=300_000)
    rows = [x for x in rows if not (x.direction == "in" and x.date > TODAY - timedelta(days=30) and x.date.day % 3)]
    for k in range(6):
        add(rows, 3 + k * 4, 9_800_000, "in", f"Payer {k}")
    r = run(rows)
    assert "IG06" in ids(r, "warn")


def test_late_batch_and_onboarding_excluded():
    rows = base()
    # lô khởi tạo (dòng đầu tiên nhập muộn hàng loạt) không bị tính là ghi muộn
    assert "IG09" not in ids(run(rows))
    late = [x._replace(created_at=datetime.combine(x.date, datetime.min.time()) + timedelta(days=60), import_batch_id="late")
            if x.direction == "in" and 70 < (TODAY - x.date).days < 150 else x for x in rows]
    r = run(late)
    assert "IG09" in ids(r, "high") and r["late"]
    tr, w = tier_of(late[[i for i in r["late"]][0]], late_days=60)
    assert tr == "D-" and w <= 0.15


def test_hidden_debt_critical_until_declared():
    rows = base()
    for m in range(4):
        add(rows, 10 + 30 * m, 8_500_000, "out", "Cong ty Tai chinh FE Credit", desc="Tra gop khoan vay")
    r = run(rows)
    assert "IG16" in ids(r, "critical") and r["I"] == 0 and r["critical"]
    r2 = run(rows, debts=[{"lender": "FE", "monthly_payment": 8_500_000, "debt_group": 1}])
    assert "IG16" not in ids(r2)


def test_self_transfer_round_numbers_concentration_tax_gap():
    rows = base(src="file", amt=1_000_000)  # toàn số tròn 100k? -> không: +37k mỗi bậc
    rows = [x._replace(amount=round(x.amount / 100_000) * 100_000) if x.direction == "in" else x for x in rows]
    add(rows, 5, 20_000_000, "in", "Pham Van Owner")  # tên chủ hộ
    for d in range(1, 120, 2):
        add(rows, d, 4_000_000, "in", "Dai ly lon", src="file")
    r = run(rows, sector="grocery", declared_revenue_12m=100_000_000)
    assert "IG03" in ids(r, "info") and "IG03" in r["excluded"].values()
    assert "IG12" in ids(r, "warn")
    assert "IG13" in ids(r, "warn")
    assert "IG15" in ids(r) and next(s for s in r["signals"] if s["id"] == "IG15")["severity"] == "critical"


def test_bulk_edit_and_reissue():
    r = run(base(), recent_edits=100, passport_history=["B", "C", "B"])
    assert {"IG10", "IG22"} <= ids(r)


def test_evidence_tier_rules():
    x = base()[0]
    assert tier_of(x._replace(source_kind="bank"), integrity_downgrade=True) == ("B-", 0.6)
    assert tier_of(x._replace(source_kind="tax_filing"))[0] == "B+"
    assert tier_of(x._replace(source_kind="e_invoice"), three_way=True)[1] == pytest.approx(0.8)
    assert tier_of(x._replace(source_kind="photo"), late_days=40, matched=True)[0] == "D"  # khớp thì không hạ D-


def test_build_core_formula_and_pd_band():
    p = PS.build_core(base(400), TODAY, ctx(), "en")
    assert p["score"] == round((0.65 * p["financial_score"] + 0.35 * p["evidence_score"]) * (0.6 + 0.4 * p["integrity_I"]))
    assert p["pd_band"]["calibrated"] is False and "Not a calibrated probability of default" in p["pd_band"]["label"]
    assert len(p["params_hash"]) == 64 and p["params_hash"] == PS.params_hash()
    assert sum(x["weight_pct"] for x in p["pillars"][:5]) == 100
    lc = p["limit_calc"]
    assert {"l_rev", "l_ann", "l_dscr", "l_first", "binding", "integrity_multiplier"} <= set(lc)
    assert p["suggested_limit"] <= min(lc["l_rev"], lc["l_ann"], lc["l_dscr"], lc["l_first"])
    neg = [r for r in p["reason_codes"] if r["polarity"] == "negative"]
    assert len(neg) <= 4 and all(r["code"].startswith("R") for r in neg)
    assert p["assurance"]["limitations"] and "ISAE 3000" in p["assurance"]["scope"]


def test_suggestions_simulation_and_anti_gaming():
    rows = base(400, src="photo")
    c = ctx()
    p = PS.build_core(rows, TODAY, c, "en")
    sg = suggest(rows, TODAY, c, p, "en")
    assert sg and len(sg) <= 6 and sg[0]["priority"] == 1
    s01 = next(x for x in sg if x["rule"] == "S01")
    assert s01["est_points"] > 0 and "internal transfers are excluded" in s01["body"]
    for x in sg:
        assert {"id", "priority", "effort", "est_points", "est_limit_delta", "title", "body", "action"} <= set(x)
        assert "increase revenue" not in (x["title"] + x["body"]).lower()


@pytest.fixture(scope="module")
def seeded(client):  # noqa: F811
    out = {}
    with SessionLocal() as db:
        for k in ("cafe", "produce", "fashion", "grocery"):
            out[k] = A.passport(db, biz_id(f"{k}@demo.trustledger.app"), lang="en")
    return out


def test_seed_profiles(seeded):
    cafe, ns, fr, tp = seeded["cafe"], seeded["produce"], seeded["fashion"], seeded["grocery"]
    assert cafe["grade"] in "AB" and cafe["integrity_I"] == 1.0 and cafe["status"] == "ok"
    assert ns["grade"] == "C" and "under_12m" in ns["evidence"]["cap_keys"]
    assert {"IG01", "IG04", "IG09", "IG12", "IG16"} <= {s["id"] for s in fr["integrity"]["signals"]}
    assert fr["integrity_I"] == 0 and fr["grade"] == ("D" if fr["score"] >= 35 else "E") and fr["suggested_limit"] == 0 and fr["status"] == "blocked"
    assert tp["status"] == "building" and "few_months" in tp["evidence"]["cap_keys"]
    assert ORDER.index(cafe["grade"]) < ORDER.index(ns["grade"]) < ORDER.index(tp["grade"])
    assert len(fr["integrity"]["checks"]) == 23


def test_fraud_share_409_and_summary(client):  # noqa: F811
    h = H(client, "fashion@demo.trustledger.app")
    r = client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["passport"], "days": 30}, headers=h)
    assert r.status_code == 409 and r.json()["detail"]["code"] == "passport_blocked"
    s = client.get(f"{P}/passport/summary?lang=en", headers=h).json()
    assert s["status"] == "blocked" and s["integrity_status"] == "alert" and s["suggested_limit"] == 0
    assert s["suggestions"] and len(s["reason_codes"]) <= 3
    assert client.get(f"{P}/passport/pdf?lang=en", headers=h).content[:4] == b"%PDF"


def test_owner_view_suggestions_not_in_bank_view(client):  # noqa: F811
    h = H(client, "cafe@demo.trustledger.app")
    p = client.get(f"{P}/passport?lang=vi", headers=h).json()
    assert "suggestions" in p and "integrity" in p and "assurance" in p and p["document"]["model_version"] == "TL-SCORE-3.0"
    sg = client.get(f"{P}/passport/suggestions?lang=en", headers=h).json()
    assert set(sg) == {"score", "grade", "items"}
    s = client.get(f"{P}/passport/summary", headers=h).json()
    assert {"grade", "score", "evidence_score", "suggested_limit", "integrity_status", "suggestions", "delta_vs_last_month"} <= set(s)
    bank = H(client, "banker@starbank.demo")
    hn = H(client, "produce@demo.trustledger.app")
    assert client.post(f"{P}/consents", json={"bank_id": 2, "scopes": ["passport"], "days": 30}, headers=hn).status_code == 200
    bp = client.get(f"{P}/bank/profiles/{biz_id('produce@demo.trustledger.app')}", headers=bank).json()["passport"]
    assert "suggestions" not in bp and len(bp["integrity"]["checks"]) == 23


def test_representation_and_debt_group_knockout(client):  # noqa: F811
    r = client.post(f"{P}/auth/register", json={"email": "moi3@demo.vn", "password": "Demo1234", "name": "Moi", "business_name": "HKD Moi",
                                                "tax_code": "0101010101", "industry_group": 1, "agree": True})
    assert r.status_code == 200
    h = H(client, "moi3@demo.vn")
    assert client.get(f"{P}/representation", headers=h).json()["accepted"] is False
    assert client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["passport"], "days": 10}, headers=h).status_code == 409
    rep = client.get(f"{P}/representation?lang=en", headers=h).json()
    assert len(rep["items"]) == 4
    assert client.post(f"{P}/representation", json={"version": rep["version"], "accept_all": True}, headers=h).status_code == 200
    assert client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["passport"], "days": 10}, headers=h).status_code == 200
    d = client.post(f"{P}/debts", json={"lender": "Bank X", "monthly_payment": 1_000_000, "debt_group": 3}, headers=h).json()
    with SessionLocal() as db:
        p = A.passport(db, biz_id("moi3@demo.vn"))
    assert p["status_reasons"] == ["debt_group"] or p["grade"] == "E"
    assert client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["passport"], "days": 10}, headers=h).status_code == 409
    assert client.delete(f"{P}/debts/{d['id']}", headers=h).status_code == 200
    assert client.post(f"{P}/debts", json={"none": True}, headers=h).json()["none"] is True


def test_audit_log_hash_chain(client):  # noqa: F811
    with SessionLocal() as db:
        logs = db.query(AuditLog).order_by(AuditLog.id).all()
    assert len(logs) > 3 and logs[0].prev_hash == "genesis"
    for a, b in zip(logs, logs[1:]):
        assert b.prev_hash == audit_hash(a.prev_hash, a)

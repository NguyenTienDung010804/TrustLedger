"""Hộ chiếu có CIC: tác động lên điểm, giới hạn hạng, điều kiện loại, tín hiệu nợ chưa khai báo, báo cáo cũ, API tải lên/nhập tay/yêu cầu."""
from datetime import timedelta
from app.services import passport as PS, cic as CIC
from app.services.suggest import suggest
from tests.test_api import client, H, P, biz_id  # noqa: F401
from tests.test_scoring_v3 import base, ctx, TODAY


def rep(**kw):
    r = {"id": 1, "source": "upload", "report_date": (TODAY - timedelta(days=10)).isoformat(), "cic_score": 650, "score_band": "good",
         "debt_group": 1, "total_outstanding": 0, "monthly_debt_service": 0, "lenders_count": 0, "has_bad_debt_5y": False,
         "card_overdue": False, "verified": True}
    r.update(kw)
    return r


def core(c, rows=None):
    rows = sorted(rows or base(days=400), key=lambda r: r.date)
    return PS.build_core(rows, TODAY, c, "en")


def test_no_cic_is_neutral_and_suggests_attach():
    c = ctx()
    p = core(c)
    assert p["cic"]["status"] == "none" and p["cic"]["bonus_points"] == 0 and not p["cic"]["badge"]
    rows = sorted(base(days=400), key=lambda r: r.date)
    sg = suggest(rows, TODAY, c, p, "en", limit=20)
    s16 = next(x for x in sg if x["rule"] == "S16")
    assert s16["est_points"] > 0 and s16["kind"] == "attach_cic"


def test_verified_group1_bonus_and_verified_signals():
    p0 = core(ctx())
    p1 = core(ctx(cic=rep()))
    assert p1["cic"]["status"] == "verified" and p1["cic"]["badge"] and p1["cic"]["bonus_points"] == CIC.BONUS_VERIFIED
    assert p1["cic"]["verified_signals"] == ["debt_declared", "debt_group"]
    conduct = next(x for x in p1["pillars"] if x["key"] == "conduct")
    sig = {s["key"]: s["score"] for s in conduct["signals"]}
    assert sig["debt_declared"] == 100 and sig["debt_group"] == 100
    assert p1["score"] > p0["score"]
    assert any(r["code"] == "P06" for r in p1["reason_codes"])


def test_self_reported_smaller_bonus():
    p = core(ctx(cic=rep(verified=False, source="manual")))
    assert p["cic"]["status"] == "self_reported" and p["cic"]["bonus_points"] == CIC.BONUS_SELF and not p["cic"]["badge"]


def test_cic_debt_service_used_in_dscr_and_limit():
    debts = [{"lender": "Bank", "monthly_payment": 1_000_000, "outstanding": 10_000_000, "debt_group": 1}]
    p0 = core(ctx(debts=debts, cic=rep(total_outstanding=10_000_000, monthly_debt_service=1_000_000, lenders_count=1)))
    p1 = core(ctx(debts=debts, cic=rep(total_outstanding=10_000_000, monthly_debt_service=9_000_000, lenders_count=1)))
    assert p1["limit_calc"]["existing_debt_service"] >= 9_000_000 and p1["metrics"]["cic_debt_service"] == 9_000_000
    assert p1["suggested_limit"] <= p0["suggested_limit"] and p1["limit_calc"]["pmax"] < p0["limit_calc"]["pmax"]


def test_group2_caps_b():
    debts = [{"lender": "Bank", "monthly_payment": 500_000, "outstanding": 20_000_000, "debt_group": 2}]
    p = core(ctx(debts=debts, cic=rep(debt_group=2, total_outstanding=20_000_000, monthly_debt_service=500_000, card_overdue=True)))
    assert "cic_group2" in p["evidence"]["cap_keys"] and p["grade"] in "BCDE"
    assert p["cic"]["bonus_points"] == 0 and not p["cic"]["badge"] and p["cic"]["status"] == "verified"


def test_group3_and_bad_debt_knockout_marked_cic():
    debts = [{"lender": "Bank", "monthly_payment": 500_000, "outstanding": 20_000_000, "debt_group": 3}]
    p = core(ctx(debts=debts, cic=rep(debt_group=3, total_outstanding=20_000_000, monthly_debt_service=500_000)))
    assert p["status"] == "blocked" and "knockout" in p["evidence"]["cap_keys"] and "cic_verified" in p["status_reasons"]
    assert p["suggested_limit"] == 0 and not p["cic"]["badge"]
    p2 = core(ctx(cic=rep(has_bad_debt_5y=True)))
    assert p2["status"] == "blocked" and "cic_bad_debt_5y" in p2["status_reasons"] and p2["cic"]["bonus_points"] == 0


def test_undeclared_debt_high_signal():
    none_decl = [{"lender": "", "monthly_payment": 0, "outstanding": 0, "debt_group": 1}]
    p = core(ctx(debts=none_decl, cic=rep(total_outstanding=80_000_000, monthly_debt_service=4_000_000, lenders_count=1)))
    s = next(x for x in p["integrity"]["signals"] if x["id"] == "IG23")
    assert s["severity"] == "high" and s["threshold"] == "none_declared"
    assert p["integrity"]["high_count"] >= 1 and p["grade"] in "BCDE"
    # chưa khai báo gì: CIC đóng vai trò khai báo, không có tín hiệu
    p2 = core(ctx(cic=rep(total_outstanding=80_000_000, monthly_debt_service=4_000_000, lenders_count=1)))
    assert not any(x["id"] == "IG23" for x in p2["integrity"]["signals"])
    # khai nhóm nợ thấp hơn CIC
    d = [{"lender": "Bank", "monthly_payment": 4_000_000, "outstanding": 80_000_000, "debt_group": 1}]
    p3 = core(ctx(debts=d, cic=rep(debt_group=2, total_outstanding=80_000_000, monthly_debt_service=4_000_000)))
    assert next(x for x in p3["integrity"]["signals"] if x["id"] == "IG23")["threshold"] == "group_understated"


def test_stale_report_ignored_and_refresh_suggested():
    c = ctx(cic=rep(report_date=(TODAY - timedelta(days=CIC.MAX_AGE_DAYS + 5)).isoformat(), debt_group=3))
    p = core(c)
    assert p["cic"]["status"] == "stale" and p["status"] != "blocked" and p["cic"]["bonus_points"] == 0
    rows = sorted(base(days=400), key=lambda r: r.date)
    assert any(x["rule"] == "S17" for x in suggest(rows, TODAY, c, p, "en", limit=20))


def test_parse_text():
    txt = ("TRUNG TAM THONG TIN TIN DUNG QUOC GIA (CIC)\nNgay bao cao: 01/12/2026\nDiem tin dung: 655\nNhom no cao nhat: 1\n"
           "Tong du no: 50.000.000\nNghia vu tra no hang thang: 5.000.000\nSo to chuc tin dung: 1\nNo xau 5 nam: Khong\n")
    r = CIC.parse_text(txt, TODAY)
    assert r["parsed_ok"] and r["verified"] and r["fields"]["total_outstanding"] == 50_000_000 and r["fields"]["cic_score"] == 655
    assert r["fields"]["has_bad_debt_5y"] is False
    r2 = CIC.parse_text("random text", TODAY)
    assert not r2["parsed_ok"] and not r2["verified"] and "debt_group" in r2["missing"]


def _pdf(lines):
    from fpdf import FPDF
    f = FPDF()
    f.add_page()
    f.set_font("helvetica", size=11)
    for ln in lines:
        f.cell(0, 8, ln, new_x="LMARGIN", new_y="NEXT")
    return bytes(f.output())


def test_api_seed_and_summary(client):
    h = H(client, "cafe@demo.trustledger.app")
    g = client.get(f"{P}/cic", headers=h).json()
    assert g["cic"]["status"] == "verified" and g["cic"]["badge"] and g["cic"]["debt_group"] == 1
    assert "password" in g["privacy_note"].lower() or "mật khẩu" in g["privacy_note"]
    s = client.get(f"{P}/passport/summary", headers=h).json()
    assert s["cic"]["status"] == "verified" and s["cic"]["badge"] and s["cic"]["bonus_points"] > 0
    ht = H(client, "fashion@demo.trustledger.app")
    pt = client.get(f"{P}/passport/summary", headers=ht).json()
    assert pt["cic"]["debt_group"] == 2 and pt["cic"]["card_overdue"] and pt["grade"] in "BCDE"
    hn = H(client, "produce@demo.trustledger.app")
    assert client.get(f"{P}/cic", headers=hn).json()["cic"]["status"] == "none"
    assert client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["passport"], "days": 30}, headers=h).status_code == 200
    bank = H(client, "banker@greenbank.demo")
    bp = client.get(f"{P}/bank/profiles/{biz_id('cafe@demo.trustledger.app')}", headers=bank).json()["passport"]
    assert bp["cic"]["status"] == "verified"
    lst = client.get(f"{P}/bank/profiles", headers=bank).json()
    assert any(r.get("cic_badge") for r in lst)
    pdf = client.get(f"{P}/passport/pdf?lang=en", headers=h)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_api_upload_manual_request_delete(client):
    h = H(client, "grocery@demo.trustledger.app")
    today = client.get(f"{P}/cic", headers=h).json()
    assert today["cic"]["status"] == "none" and today["consent_version"] == CIC.CONSENT_VERSION
    from app.services.analytics import today_vn
    d = today_vn() - timedelta(days=5)
    good = _pdf(["TRUNG TAM THONG TIN TIN DUNG QUOC GIA (CIC)", f"Ngay bao cao: {d.strftime('%d/%m/%Y')}", "Diem tin dung: 640",
                 "Nhom no cao nhat: 1", "Tong du no: 0", "So to chuc tin dung: 0", "No xau 5 nam: Khong"])
    r = client.post(f"{P}/cic/upload", files={"file": ("cic.pdf", good, "application/pdf")}, headers=h).json()
    assert r["parsed_ok"] and not r["verified"] and r["looks_like_cic"] and r["cic"]["status"] == "self_reported" and r["report"]["file_sha256"]
    client.delete(f"{P}/cic/{r['report']['id']}", headers=h)
    bad = _pdf(["Hello world"])
    r = client.post(f"{P}/cic/upload", files={"file": ("x.pdf", bad, "application/pdf")}, headers=h).json()
    assert r["needs_confirmation"] and not r["verified"] and r["cic"]["status"] == "none"
    assert client.post(f"{P}/cic/upload", files={"file": ("x.txt", b"abc", "text/plain")}, headers=h).status_code == 422
    m = client.post(f"{P}/cic/manual", json={"report_id": r["report"]["id"], "report_date": d.isoformat(), "debt_group": 1,
                                            "cic_score": 610}, headers=h).json()
    assert m["cic"]["status"] == "self_reported" and m["report"]["source"] == "upload" and not m["report"]["verified"]
    assert client.post(f"{P}/cic/manual", json={"report_date": "2099-01-01", "debt_group": 1}, headers=h).status_code == 422
    client.delete(f"{P}/cic/{m['report']['id']}", headers=h)
    assert client.post(f"{P}/cic/request", json={"consent": False, "consent_version": CIC.CONSENT_VERSION}, headers=h).status_code == 422
    q = client.post(f"{P}/cic/request", json={"consent": True, "consent_version": CIC.CONSENT_VERSION}, headers=h).json()
    assert q["request"]["request_status"] == "pending" and q["cic"]["status"] == "pending" and q["request"]["consent_at"]
    assert client.post(f"{P}/cic/request", json={"consent": True, "consent_version": CIC.CONSENT_VERSION}, headers=h).status_code == 409
    rid = q["request"]["id"]
    assert client.post(f"{P}/cic/request/{rid}/simulate", headers=h).json()["request"]["request_status"] == "processing"
    done = client.post(f"{P}/cic/request/{rid}/simulate", headers=h).json()
    assert done["request"]["request_status"] == "done" and done["cic"]["status"] == "verified"
    other = H(client, "cafe@demo.trustledger.app")
    assert client.delete(f"{P}/cic/{rid}", headers=other).status_code == 404
    assert client.delete(f"{P}/cic/{rid}", headers=h).json()["cic"]["status"] == "none"

"""Tầng 1 hộ chiếu: cộng sổ, doanh thu theo bằng chứng, trạng thái đối soát, bản sao theo bên nhận, hash PDF, xác minh."""
import hashlib
from app.db import SessionLocal
from app.models import PassportIssuance, OwnerConsentRecord
from app.services import analytics as A, passport as PS, pdf as PDF
from .test_api import H, P, biz_id, client  # noqa: F401


def _p(email="cafe@demo.trustledger.app", lang="en"):
    with SessionLocal() as db:
        return A.passport(db, biz_id(email), lang=lang)


def test_single_source_footing_and_bank_basis():
    p = _p()
    assert PS.footing_errors(p) == []
    m, lc = p["metrics"], p["limit_calc"]
    assert m["revenue_12m"] == sum(x["income"] for x in p["monthly"]) == p["revenue_12m"]
    months = p["assurance"]["reconciliation"]["months"]
    for r in months:
        assert r["bank_inflow"] + r["other_verified"] + r["self_reported"] + r["excluded"] == r["ledger_revenue"]
        assert r["matched_to_bank"] <= r["bank_inflow"]
        assert "tax_declared" not in r
        # không bao giờ ghi OK khi sổ/ngân hàng > 1,30
        if r["ledger_to_bank"] is not None and r["ledger_to_bank"] > 1.30:
            assert r["status"] == "warn"
    assert lc["basis"] == "bank_verified" and lc["bank_verified_revenue_12m"] == m["bank_verified_revenue_12m"]
    assert lc["l_ann"] == round(0.30 * m["bank_verified_revenue_12m"])
    warn = p["assurance"]["reconciliation"]["warn_months"]
    assert warn == sum(1 for r in months if r["status"] == "warn")
    gaps = [f for f in p["evidence"]["flag_details"] if "1.30x" in f]
    assert (not gaps and warn == 0) or (str(warn) in gaps[0])


def test_footing_detects_mismatch():
    p = _p()
    p["metrics"]["revenue_12m"] += 1
    p["assurance"]["reconciliation"]["months"][0]["status"] = "ok" if p["assurance"]["reconciliation"]["months"][0]["status"] == "warn" else "warn"
    errs = PS.footing_errors(p)
    assert any("revenue_12m" in e for e in errs) and any("status" in e for e in errs)


def test_reason_codes_no_contradiction_and_grade_change():
    p = _p()
    rc = p["reason_codes"]
    assert sum(r["polarity"] == "positive" for r in rc) <= 3 and sum(r["polarity"] == "negative" for r in rc) <= 3
    pairs = {(n, q) for n, q in PS.SIGNAL_CODE.values() if q}
    codes = {r["code"] for r in rc}
    assert not any(n in codes and q in codes for n, q in pairs)
    gc = p["grade_change"]
    assert set(gc) == {"up", "down"} and (gc["up"] or gc["down"])


def test_grade_change_status_rule_unit():
    assert PS.status_of(131, 100) == "warn" and PS.status_of(130, 100) == "ok" and PS.status_of(50, 0) == "warn"
    assert PS.grade_change("B", 70, [], "en")["up"]["text"].startswith("Up to A if score S rises by 10")


def test_recipient_copy_hash_and_verify_check(client):
    hkd = H(client, "cafe@demo.trustledger.app")
    r1 = client.get(f"{P}/passport/pdf?lang=en&recipient=VPBank%20Hanoi", headers=hkd)
    r2 = client.get(f"{P}/passport/pdf?lang=en&recipient=1", headers=hkd)
    assert r1.status_code == r2.status_code == 200
    sha1 = hashlib.sha256(r1.content).hexdigest()
    assert r1.headers["x-pdf-sha256"] == sha1 and r1.headers["x-consent-id"].startswith("CNS-")
    doc_id = r1.headers["content-disposition"].split("TrustLedger-")[1].rsplit("-", 1)[0]
    n1, n2 = int(r1.headers["x-copy-no"]), int(r2.headers["x-copy-no"])
    assert n2 == n1 + 1
    with SessionLocal() as db:
        iss = db.query(PassportIssuance).filter_by(document_id=doc_id, copy_no=n1).one()
        assert iss.recipient == "VPBank Hanoi" and iss.pdf_sha256 == sha1
        c2 = db.query(PassportIssuance).filter_by(document_id=doc_id, copy_no=n2).one()
        assert "Demo" not in c2.recipient and c2.recipient_bank_id == 1
        rec = db.get(OwnerConsentRecord, iss.consent_id)
        assert rec and rec.version == PS.CONSENT_VERSION and len(rec.ip_hash or "x" * 64) == 64
    v = client.get(f"{P}/verify/{doc_id}?copy={n1}").json()
    assert v["status"] in ("valid", "superseded") and v["issued_to"] == "VPBank Hanoi" and v["pdf_sha256"] == sha1
    ok = client.post(f"{P}/verify/{doc_id}/check", files={"file": ("x.pdf", r1.content, "application/pdf")}).json()
    assert ok["match"] is True and ok["copy_no"] == n1 and ok["uploaded_sha256"] == sha1
    bad = client.post(f"{P}/verify/{doc_id}/check", files={"file": ("x.pdf", r1.content + b"%tamper", "application/pdf")}).json()
    assert bad["match"] is False
    assert client.post(f"{P}/verify/{doc_id}/check", files={"file": ("x.txt", b"hello", "text/plain")}).status_code == 422


def test_bank_download_records_bank_recipient(client):
    hkd = H(client, "produce@demo.trustledger.app")
    bank = H(client, "banker@greenbank.demo")
    bid = biz_id("produce@demo.trustledger.app")
    client.post(f"{P}/consents", json={"bank_id": 1, "scopes": ["passport"], "days": 10}, headers=hkd)
    r = client.get(f"{P}/bank/profiles/{bid}/pdf?lang=vi", headers=bank)
    assert r.status_code == 200
    with SessionLocal() as db:
        iss = db.query(PassportIssuance).filter_by(business_id=bid, recipient_bank_id=1).order_by(PassportIssuance.id.desc()).first()
        assert iss and iss.recipient == "Green Bank" and iss.pdf_sha256 == hashlib.sha256(r.content).hexdigest()
        assert db.get(OwnerConsentRecord, iss.consent_id).bank_consent_id


def test_pdf_text_blocklist_and_no_dashes():
    p = _p(lang="vi")
    p["document"] = {"id": "TL-2026-TEST", "issued_at": "2026-12-17T00:00:00Z", "valid_until": "2027-03-17T00:00:00Z",
                     "sha256": "0" * 64, "verify_url": "http://x/verify/TL-2026-TEST", "version": "1.0", "model_version": "TL-SCORE-3.0"}
    assert PDF.render(p, "vi")[:4] == b"%PDF"
    p["business"]["name"] = "Quán Demo — test"
    try:
        PDF.render(p, "vi")
        raise AssertionError("should block")
    except PDF.ExportBlocked as e:
        assert any("Demo" in x for x in e.errors) and any("—" in x for x in e.errors)
    for d in (PDF.LB, PDF.METHOD):
        assert "—" not in repr(d) and "–" not in repr(d)

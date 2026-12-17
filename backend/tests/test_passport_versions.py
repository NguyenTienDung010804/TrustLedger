"""Bất biến phát hành: chuỗi phiên bản theo ngôn ngữ, /verify không tự mâu thuẫn, hạng không vượt thang điểm."""
from app.services import passport as PS, analytics as A
from app.services.evidence import grade_of_score
from tests.test_api import client, H, P, biz_id  # noqa: F401
from app.db import SessionLocal

ORDER = "ABCDE"


def test_language_switch_does_not_supersede(client):
    hkd = H(client, "grocery@demo.trustledger.app")
    en = client.get(f"{P}/passport?lang=en", headers=hkd).json()["document"]
    vi = client.get(f"{P}/passport?lang=vi", headers=hkd).json()["document"]
    en2 = client.get(f"{P}/passport?lang=en", headers=hkd).json()["document"]
    assert en2["id"] == en["id"] and en2["version"] == en["version"]
    assert vi["supersedes"] != en["id"]
    with SessionLocal() as db:
        for d in (en, vi):
            prev = db.get(PS.PassportDocument, d["supersedes"]) if d["supersedes"] else None
            assert prev is None or prev.lang == db.get(PS.PassportDocument, d["id"]).lang or prev.issued_at < db.get(PS.PassportDocument, d["id"]).issued_at
    v = client.get(f"{P}/verify/{en['id']}").json()
    assert v["status"] == "valid" and v["valid"] is True


def test_version_is_document_property(client):
    with SessionLocal() as db:
        bid = biz_id("grocery@demo.trustledger.app")
        docs = db.query(PS.PassportDocument).filter_by(business_id=bid).all()
        for d in docs:
            n, cur = 0, d
            while cur.prev_id:
                cur = db.get(PS.PassportDocument, cur.prev_id)
                n += 1
            assert PS.doc_version(db, d) == f"{PS.REPORT_VERSION_MAJOR}.{n}"


def test_verify_never_valid_when_not_valid_status(client):
    hkd = H(client, "grocery@demo.trustledger.app")
    doc = client.get(f"{P}/passport?lang=en", headers=hkd).json()["document"]
    bad = client.get(f"{P}/verify/{doc['id']}?copy=99").json()
    assert bad["valid"] is False and bad["status"] == "unknown_copy"
    with SessionLocal() as db:
        for d in db.query(PS.PassportDocument).all():
            r = PS.verify(db, d.id)
            assert r["valid"] == (r["status"] == "valid")


def test_issuances_endpoint(client):
    hkd = H(client, "cafe@demo.trustledger.app")
    assert client.get(f"{P}/passport/pdf?lang=en&recipient=Test%20Bank", headers=hkd).status_code == 200
    r = client.get(f"{P}/passport/issuances", headers=hkd)
    assert r.status_code == 200 and r.json() and {"id", "recipient", "copy_no", "issued_at", "status"} <= set(r.json()[0])


def test_scored_invariants(client):
    with SessionLocal() as db:
        for k in ("cafe", "produce", "fashion", "grocery"):
            p = A.passport(db, biz_id(f"{k}@demo.trustledger.app"), lang="en")
            m, ev = p["metrics"], p["evidence"]
            # hạng không bao giờ tốt hơn hạng theo thang điểm đã in
            assert ORDER.index(p["grade"]) >= ORDER.index(grade_of_score(p["score"]))
            # chỉ in giới hạn hạng thực sự hạ hạng
            assert set(ev["caps_binding"]) <= set(ev["caps_applied"])
            # độ phủ theo nguồn cùng mẫu số với ma trận đối soát
            if m["revenue_12m"]:
                bank_share = sum(s["revenue_share_pct"] for s in ev["sources"] if s["kind"] in ("bank", "bank_api"))
                assert abs(bank_share - m["bank_verified_revenue_12m"] / m["revenue_12m"] * 100) < 0.2
            # khách hàng lớn nhất ở mục 2.4 = chỉ số tập trung ở trang 1
            tc = p["appendix"]["top_customers"]
            if tc and m["top1_payer_pct"] is not None:
                assert abs(tc[0]["share_pct"] - m["top1_payer_pct"]) < 0.11
            assert m["self_reported_unmatched_12m"] + m["self_reported_matched_12m"] == m["self_reported_revenue_12m"]
            assert m["data_months_in_window"] == m["months_of_data"]



def test_all_demo_pdfs_fit_four_pages():
    import io
    import pypdf
    from app.services import pdf as PDF
    with SessionLocal() as db:
        for k in ("cafe", "produce", "fashion", "grocery"):
            for lang in ("en", "vi"):
                p = A.passport(db, biz_id(f"{k}@demo.trustledger.app"), lang=lang)
                p["document"] = {"id": "TL-2026-TEST", "issued_at": "2026-12-17T00:00:00Z", "valid_until": "2027-03-17T00:00:00Z",
                                 "sha256": "0" * 64, "verify_url": "http://x/verify/TL-2026-TEST", "version": "1.0",
                                 "model_version": "TL-SCORE-3.0"}
                n = len(pypdf.PdfReader(io.BytesIO(PDF.render(p, lang))).pages)
                assert n <= 4, (k, lang, n)

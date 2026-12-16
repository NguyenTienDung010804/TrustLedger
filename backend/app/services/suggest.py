"""Bộ gợi ý cải thiện điểm (TL-SCORE-3.0, mục 4).

Mỗi gợi ý có điều kiện kích hoạt và một phép mô phỏng trên BẢN SAO dữ liệu; chạy lại build_core() (hàm thuần) để ước tính
số điểm tăng thêm. Chống lách: không bao giờ gợi ý "tăng doanh thu", và mỗi gợi ý nói rõ loại bằng chứng nào được tính."""
import copy
import statistics
from datetime import timedelta
from ..i18n import t
from . import passport as PS
from . import analytics as A

EFFORT = {"S01": 2, "S02": 1, "S03": 2, "S04": 2, "S05": 2, "S06": 1, "S07": 1, "S08": 3, "S09": 3, "S10": 2,
          "S11": 2, "S12": 1, "S13": 2, "S14": 2, "S15": 1, "S16": 1, "S17": 1}
ACTION = {"S01": "upload_bank", "S02": "other", "S03": "reduce_cash", "S04": "upload_einvoice", "S05": "upload_bank",
          "S06": "consistency", "S07": "other", "S08": "consistency", "S09": "other", "S10": "consistency", "S11": "other",
          "S12": "consistency", "S13": "other", "S14": "other", "S15": "other",
          "S16": "upload_cic", "S17": "upload_cic"}
KIND = {"S01": "upload_bank", "S02": "upload_tax", "S03": "vietqr", "S04": "upload_einvoice", "S05": "reconcile",
        "S06": "record_timely", "S07": "declare_debt", "S08": "keep_recording", "S09": "diversify", "S10": "fill_gaps",
        "S11": "resolve_flag", "S12": "record_expenses", "S13": "cash_buffer", "S14": "separate_accounts", "S15": "representation",
        "S16": "attach_cic", "S17": "refresh_cic"}
TEXT_ONLY = {"S08", "S12", "S14", "S15", "S17"}
NONBANK = ("file", "photo", "manual", "e_invoice")


def _sim(rows_all, today, ctx, lang, rows_fn=None, **simkw):
    rows = rows_fn(list(rows_all)) if rows_fn else rows_all
    c = copy.copy(ctx)
    c["sim"] = dict(ctx.get("sim") or {}, **simkw.pop("sim", {}))
    c.update(simkw)
    return PS.build_core(rows, today, c, lang)


def suggest(rows_all, today, ctx, payload, lang="vi", limit=6) -> list[dict]:
    S0, L0 = payload["score"], payload["suggested_limit"]
    m, ev, integ = payload["metrics"], payload["evidence"], payload["integrity"]
    since6 = today - timedelta(days=182)
    out = []

    def add(sid, res=None, progress=None, title_kw=None, body_kw=None, suffix=""):
        est = (res["score"] - S0) if res else 0
        dl = (res["suggested_limit"] - L0) if res else 0
        if est <= 0 and sid not in TEXT_ONLY and not (res and dl > 0):
            return
        out.append({"id": sid + suffix, "rule": sid, "kind": KIND[sid], "action": ACTION[sid], "effort": EFFORT[sid],
                    "est_points": max(0, est), "impact_points": max(0, est), "est_limit_delta": max(0, dl),
                    "title": t(lang, f"suggest.{sid}.title", **(title_kw or {})),
                    "body": t(lang, f"suggest.{sid}.body", **(body_kw or {})),
                    "detail": t(lang, f"suggest.{sid}.body", **(body_kw or {})), "progress": progress})

    if not ctx.get("representation"):
        add("S15")
    ab = m["ab_share_pct"] / 100
    rev_rows = [r for r in rows_all if A.is_revenue(r) and r.date >= today - timedelta(days=365)]
    if ab < 0.70 and rev_rows:
        def f(rs):
            return [r._replace(source_kind="bank") if A.is_revenue(r) and r.date >= since6 and r.source_kind in NONBANK else r for r in rs]
        ext_m = {r.date.strftime("%Y-%m") for r in rev_rows if r.date >= since6 and r.source_kind in ("bank", "bank_api", "pos_platform")}
        add("S01", _sim(rows_all, today, ctx, lang, f), {"current": min(6, len(ext_m)), "target": 6, "unit": "months",
                                                         "text": t(lang, "progress.months", a=min(6, len(ext_m)), b=6)})
    if not ctx.get("declared_revenue_12m"):
        add("S02", _sim(rows_all, today, ctx, lang, declared_revenue_12m=payload["revenue_12m"], tax_filing_date=today))
    tot = sum(r.amount for r in rev_rows) or 1
    d_share = sum(r.amount for r in rev_rows if r.source_kind in ("photo", "manual")) / tot
    if d_share > 0.30:
        def f3(rs):
            k = [0]
            res = []
            for r in rs:
                if A.is_revenue(r) and r.source_kind in ("photo", "manual"):
                    k[0] += 1
                    if k[0] % 2 == 0:
                        r = r._replace(source_kind="bank")
                res.append(r)
            return res
        add("S03", _sim(rows_all, today, ctx, lang, f3), {"current": round(d_share * 100), "target": 30, "unit": "pct",
                                                         "text": t(lang, "progress.cash", a=round(d_share * 100))})
    if payload["revenue_12m"] >= PS.EINV_THRESHOLD and m["einvoice_share_pct"] < 50:
        add("S04", _sim(rows_all, today, ctx, lang, sim={"einv_share": 0.8}),
            {"current": m["einvoice_share_pct"], "target": 80, "unit": "pct", "text": t(lang, "progress.pct", a=m["einvoice_share_pct"], b=80)})
    rr = ev.get("reconciled_ratio")
    if rr is not None and rr < 0.70 and ev.get("unmatched_count"):
        n = ev["unmatched_count"]
        add("S05", _sim(rows_all, today, ctx, lang, sim={"all_matched": True}),
            {"current": round(rr * 100), "target": 70, "unit": "pct", "text": t(lang, "progress.pct", a=round(rr * 100), b=70)},
            title_kw={"n": n}, body_kw={"n": n})
    late = m.get("late_entry_pct")
    if late is not None and late > 10:
        add("S06", _sim(rows_all, today, ctx, lang, sim={"timely": True}),
            {"current": late, "target": 10, "unit": "pct", "text": t(lang, "progress.late", a=late)})
    if not ctx.get("debts"):
        hd = next((s for s in integ["signals"] if s["id"] == "IG16"), None)
        add("S07", _sim(rows_all, today, ctx, lang, debts=[{"lender": "sim", "monthly_payment": hd["value"] if hd else 0,
                                                            "outstanding": 0, "debt_group": 1}]))
    mo = m["months_of_data"]
    if mo < 12:
        n = 12 - mo
        res = _sim(rows_all, today, ctx, lang, sim={"months": 12})
        out.append({"id": "S08", "rule": "S08", "kind": KIND["S08"], "action": ACTION["S08"], "effort": EFFORT["S08"],
                    "est_points": max(0, res["score"] - S0), "impact_points": max(0, res["score"] - S0),
                    "est_limit_delta": max(0, res["suggested_limit"] - L0),
                    "title": t(lang, "suggest.S08.title", n=n), "body": t(lang, "suggest.S08.body", n=n),
                    "detail": t(lang, "suggest.S08.body", n=n),
                    "progress": {"current": mo, "target": 12, "unit": "months", "text": t(lang, "progress.months", a=mo, b=12)}})
    top1 = m.get("top1_payer_pct")
    if top1 is not None and top1 > 50:
        add("S09", _sim(rows_all, today, ctx, lang, sim={"top1_cap": 0.4}),
            {"current": top1, "target": 40, "unit": "pct", "text": t(lang, "progress.pct", a=top1, b=40)})
    gaps = payload["period"]["gap_months"]
    if gaps:
        med = statistics.median([x["income"] for x in payload["monthly"] if x["income"] > 0] or [0])

        def f10(rs):
            rs = list(rs)
            for k in gaps:
                d = A.date.fromisoformat(k + "-15")
                rs.append(A.Row(d, int(med), "in", "Doanh thu bán hàng", "file", False, "", "", None, None, None))
            return sorted(rs, key=lambda r: r.date)
        add("S10", _sim(rows_all, today, ctx, lang, f10), title_kw={"n": len(gaps)}, body_kw={"n": len(gaps), "months": ", ".join(gaps)})
    for s in integ["signals"]:
        if s["severity"] in ("warn", "high") and s["id"] != "IG16":
            add("S11", _sim(rows_all, today, ctx, lang, sim={"drop": [s["id"]]}), title_kw={"signal": s["text_bank"]},
                body_kw={"signal": s["text_owner"]}, suffix="-" + s["id"])
    a_in = sum(r.amount for r in rev_rows)
    a_out = sum(r.amount for r in rows_all if r.direction == "out" and r.date >= today - timedelta(days=365))
    if a_in and a_out / a_in < 0.20:
        add("S12")
    buf = m.get("cash_buffer_months")
    if buf is None or buf < 1:
        add("S13", _sim(rows_all, today, ctx, lang, sim={"buffer": 1.0}),
            {"current": buf or 0, "target": 1, "unit": "months", "text": t(lang, "progress.buffer", a=buf or 0)})
    cs = (payload.get("cic") or {}).get("status")
    worst = max((d.get("debt_group") or 1 for d in ctx.get("debts") or []), default=1)
    if cs == "none" and worst <= 1:
        debts = [d for d in ctx.get("debts") or [] if d.get("lender") or d.get("monthly_payment")]
        fake = {"source": "upload", "report_date": today.isoformat(), "debt_group": 1, "cic_score": 650, "score_band": "good",
                "total_outstanding": sum(d.get("outstanding") or 0 for d in debts),
                "monthly_debt_service": sum(d.get("monthly_payment") or 0 for d in debts), "lenders_count": len(debts),
                "has_bad_debt_5y": False, "card_overdue": False, "verified": True}
        add("S16", _sim(rows_all, today, ctx, lang, cic=fake))
    elif cs == "stale":
        add("S17", _sim(rows_all, today, ctx, lang, cic=dict(ctx["cic"], report_date=today.isoformat())))
    ig03 = next((s for s in integ["signals"] if s["id"] == "IG03"), None)
    if ig03 and ig03["value"] > 5:
        add("S14", body_kw={"n": ig03["value"]})

    out.sort(key=lambda x: (-(x["est_points"] / x["effort"]), x["effort"], x["id"]))
    # cam kết của chủ hộ luôn đứng đầu nếu còn thiếu (điều kiện để chia sẻ)
    out.sort(key=lambda x: 0 if x["rule"] == "S15" else 1)
    s08 = next((x for x in out if x["rule"] == "S08"), None)
    out = out[:limit]
    if s08 and s08 not in out:  # đếm ngược lịch sử luôn hiển thị khi chưa đủ 12 tháng
        out[-1] = s08
    for i, x in enumerate(out, 1):
        x["priority"] = i
    return out

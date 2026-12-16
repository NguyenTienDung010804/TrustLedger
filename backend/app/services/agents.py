"""Agent dòng tiền và agent thuế. Mọi con số do code tính (xác định, có kiểm thử); LLM chỉ viết đoạn tóm tắt."""
from collections import defaultdict
from datetime import date, timedelta
from ..models import Business, Transaction
from . import analytics as A, llm, tax_rules as R
from .jobs import handler


def _fmt(n: int | float, lang: str) -> str:
    s = f"{round(n):,}"
    return (s.replace(",", ".") + " đ") if lang == "vi" else (s + " VND")


def _l(lang, vi, en):
    return vi if lang == "vi" else en


# ---------------- Cash-flow agent ----------------
def cashflow(db, bid: int, lang: str = "vi", today: date | None = None) -> dict:
    rows, today = A.ctx(db, bid, today)
    # 1. Đối soát: tỷ lệ giao dịch có nguồn ngân hàng/tệp sao kê so với nhập tay
    last90 = [t for t in rows if t.date > today - timedelta(days=90)]
    by_src = defaultdict(int)
    for t in last90:
        by_src[t.source_kind or "bank"] += 1
    total = len(last90)
    verified = sum(v for k, v in by_src.items() if k in ("bank", "file", "statement", "api"))
    ratio = round(verified / total * 100, 1) if total else 0.0
    recon = {"transactions_90d": total, "verified": verified, "verified_pct": ratio, "by_source": dict(by_src),
             "anomalies": sum(1 for t in last90 if t.is_anomaly),
             "last_date": max((t.date for t in rows), default=None),
             "status": "ok" if total and ratio >= 70 else ("empty" if not total else "review")}
    if recon["last_date"]:
        recon["last_date"] = recon["last_date"].isoformat()
    # 2. Khoản thu chưa khớp (giống khoản phải thu): tiền vào chưa phân loại hoặc không rõ người trả, 60 ngày gần nhất
    unmatched = [t for t in rows if A.is_revenue(t) and t.date > today - timedelta(days=60)
                 and (t.category in ("Khác", "", None) or not (t.counterparty or "").strip())]
    buckets = {"0_30": 0, "31_60": 0}
    for t in unmatched:
        buckets["0_30" if (today - t.date).days <= 30 else "31_60"] += t.amount
    top = sorted(unmatched, key=lambda t: -t.amount)[:8]
    receivables = {"count": len(unmatched), "amount": sum(t.amount for t in unmatched), "aging": buckets,
                   "items": [{"id": t.id, "date": t.date.isoformat(), "amount": t.amount, "description": t.description[:120],
                              "days": (today - t.date).days} for t in top]}
    # 3. Dự báo 30 ngày (dùng mô hình sẵn có, không ghi số dư)
    fc = A.forecast(db, bid, 30)
    fut = [p for p in fc["points"] if "forecast" in p and p["date"] > today.isoformat()]
    end = fut[-1]["forecast"] if fut else 0
    low = min(fut, key=lambda p: p["forecast"]) if fut else None
    out7 = sum(t.amount for t in rows if t.direction == "out" and t.date > today - timedelta(days=7))
    forecast = {"end_balance": end, "min_balance": low["forecast"] if low else 0, "min_date": low["date"] if low else None,
                "shortfall_date": fc.get("shortfall_date"), "balance_estimated": fc["balance_estimated"],
                "avg_daily_net": fc["avg_daily_net"]}
    # 4. Cảnh báo thiếu tiền: số dư dự báo thấp nhất dưới chi tiêu 7 ngày gần nhất
    alert = None
    if fc.get("shortfall_date"):
        alert = {"level": "high", "code": "shortfall", "date": fc["shortfall_date"],
                 "text": _l(lang, f"Dòng tiền có thể âm từ {fc['shortfall_date']}.", f"Cash may turn negative from {fc['shortfall_date']}.")}
    elif low and low["forecast"] < out7:
        alert = {"level": "medium", "code": "low_cash", "date": low["date"],
                 "text": _l(lang, f"Số dư dự báo thấp nhất {_fmt(low['forecast'], lang)} ngày {low['date']}, dưới mức chi 7 ngày ({_fmt(out7, lang)}).",
                            f"Lowest forecast balance {_fmt(low['forecast'], lang)} on {low['date']}, below 7-day spending ({_fmt(out7, lang)}).")}
    # 5. Tháng thiếu chứng từ: tháng không có giao dịch hoặc không có doanh thu
    ms = A.monthly_rows(rows, today)
    missing = [m["month"] for m in ms if m["income"] == 0]
    # 6. Việc nên làm tiếp
    actions = []
    if recon["status"] != "ok":
        actions.append({"code": "import_statement", "to": "/app/upload",
                        "text": _l(lang, "Nhập sao kê ngân hàng để tăng tỷ lệ giao dịch đã đối soát.", "Import bank statements to raise the reconciled share.")})
    if receivables["count"]:
        actions.append({"code": "categorize_inflows", "to": "/app/transactions",
                        "text": _l(lang, f"Phân loại {receivables['count']} khoản tiền vào chưa rõ nguồn.", f"Categorize {receivables['count']} unidentified inflows.")})
    if fc["balance_estimated"]:
        actions.append({"code": "set_balance", "to": "/app/forecast",
                        "text": _l(lang, "Nhập số dư tiền hiện tại để dự báo chính xác hơn.", "Enter your current cash balance for a sharper forecast.")})
    if missing:
        actions.append({"code": "fill_missing_months", "to": "/app/upload",
                        "text": _l(lang, f"Bổ sung chứng từ cho {len(missing)} tháng chưa có doanh thu.", f"Add evidence for {len(missing)} months with no revenue.")})
    if alert:
        actions.append({"code": "review_costs", "to": "/app/forecast",
                        "text": _l(lang, "Xem lại chi phí và đẩy nhanh thu tiền trước ngày cảnh báo.", "Review costs and speed up collections before the alert date.")})
    inc30 = sum(t.amount for t in rows if t.date > today - timedelta(days=30) and A.is_revenue(t))
    exp30 = sum(t.amount for t in rows if t.date > today - timedelta(days=30) and t.direction == "out")
    facts = {"income_30d": inc30, "expense_30d": exp30, "net_30d": inc30 - exp30}
    res = {"as_of": today.isoformat(), "lang": lang, "reconciliation": recon, "receivables": receivables, "forecast": forecast,
           "alert": alert, "missing_months": missing, "actions": actions, "facts": facts}
    res["summary"] = summary(res, lang, db.get(Business, bid))
    return res


def _summary_template(r: dict, lang: str) -> str:
    f, fc = r["facts"], r["forecast"]
    if lang == "vi":
        s = (f"30 ngày qua thu {_fmt(f['income_30d'], lang)}, chi {_fmt(f['expense_30d'], lang)}, ròng {_fmt(f['net_30d'], lang)}. "
             f"Số dư dự báo sau 30 ngày khoảng {_fmt(fc['end_balance'], lang)}. ")
        s += r["alert"]["text"] + " " if r["alert"] else "Chưa thấy rủi ro thiếu tiền. "
        s += f"{r['reconciliation']['verified_pct']}% giao dịch 90 ngày có nguồn đối soát."
    else:
        s = (f"Over the last 30 days you took in {_fmt(f['income_30d'], lang)} and spent {_fmt(f['expense_30d'], lang)}, net {_fmt(f['net_30d'], lang)}. "
             f"The forecast balance in 30 days is about {_fmt(fc['end_balance'], lang)}. ")
        s += r["alert"]["text"] + " " if r["alert"] else "No cash shortfall risk detected. "
        s += f"{r['reconciliation']['verified_pct']}% of 90-day transactions are reconciled."
    return s


def summary(r: dict, lang: str, biz: Business | None) -> dict:
    tpl = _summary_template(r, lang)
    prompt = (("Viết 1 đoạn tóm tắt tuần (tối đa 80 từ, tiếng Việt, giọng thân thiện) cho chủ hộ kinh doanh. "
               "Chỉ dùng đúng các con số trong dữ kiện, không tự tính hay thêm số mới. Không dùng gạch ngang dài.")
              if lang == "vi" else
              ("Write one weekly summary paragraph (max 80 words, English, friendly) for a small business owner. "
               "Use only the numbers in the facts, never compute or invent new numbers. Do not use long dashes."))
    out = llm.complete([{"role": "system", "content": prompt}, {"role": "user", "content": "Facts: " + tpl}], max_tokens=220,
                       names=[biz.name, biz.owner_name] if biz else None)
    if not out:
        return {"text": tpl, "source": "template"}
    text = out["text"].replace("\u2014", ", ").replace("\u2013", " to ")
    return {"text": text, "source": "llm", "provider": out["provider"], "model": out["model"]}


@handler("cashflow")
def _cashflow_job(db, job, payload):
    return cashflow(db, job.business_id, payload.get("lang", "vi"))


# ---------------- Tax agent ----------------
def period_months(period: str) -> list[int]:
    p = (period or "year").upper()
    if p.startswith("Q") and p[1:].isdigit() and 1 <= int(p[1:]) <= 4:
        q = int(p[1:])
        return [3 * q - 2, 3 * q - 1, 3 * q]
    if p.startswith("M") and p[1:].isdigit() and 1 <= int(p[1:]) <= 12:
        return [int(p[1:])]
    return list(range(1, 13))


def tax(db, bid: int, year: int, period: str = "year", lang: str = "vi", today: date | None = None) -> dict:
    today = today or A.today_vn()
    biz = db.get(Business, bid)
    group = biz.industry_group if biz and biz.industry_group in (1, 2, 3, 4) else 2
    rate = R.rate_for(group)
    rev_m, cnt_m, ev_m = defaultdict(int), defaultdict(int), defaultdict(list)
    for t in A._rows(db, bid, date(year, 1, 1), date(year, 12, 31)):
        if A.is_revenue(t):
            rev_m[t.date.month] += t.amount
            cnt_m[t.date.month] += 1
            ev_m[t.date.month].append((t.amount, t.id))
    year_rev = sum(rev_m.values())
    months = [m for m in period_months(period) if not (year > today.year or (year == today.year and m > today.month))]
    rows = []
    for m in months:
        c = R.compute(rev_m.get(m, 0), year_rev, group)
        rows.append({"month": f"{year}-{m:02d}", **c, "evidence_count": cnt_m.get(m, 0),
                     "evidence_ids": [i for _, i in sorted(ev_m.get(m, []), reverse=True)[:5]],
                     "evidence_link": f"/app/transactions?month={year}-{m:02d}"})
    tot = R.compute(sum(r["revenue"] for r in rows), year_rev, group)
    thr = R.revenue_exempt()
    flags = []
    missing = [r["month"] for r in rows if r["revenue"] == 0]
    if missing:
        flags.append({"code": "missing_months", "months": missing, "level": "medium",
                      "text": _l(lang, f"Không có doanh thu ghi nhận trong {len(missing)} tháng: {', '.join(missing)}.",
                                 f"No recorded revenue in {len(missing)} months: {', '.join(missing)}.")})
    if thr and 0.8 * thr <= year_rev <= 1.2 * thr:
        flags.append({"code": "near_threshold", "level": "high", "pct": round(year_rev / thr * 100, 1),
                      "text": _l(lang, f"Doanh thu năm bằng {round(year_rev / thr * 100, 1)}% ngưỡng chịu thuế, cần theo dõi sát.",
                                 f"Annual revenue is {round(year_rev / thr * 100, 1)}% of the tax threshold; watch closely.")})
    nz = [r["revenue"] for r in rows if r["revenue"]]
    if len(nz) >= 3:
        avg = sum(nz) / len(nz)
        jumps = [r["month"] for r in rows if r["revenue"] > 2 * avg]
        if jumps:
            flags.append({"code": "revenue_jump", "months": jumps, "level": "low",
                          "text": _l(lang, f"Doanh thu tăng đột biến (trên 2 lần trung bình) ở: {', '.join(jumps)}.",
                                     f"Revenue spike (over 2x average) in: {', '.join(jumps)}.")})
    draft = {"form": "01/CNKD", "taxpayer": biz.name if biz else "", "tax_code": biz.tax_code if biz else "",
             "period": f"{year}-{(period or 'year').upper()}", "industry_group": group,
             "industry": rate["name_vi" if lang == "vi" else "name_en"], "revenue": tot["revenue"],
             "vat_rate": rate["vat"], "vat": tot["vat"], "pit_rate": rate["pit"], "pit": tot["pit"], "total": tot["total"]}
    return {"year": year, "period": (period or "year").upper(), "rules_version": R.RULES_VERSION, "rate": rate,
            "threshold": R.threshold_rule(), "year_revenue": year_rev, "exempt": tot["exempt"], "rows": rows, "totals": tot,
            "flags": flags, "deadlines": R.deadlines(year), "draft": draft,
            "disclaimer": _l(lang, "Ước tính tham khảo, không phải tư vấn thuế. Hãy kiểm chứng với cơ quan thuế.",
                             "Estimate for reference only, not tax advice. Verify with the tax authority.")}


def tax_ask(question: str, lang: str = "vi") -> dict:
    hits = R.retrieve(question)
    ctx = "\n".join(f"[{s['id']}] {s[lang if lang in ('vi', 'en') else 'vi']}" for s in hits)
    sys = (("Bạn là trợ lý thuế cho hộ kinh doanh. Chỉ trả lời dựa trên các đoạn trích dưới đây, trích dẫn dạng [S1]. "
            "Nếu không đủ thông tin thì nói rõ. Tối đa 120 từ, tiếng Việt. Không dùng gạch ngang dài.\n")
           if lang == "vi" else
           ("You are a tax assistant for household businesses. Answer only from the snippets below and cite them like [S1]. "
            "Say so if they are not enough. Max 120 words, English. Do not use long dashes.\n")) + ctx
    out = llm.complete([{"role": "system", "content": sys}, {"role": "user", "content": question[:1000]}], max_tokens=350)
    cites = [{"id": s["id"], "source": s["source"]} for s in hits]
    disc = _l(lang, "Không phải tư vấn thuế; hãy kiểm chứng.", "Not tax advice; verify.")
    if out:
        text = out["text"].replace("\u2014", ", ").replace("\u2013", " to ")
        return {"answer": text, "citations": cites, "source": "llm", "provider": out["provider"], "disclaimer": disc}
    ans = " ".join(f"{s[lang if lang in ('vi', 'en') else 'vi']} [{s['id']}]" for s in hits)
    return {"answer": ans, "citations": cites, "source": "template", "disclaimer": disc}

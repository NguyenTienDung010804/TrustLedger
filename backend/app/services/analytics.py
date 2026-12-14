import statistics
from collections import defaultdict
from datetime import date, timedelta
from ..models import Transaction, Business

THRESHOLD = 1_000_000_000
INDUSTRY = {1: "Phân phối, cung cấp hàng hóa", 2: "Dịch vụ, sản xuất, vận tải", 3: "Sản xuất, dịch vụ gắn hàng hóa, ăn uống", 4: "Hoạt động kinh doanh khác"}
TAX_RATES = {1: (1.0, 0.5), 2: (5.0, 2.0), 3: (3.0, 1.5), 4: (2.0, 1.0)}  # (VAT%, PIT%)
TOTAL_RATE = {1: 1.5, 2: 7.0, 3: 4.5, 4: 3.0}


def txs(db, bid, since: date | None = None):
    q = db.query(Transaction).filter(Transaction.business_id == bid)
    if since:
        q = q.filter(Transaction.date >= since)
    return q.order_by(Transaction.date).all()


def month_keys(n=12, today=None):
    today = today or date.today()
    y, m = today.year, today.month
    out = []
    for _ in range(n):
        out.append(f"{y}-{m:02d}")
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    return out[::-1]


def monthly(db, bid):
    keys = month_keys()
    agg = {k: [0, 0] for k in keys}
    for t in txs(db, bid, date.fromisoformat(keys[0] + "-01")):
        k = t.date.strftime("%Y-%m")
        if k in agg:
            agg[k][0 if t.direction == "in" else 1] += t.amount
    return [{"month": k, "income": v[0], "expense": v[1]} for k, v in agg.items()]


def is_revenue(t):
    return t.direction == "in" and t.category != "Vốn vay"


def revenue_12m(db, bid):
    since = date.today() - timedelta(days=365)
    return sum(t.amount for t in txs(db, bid, since) if is_revenue(t))


def tx_out(t):
    return {"id": t.id, "date": t.date.isoformat(), "amount": t.amount, "direction": t.direction,
            "description": t.description, "counterparty": t.counterparty, "category": t.category,
            "category_by": t.category_by, "is_anomaly": t.is_anomaly, "source_kind": t.source_kind}


def dashboard(db, bid):
    since = date.today() - timedelta(days=30)
    rows = txs(db, bid)
    inc = sum(t.amount for t in rows if t.date > since and t.direction == "in")
    exp = sum(t.amount for t in rows if t.date > since and t.direction == "out")
    rev = revenue_12m(db, bid)
    return {"income": inc, "expense": exp, "net": inc - exp, "revenue_12m": rev,
            "threshold_pct": round(rev / THRESHOLD * 100, 1), "monthly": monthly(db, bid),
            "recent": [tx_out(t) for t in sorted(rows, key=lambda x: (x.date, x.id), reverse=True)[:8]]}


def forecast(db, bid, days=30):
    today = date.today()
    rows = txs(db, bid, today - timedelta(days=120))
    net = defaultdict(float)
    for t in rows:
        net[t.date] += t.amount if t.direction == "in" else -t.amount
    hist = [(today - timedelta(days=i)) for i in range(90, -1, -1)]
    vals = [net.get(d, 0.0) for d in hist]
    by_wd = defaultdict(list)
    for d, v in zip(hist, vals):
        by_wd[d.weekday()].append(v)
    wd_mean = {k: statistics.mean(v) for k, v in by_wd.items()}
    resid = [v - wd_mean[d.weekday()] for d, v in zip(hist, vals)]
    sd = statistics.pstdev(resid) if len(resid) > 1 else 0
    # trend: slope of weekly sums over last 12 weeks, as per-day-per-week
    weeks = [sum(vals[i:i + 7]) for i in range(len(vals) - 84, len(vals) - 7 + 1, 7)] if len(vals) >= 91 else []
    slope = 0.0
    if len(weeks) >= 4:
        xs = list(range(len(weeks)))
        mx, my = statistics.mean(xs), statistics.mean(weeks)
        den = sum((x - mx) ** 2 for x in xs) or 1
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, weeks)) / den / 7
    exp30 = sum(t.amount for t in rows if t.direction == "out" and t.date > today - timedelta(days=30))
    bal = exp30 * 0.5  # số dư đầu kỳ ước tính (đệm ~ nửa tháng chi phí)
    points = []
    for d in hist[-30:] :
        pass
    cum = bal
    start = today - timedelta(days=30)
    for d, v in zip(hist, vals):
        cum += v if d <= today else 0
        if d >= start:
            pt = {"date": d.isoformat(), "actual": round(cum)}
            if d == today:
                pt["forecast"] = round(cum); pt["low"] = round(cum); pt["high"] = round(cum)
            points.append(pt)
    last = cum
    shortfall = None
    for k in range(1, days + 1):
        d = today + timedelta(days=k)
        last += wd_mean.get(d.weekday(), 0) + slope * (k / 7)
        band = 1.28 * sd * (k ** 0.5)
        base = last
        points.append({"date": d.isoformat(), "forecast": round(base), "low": round(base - band), "high": round(base + band)})
        if shortfall is None and base < 0:
            shortfall = d.isoformat()
    res = {"points": points}
    if shortfall:
        res["shortfall_date"] = shortfall
        res["message"] = f"Cảnh báo: dòng tiền có thể âm từ ngày {shortfall}. Hãy cân đối chi phí hoặc đẩy nhanh thu tiền."
    else:
        end = points[-1]["forecast"]
        res["message"] = f"Dòng tiền dự báo ổn định trong {days} ngày tới, số dư ước tính khoảng " + f"{end:,}".replace(",", ".") + " đ."
    return res


GRADES = [(80, "A"), (65, "B"), (50, "C"), (35, "D"), (0, "E")]


def grade_of(score):
    return next(g for s, g in GRADES if score >= s)


def health(db, bid):
    ms = monthly(db, bid)
    inc = [m["income"] for m in ms]
    exp = [m["expense"] for m in ms]
    rev = revenue_12m(db, bid)
    rows = txs(db, bid, date.today() - timedelta(days=365))
    pillars = []
    # 1 quy mô
    s = min(20, round(rev / 1_200_000_000 * 20))
    pillars.append(("scale", "Quy mô doanh thu", s, f"Doanh thu 12 tháng đạt {rev:,} đ.".replace(",", ".")))
    # 2 ổn định
    nz = [x for x in inc[:-1] if x > 0]
    cv = statistics.pstdev(nz) / statistics.mean(nz) if len(nz) > 2 and statistics.mean(nz) else 1
    s = max(0, min(20, round(20 * (1 - cv / 0.6))))
    pillars.append(("stability", "Ổn định dòng tiền", s, f"Doanh thu các tháng biến động {cv*100:.0f}% so với mức trung bình." + (" Khá ổn định." if cv < 0.25 else " Cần cải thiện độ đều.")))
    # 3 biên lợi nhuận
    ti, te = sum(inc), sum(exp)
    margin = (ti - te) / ti if ti else 0
    s = max(0, min(20, round(margin / 0.25 * 20)))
    pillars.append(("margin", "Biên lợi nhuận", s, f"Lợi nhuận ròng chiếm {margin*100:.1f}% thu nhập."))
    # 4 minh bạch
    n = len(rows) or 1
    bankshare = sum(1 for t in rows if t.source_kind == "bank") / n
    anom = sum(1 for t in rows if t.is_anomaly) / n
    s = max(0, min(20, round(20 * (0.6 * bankshare + 0.4 * (1 - min(1, anom / 0.05))))))
    pillars.append(("transparency", "Minh bạch dữ liệu", s, f"{bankshare*100:.0f}% giao dịch có nguồn sao kê ngân hàng; {anom*100:.1f}% giao dịch bất thường."))
    # 5 tăng trưởng
    a, b = sum(inc[-4:-1]), sum(inc[-7:-4])
    g = (a - b) / b if b else 0
    s = max(0, min(20, round(10 + g / 0.2 * 10)))
    pillars.append(("growth", "Xu hướng tăng trưởng", s, f"Doanh thu 3 tháng gần nhất {'tăng' if g >= 0 else 'giảm'} {abs(g)*100:.1f}% so với 3 tháng trước đó."))
    score = sum(p[2] for p in pillars)
    return {"score": score, "grade": grade_of(score),
            "pillars": [{"key": k, "name": n_, "score": s_, "max": 20, "reason": r} for k, n_, s_, r in pillars]}


def trust(db, bid):
    rows = txs(db, bid, date.today() - timedelta(days=365))
    n = len(rows) or 1
    spec = [(1, "Sao kê ngân hàng", "bank"), (2, "Tệp nhập (CSV/Excel/XML)", "file"), (3, "Ảnh chụp / nhập tay", None)]
    tiers = []
    for tier, label, kind in spec:
        c = sum(1 for t in rows if (t.source_kind == kind if kind else t.source_kind not in ("bank", "file")))
        tiers.append({"tier": tier, "label": label, "count": c, "pct": round(c / n * 100, 1)})
    w = {1: 1.0, 2: 0.75, 3: 0.4}
    score = round(sum(w[t["tier"]] * t["count"] for t in tiers) / n * 100)
    an = [t for t in rows if t.is_anomaly]
    return {"score": score, "tiers": tiers, "anomalies": [tx_out(t) for t in sorted(an, key=lambda x: x.date, reverse=True)[:20]]}


def passport(db, bid):
    b = db.get(Business, bid)
    h = health(db, bid)
    ms = monthly(db, bid)
    rev = revenue_12m(db, bid)
    avg_net = round(sum(m["income"] - m["expense"] for m in ms) / 12)
    mult = {"A": 12, "B": 9, "C": 6, "D": 3, "E": 0}[h["grade"]]
    limit = max(0, round(avg_net * mult / 1_000_000) * 1_000_000)
    reasons = [f"{p['name']}: {p['reason']}" for p in sorted(h["pillars"], key=lambda p: -p["score"])]
    return {"business": {"name": b.name, "tax_code": b.tax_code, "industry": INDUSTRY.get(b.industry_group, "")},
            "score": h["score"], "grade": h["grade"], "revenue_12m": rev, "avg_monthly_net": avg_net,
            "reasons": reasons, "suggested_limit": limit}


def stress(db, bid, loan, months, rate_pct):
    ms = monthly(db, bid)
    inc = sum(m["income"] for m in ms) / 12
    exp = sum(m["expense"] for m in ms) / 12
    r = rate_pct / 100 / 12
    months = max(1, months)
    pay = loan / months if r == 0 else loan * r / (1 - (1 + r) ** -months)
    out = []
    for name, f, rr in [("Cơ sở", 1.0, rate_pct), ("Doanh thu giảm 20%", 0.8, rate_pct), ("Doanh thu giảm 40%", 0.6, rate_pct)]:
        out.append((name, (inc * f - exp), pay))
    # lãi suất +3 điểm
    r2 = (rate_pct + 3) / 100 / 12
    pay2 = loan / months if r2 == 0 else loan * r2 / (1 - (1 + r2) ** -months)
    out.append(("Lãi suất tăng 3 điểm %", inc - exp, pay2))
    return {"scenarios": [{"name": n, "dscr": round(net / p, 2) if p else 0, "ok": bool(p and net / p >= 1.2)} for n, net, p in out]}


def books_s1a(db, bid):
    rows = [t for t in txs(db, bid, date.today() - timedelta(days=365)) if is_revenue(t)]
    rr = [{"date": t.date.isoformat(), "description": t.description, "amount": t.amount} for t in rows]
    return {"kind": "S1A", "rows": rr, "total": sum(r["amount"] for r in rr)}


def books_s2a(db, bid):
    b = db.get(Business, bid)
    g = b.industry_group if b.industry_group in TAX_RATES else 2
    vat_r, pit_r = TAX_RATES[g]
    rows = []
    for m in monthly(db, bid):
        pass
    rev_m = defaultdict(int)
    for t in txs(db, bid, date.today() - timedelta(days=365)):
        if is_revenue(t):
            rev_m[t.date.strftime("%Y-%m")] += t.amount
    for k in month_keys():
        r = rev_m.get(k, 0)
        rows.append({"month": k, "revenue": r, "vat": round(r * vat_r / 100), "pit": round(r * pit_r / 100)})
    tr = sum(r["revenue"] for r in rows)
    return {"kind": "S2A", "rate": TOTAL_RATE[g], "rows": rows, "total_revenue": tr, "total_tax": sum(r["vat"] + r["pit"] for r in rows)}

import os
import statistics
from collections import defaultdict, namedtuple
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import select
from ..models import Transaction, Business

VN = ZoneInfo("Asia/Ho_Chi_Minh")
THRESHOLD = 1_000_000_000
# Nhóm ngành theo Thông tư 40/2021/TT-BTC (Phụ lục I): (GTGT%, TNCN%)
INDUSTRY = {1: "Phân phối, cung cấp hàng hóa",
            2: "Dịch vụ, xây dựng không bao thầu nguyên vật liệu",
            3: "Sản xuất, vận tải, dịch vụ có gắn với hàng hóa, xây dựng có bao thầu nguyên vật liệu",
            4: "Hoạt động kinh doanh khác"}
TAX_RATES = {1: (1.0, 0.5), 2: (5.0, 2.0), 3: (3.0, 1.5), 4: (2.0, 1.0)}
TOTAL_RATE = {1: 1.5, 2: 7.0, 3: 4.5, 4: 3.0}
# Ngưỡng doanh thu/năm không phải nộp GTGT, TNCN (cấu hình qua env; kiểm tra lại theo luật hiện hành trước khi dùng thật)
REVENUE_EXEMPT = int(os.getenv("REVENUE_EXEMPT") or 500_000_000)
LEGAL_BASIS = "Thông tư 40/2021/TT-BTC (tỷ lệ % trên doanh thu theo nhóm ngành)"
LOAN_IN, LOAN_PAY = "Vốn vay", "Trả nợ vay"

Row = namedtuple("Row", "date amount direction category source_kind is_anomaly")


def today_vn() -> date:
    return datetime.now(VN).date()


def _rows(db, bid, since: date | None = None, until: date | None = None) -> list[Row]:
    T = Transaction
    q = select(T.date, T.amount, T.direction, T.category, T.source_kind, T.is_anomaly).where(T.business_id == bid)
    if since:
        q = q.where(T.date >= since)
    if until:
        q = q.where(T.date <= until)
    return [Row(*r) for r in db.execute(q.order_by(T.date)).all()]


def ctx(db, bid, today: date | None = None):
    """Nạp 1 lần ~13 tháng giao dịch dạng tuple cho mọi phép tính."""
    today = today or today_vn()
    return _rows(db, bid, today - timedelta(days=400)), today


def txs(db, bid, since: date | None = None):
    q = db.query(Transaction).filter(Transaction.business_id == bid)
    if since:
        q = q.filter(Transaction.date >= since)
    return q.order_by(Transaction.date).all()


def month_keys(n=12, today=None):
    today = today or today_vn()
    y, m = today.year, today.month
    out = []
    for _ in range(n):
        out.append(f"{y}-{m:02d}")
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    return out[::-1]


def is_revenue(t):
    return t.direction == "in" and t.category != LOAN_IN


def monthly_rows(rows, today):
    keys = month_keys(today=today)
    agg = {k: [0, 0, 0] for k in keys}
    for t in rows:
        k = t.date.strftime("%Y-%m")
        if k in agg:
            if t.direction == "out":
                agg[k][1] += t.amount
            elif is_revenue(t):
                agg[k][0] += t.amount
            else:
                agg[k][2] += t.amount
    return [{"month": k, "income": v[0], "expense": v[1], "loan_in": v[2]} for k, v in agg.items()]


def monthly(db, bid):
    return monthly_rows(*ctx(db, bid))


def rev12_rows(rows, today):
    since = today - timedelta(days=365)
    return sum(t.amount for t in rows if t.date >= since and is_revenue(t))


def revenue_12m(db, bid):
    return rev12_rows(*ctx(db, bid))


def tx_out(t):
    return {"id": t.id, "date": t.date.isoformat(), "amount": t.amount, "direction": t.direction,
            "description": t.description, "counterparty": t.counterparty, "category": t.category,
            "category_by": t.category_by, "is_anomaly": t.is_anomaly, "source_kind": t.source_kind}


def dashboard(db, bid, c=None):
    rows, today = c or ctx(db, bid)
    since = today - timedelta(days=30)
    inc = sum(t.amount for t in rows if t.date > since and is_revenue(t))
    exp = sum(t.amount for t in rows if t.date > since and t.direction == "out")
    rev = rev12_rows(rows, today)
    recent = (db.query(Transaction).filter(Transaction.business_id == bid)
              .order_by(Transaction.date.desc(), Transaction.id.desc()).limit(8).all())
    return {"income": inc, "expense": exp, "net": inc - exp, "revenue_12m": rev,
            "threshold_pct": round(rev / THRESHOLD * 100, 1), "monthly": monthly_rows(rows, today),
            "recent": [tx_out(t) for t in recent]}


def forecast(db, bid, days=30, opening_balance: int | None = None):
    today = today_vn()
    rows = _rows(db, bid, today - timedelta(days=120))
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
    avg_daily = statistics.mean(vals) if vals else 0.0
    # Xu hướng: độ dốc tổng tuần 12 tuần gần nhất, quy về mức thay đổi theo ngày mỗi tuần
    weeks = [sum(vals[i:i + 7]) for i in range(len(vals) - 84, len(vals) - 7 + 1, 7)]
    slope = 0.0
    if len(weeks) >= 4:
        xs = list(range(len(weeks)))
        mx, my = statistics.mean(xs), statistics.mean(weeks)
        den = sum((x - mx) ** 2 for x in xs) or 1
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, weeks)) / den / 7
    cap = 0.05 * (statistics.mean([abs(v) for v in vals]) if vals else 0)  # chặn để dự báo 90 ngày không bùng nổ
    slope = max(-cap, min(cap, slope))

    b = Business.__table__
    estimated = False
    if opening_balance is not None:
        db.execute(b.update().where(b.c.id == bid).values(cash_balance=int(opening_balance)))
        db.commit()
        bal_today = float(opening_balance)
    else:
        saved = db.execute(select(b.c.cash_balance).where(b.c.id == bid)).scalar()
        if saved is not None:
            bal_today = float(saved)
        else:
            estimated = True
            bal_today = sum(t.amount for t in rows if t.direction == "out" and t.date > today - timedelta(days=30)) * 0.5
    # Lùi từ số dư hôm nay để có chuỗi số dư 30 ngày qua
    hist30 = hist[-31:]
    bals, cum = {}, bal_today
    for d in reversed(hist30):
        bals[d] = cum
        cum -= net.get(d, 0.0)
    points = []
    for d in hist30:
        pt = {"date": d.isoformat(), "actual": round(bals[d])}
        if d == today:
            pt["forecast"] = pt["low"] = pt["high"] = round(bals[d])
        points.append(pt)
    last, shortfall = bal_today, None
    for k in range(1, days + 1):
        d = today + timedelta(days=k)
        last += wd_mean.get(d.weekday(), 0) + slope * ((k + 45) / 7)
        band = 1.28 * sd * (k ** 0.5)
        points.append({"date": d.isoformat(), "forecast": round(last), "low": round(last - band), "high": round(last + band)})
        if shortfall is None and last < 0:
            shortfall = d.isoformat()
    est = " (ước tính)" if estimated else ""
    res = {"points": points, "balance_estimated": estimated, "avg_daily_net": round(avg_daily), "confidence": "80%"}
    if shortfall:
        res["shortfall_date"] = shortfall
        res["message"] = f"Cảnh báo{est}: dòng tiền có thể âm từ ngày {shortfall}. Hãy cân đối chi phí hoặc đẩy nhanh thu tiền."
    else:
        end = points[-1]["forecast"]
        res["message"] = f"Dòng tiền dự báo ổn định trong {days} ngày tới, số dư ước tính khoảng " + f"{end:,}".replace(",", ".") + " đ."
    if estimated:
        res["message"] += " Nhập số dư hiện tại để dự báo chính xác hơn."
    return res


GRADES = [(80, "A"), (65, "B"), (50, "C"), (35, "D"), (0, "E")]


def grade_of(score):
    return next(g for s, g in GRADES if score >= s)


def health_rows(rows, today):
    ms = monthly_rows(rows, today)
    inc = [m["income"] for m in ms]
    exp = [m["expense"] for m in ms]
    rev = rev12_rows(rows, today)
    rows = [t for t in rows if t.date >= today - timedelta(days=365)]
    pillars = []
    s = min(20, round(rev / 1_200_000_000 * 20))
    pillars.append(("scale", "Quy mô doanh thu", s, f"Doanh thu 12 tháng đạt {rev:,} đ.".replace(",", ".")))
    nz = [x for x in inc[:-1] if x > 0]
    cv = statistics.pstdev(nz) / statistics.mean(nz) if len(nz) > 2 and statistics.mean(nz) else 1
    s = max(0, min(20, round(20 * (1 - cv / 0.6))))
    pillars.append(("stability", "Ổn định dòng tiền", s, f"Doanh thu các tháng biến động {cv*100:.0f}% so với mức trung bình." + (" Khá ổn định." if cv < 0.25 else " Cần cải thiện độ đều.")))
    ti, te = sum(inc), sum(exp)
    margin = (ti - te) / ti if ti else 0
    s = max(0, min(20, round(margin / 0.25 * 20)))
    pillars.append(("margin", "Biên lợi nhuận", s, f"Lợi nhuận ròng chiếm {margin*100:.1f}% doanh thu (không tính tiền vay)."))
    n = len(rows) or 1
    bankshare = sum(1 for t in rows if t.source_kind == "bank") / n
    anom = sum(1 for t in rows if t.is_anomaly) / n
    s = max(0, min(20, round(20 * (0.6 * bankshare + 0.4 * (1 - min(1, anom / 0.05)))))) if rows else 0
    pillars.append(("transparency", "Minh bạch dữ liệu", s, f"{bankshare*100:.0f}% giao dịch có nguồn sao kê ngân hàng; {anom*100:.1f}% giao dịch bất thường."))
    a, b = sum(inc[-4:-1]), sum(inc[-7:-4])
    g = (a - b) / b if b else 0
    if b:
        s = max(0, min(20, round(10 + g / 0.2 * 10)))
        r = f"Doanh thu 3 tháng gần nhất {'tăng' if g >= 0 else 'giảm'} {abs(g)*100:.1f}% so với 3 tháng trước đó."
    else:
        s, r = 0, "Chưa đủ dữ liệu để đánh giá tăng trưởng."
    pillars.append(("growth", "Xu hướng tăng trưởng", s, r))
    score = sum(p[2] for p in pillars)
    enough = sum(1 for x in inc if x > 0) >= 3 and rev > 0
    return {"score": score, "grade": grade_of(score) if enough else "E",
            "pillars": [{"key": k, "name": n_, "score": s_, "max": 20, "reason": r_} for k, n_, s_, r_ in pillars],
            "_enough": enough}


def _pub(h):
    return {k: v for k, v in h.items() if not k.startswith("_")}


def health(db, bid, c=None):
    return _pub(health_rows(*(c or ctx(db, bid))))


def trust(db, bid):
    rows = _rows(db, bid, today_vn() - timedelta(days=365))
    n = len(rows) or 1
    spec = [(1, "Sao kê ngân hàng", "bank"), (2, "Tệp nhập (CSV/Excel/XML)", "file"), (3, "Ảnh chụp / nhập tay", None)]
    tiers = []
    for tier, label, kind in spec:
        c = sum(1 for t in rows if (t.source_kind == kind if kind else t.source_kind not in ("bank", "file")))
        tiers.append({"tier": tier, "label": label, "count": c, "pct": round(c / n * 100, 1)})
    w = {1: 1.0, 2: 0.75, 3: 0.4}
    score = round(sum(w[t["tier"]] * t["count"] for t in tiers) / n * 100)
    an = (db.query(Transaction).filter(Transaction.business_id == bid, Transaction.is_anomaly.is_(True),
                                       Transaction.date >= today_vn() - timedelta(days=365))
          .order_by(Transaction.date.desc()).limit(20).all())
    return {"score": score, "tiers": tiers, "anomalies": [tx_out(t) for t in an]}


def passport_rows(rows, today, b):
    h = health_rows(rows, today)
    ms = monthly_rows(rows, today)
    rev = rev12_rows(rows, today)
    full = ms[:-1]  # 11 tháng đã trọn vẹn, bỏ tháng hiện tại
    avg_net = round(sum(m["income"] - m["expense"] for m in full) / len(full))
    reasons = [f"{p['name']}: {p['reason']}" for p in sorted(h["pillars"], key=lambda p: -p["score"])]
    if not h["_enough"]:
        grade, limit = "E", 0
        reasons = ["Chưa đủ dữ liệu (cần ≥3 tháng)"] + reasons
    else:
        grade = h["grade"]
        mult = {"A": 12, "B": 9, "C": 6, "D": 3, "E": 0}[grade]
        limit = max(0, round(avg_net * mult / 1_000_000) * 1_000_000)
    return {"business": {"name": b.name, "tax_code": b.tax_code, "industry": INDUSTRY.get(b.industry_group, "")},
            "score": h["score"], "grade": grade, "revenue_12m": rev, "avg_monthly_net": avg_net,
            "reasons": reasons, "suggested_limit": limit}


def passport(db, bid, c=None):
    return passport_rows(*(c or ctx(db, bid)), db.get(Business, bid))


def _pay(loan, months, rate_pct):
    r = rate_pct / 100 / 12
    return loan / months if r == 0 else loan * r / (1 - (1 + r) ** -months)


def stress(db, bid, loan, months, rate_pct, c=None):
    """DSCR = (doanh thu TB × hệ số − chi phí hoạt động TB) / (khoản trả mới + trả nợ vay hiện có TB)."""
    rows, today = c or ctx(db, bid)
    keys = month_keys(today=today)[:-1]
    rev, opex, debt = defaultdict(int), defaultdict(int), defaultdict(int)
    for t in rows:
        k = t.date.strftime("%Y-%m")
        if is_revenue(t):
            rev[k] += t.amount
        elif t.direction == "out":
            (debt if t.category == LOAN_PAY else opex)[k] += t.amount
    n = len(keys)
    inc = sum(rev[k] for k in keys) / n
    exp = sum(opex[k] for k in keys) / n
    old = sum(debt[k] for k in keys) / n
    pay, pay2 = _pay(loan, months, rate_pct), _pay(loan, months, rate_pct + 3)
    out = [("Cơ sở", inc - exp, pay + old), ("Doanh thu giảm 20%", inc * 0.8 - exp, pay + old),
           ("Doanh thu giảm 40%", inc * 0.6 - exp, pay + old), ("Lãi suất tăng 3 điểm %", inc - exp, pay2 + old)]
    return {"scenarios": [{"name": n_, "dscr": round(net / p, 2) if p else 0, "ok": bool(p and net / p >= 1.2)} for n_, net, p in out],
            "monthly_payment": round(pay), "existing_debt_service": round(old)}


def books_s1a(db, bid):
    rows = [t for t in txs(db, bid, today_vn() - timedelta(days=365)) if is_revenue(t)]
    rr = [{"date": t.date.isoformat(), "description": t.description, "amount": t.amount} for t in rows]
    return {"kind": "S1A", "rows": rr, "total": sum(r["amount"] for r in rr)}


def books_s2a(db, bid, year: int | None = None, quarter: int | None = None):
    today = today_vn()
    year = year or today.year
    b = db.get(Business, bid)
    g = b.industry_group if b.industry_group in TAX_RATES else 2
    vat_r, pit_r = TAX_RATES[g]
    rev_m = defaultdict(int)
    for t in _rows(db, bid, date(year, 1, 1), date(year, 12, 31)):
        if is_revenue(t):
            rev_m[t.date.month] += t.amount
    year_rev = sum(rev_m.values())
    exempt = year_rev <= REVENUE_EXEMPT
    months = range(3 * quarter - 2, 3 * quarter + 1) if quarter else range(1, 13)
    rows = []
    for m in months:
        if year > today.year or (year == today.year and m > today.month):
            break
        r = rev_m.get(m, 0)
        rows.append({"month": f"{year}-{m:02d}", "revenue": r,
                     "vat": 0 if exempt else round(r * vat_r / 100), "pit": 0 if exempt else round(r * pit_r / 100)})
    tr = sum(r["revenue"] for r in rows)
    res = {"kind": "S2A", "year": year, "quarter": quarter, "industry": INDUSTRY[g], "rate": TOTAL_RATE[g],
           "vat_rate": vat_r, "pit_rate": pit_r, "legal_basis": LEGAL_BASIS, "revenue_exempt": REVENUE_EXEMPT,
           "year_revenue": year_rev, "rows": rows, "total_revenue": tr, "total_tax": sum(r["vat"] + r["pit"] for r in rows)}
    if exempt:
        res["note"] = "Doanh thu dưới ngưỡng chịu thuế"
    return res

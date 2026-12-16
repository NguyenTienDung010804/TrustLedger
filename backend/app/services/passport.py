"""Hộ chiếu tín dụng có trọng số bằng chứng: điểm F (tài chính) + E (bằng chứng), giới hạn hạng, hạn mức có kiểm tra DSCR,
và phát hành tài liệu có mã băm SHA-256 để xác minh."""
import hashlib
import json
import os
import secrets
import statistics
from collections import defaultdict
from datetime import timedelta
from sqlalchemy import select
from ..i18n import t, norm_lang
from ..models import Business, AuditLog, PassportDocument, Transaction, now_utc, iso_z
from . import analytics as A
from .evidence import evaluate, w_eff, grade_of_score, METHODOLOGY_VERSION, EXTERNAL, tier_of

RATE_PCT = float(os.getenv("PASSPORT_RATE_PCT") or 12)
TENOR = int(os.getenv("PASSPORT_TENOR_MONTHS") or 12)
LIMIT_CAP = int(os.getenv("PASSPORT_LIMIT_CAP") or 1_000_000_000)
MIN_DSCR = 1.25
VALID_DAYS = 30
GRADE_FACTOR = {"A": 1.0, "B": 0.85, "C": 0.6, "D": 0.3, "E": 0.0}
ORDER = "ABCDE"


def _cap(g, worst):
    return g if ORDER.index(g) >= ORDER.index(worst) else worst


def haircut(e):
    return 1.0 if e >= 80 else 0.8 if e >= 60 else 0.5 if e >= 40 else 0.0


def annuity(p, n=TENOR, rate_pct=RATE_PCT):
    r = rate_pct / 100 / 12
    return p * n if r == 0 else p * (1 - (1 + r) ** -n) / r


def instalment(loan, n=TENOR, rate_pct=RATE_PCT):
    r = rate_pct / 100 / 12
    return loan / n if r == 0 else loan * r / (1 - (1 + r) ** -n)


def build(db, bid, c, lang="vi") -> dict:
    lang = norm_lang(lang)
    rows_all, today = c
    b = db.get(Business, bid)
    ev = evaluate(rows_all, today, lang)
    rows, ws = ev.pop("_rows"), ev.pop("_weights")
    has_ext, last_date = ev.pop("_has_external"), ev.pop("_last_date")

    # Sổ có trọng số: mỗi khoản doanh thu tính amt × (0,5 + 0,5·w)
    weighted = [r._replace(amount=round(r.amount * w_eff(w))) if A.is_revenue(r) else r for r, w in zip(rows, ws)]
    h = A.health_rows(weighted, today, lang, weighted=True)
    F = h["score"]
    E = ev["score"]
    S = round(0.7 * F + 0.3 * E)

    raw_ms = A.monthly_rows(rows, today)
    w_ms = A.monthly_rows(weighted, today)
    keys = [m["month"] for m in raw_ms]
    months_of_data = len({r.date.strftime("%Y-%m") for r in rows} & set(keys))
    rev = A.rev12_rows(rows, today)
    exp12 = sum(m["expense"] for m in raw_ms)
    full = raw_ms[:-1]
    avg_net = round(sum(m["income"] - m["expense"] for m in full) / len(full))

    # Hạn mức: trung vị 6 tháng trọn vẹn gần nhất
    last6 = set(keys[-7:-1])
    opex, debt = defaultdict(int), defaultdict(int)
    for r in rows:
        k = r.date.strftime("%Y-%m")
        if k in last6 and r.direction == "out":
            (debt if r.category == A.LOAN_PAY else opex)[k] += r.amount
    wrev = {m["month"]: m["income"] for m in w_ms}
    l6 = sorted(last6)
    Rv = statistics.median([wrev[k] for k in l6]) if l6 else 0
    NCF = statistics.median([wrev[k] - opex[k] for k in l6]) if l6 else 0
    old_debt = statistics.median([debt[k] for k in l6]) if l6 else 0
    Pmax = max(0.0, NCF / MIN_DSCR - old_debt)
    L_rev = 2 * Rv
    L_dscr = annuity(Pmax)
    H = haircut(E)

    caps = []
    reasons = [f"{p['name']}: {p['reason']}" for p in sorted(h["pillars"], key=lambda p: -p["score"])]
    reasons.append(f"{t(lang, 'p.evidence')}: " + t(lang, "r.evidence", e=E, lvl=ev["level_label"], cov=ev["coverage_pct"],
                                                    rec=round((ev["reconciled_ratio"] or 0) * 100, 1)))
    if not h["_enough"]:
        grade = "E"
        caps.append("no_data")
        reasons = [t(lang, "insufficient_data")] + reasons
    else:
        grade = grade_of_score(S)
        if E < 40:
            grade = _cap(grade, "D")
            caps.append("insufficient_evidence")
            reasons = [t(lang, "insufficient_evidence")] + reasons
        elif E < 60:
            grade = _cap(grade, "C")
            caps.append("evidence_low")
        elif E < 80:
            grade = _cap(grade, "B")
            caps.append("evidence_medium")
        if months_of_data < 3:
            grade = _cap(grade, "C")
            caps.append("few_months")
        if not has_ext:
            grade = _cap(grade, "C")
            caps.append("no_external")
    gf = GRADE_FACTOR[grade]
    limit = 0
    if grade != "E" and E >= 40:
        limit = int(min(L_rev, L_dscr) * H * gf // 1_000_000 * 1_000_000)
        limit = max(0, min(limit, LIMIT_CAP))
    pay = instalment(limit) + old_debt if limit else 0
    dscr = round(NCF / pay, 2) if pay else None
    caps_txt = [t(lang, f"cap.{k}") for k in caps]
    reasons += caps_txt
    if h["_enough"] and Pmax <= 0:
        reasons.append(t(lang, "r.no_capacity"))
    if dscr is not None and dscr < MIN_DSCR:
        reasons.append(t(lang, "dscr_warn"))
    ev["caps_applied"] = caps_txt
    ev["cap_keys"] = caps

    # Chỉ số chính
    inc = [m["income"] for m in full]
    nz = [x for x in inc if x > 0]
    cv = statistics.pstdev(nz) / statistics.mean(nz) * 100 if len(nz) > 2 and statistics.mean(nz) else None
    a3, b3 = sum(inc[-3:]), sum(inc[-6:-3])
    cum = peak = 0
    dd = 0
    for m in raw_ms:
        cum += m["income"] - m["expense"]
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    daily_exp = exp12 / 365 if exp12 else 0
    metrics = {
        "months_of_data": months_of_data, "revenue_12m": rev, "revenue_12m_weighted": A.rev12_rows(weighted, today),
        "expense_12m": exp12, "net_12m": rev - exp12, "avg_monthly_revenue": round(rev / 12),
        "median_monthly_revenue": round(statistics.median(inc)) if inc else 0, "avg_monthly_net": avg_net,
        "margin_pct": round((rev - exp12) / rev * 100, 1) if rev else 0.0,
        "revenue_cv_pct": round(cv, 1) if cv is not None else 0.0,
        "growth_3m_pct": round((a3 - b3) / b3 * 100, 1) if b3 else 0.0,
        "anomaly_pct": round(sum(1 for r in rows if r.is_anomaly) / len(rows) * 100, 2) if rows else 0.0,
        "cash_buffer_days": round(b.cash_balance / daily_exp) if b.cash_balance is not None and daily_exp else None,
        "max_monthly_drawdown": round(dd) if rows else None,
        "dscr_at_limit": dscr, "last_data_date": last_date.isoformat() if last_date else None,
    }
    pillars = [dict(p, weight_pct=14) for p in h["pillars"]]
    pillars.append({"key": "evidence", "name": t(lang, "p.evidence"), "score": E, "max": 100, "weight_pct": 30,
                    "reason": t(lang, "r.evidence", e=E, lvl=ev["level_label"], cov=ev["coverage_pct"],
                                rec=round((ev["reconciled_ratio"] or 0) * 100, 1))})

    # Phụ lục: cơ cấu theo hạng từng tháng, đối tác lớn
    tier_m = {k: {"A": 0, "B": 0, "C": 0, "D": 0} for k in keys}
    cust, supp = defaultdict(int), defaultdict(int)
    for r, w in zip(rows, ws):
        k = r.date.strftime("%Y-%m")
        if A.is_revenue(r):
            if k in tier_m:
                tier_m[k][tier_of(r)[0]] += r.amount
            cust[r.counterparty or "-"] += r.amount
        elif r.direction == "out":
            supp[r.counterparty or "-"] += r.amount
    exp_tot = exp12 or 1

    def top(d, tot):
        return [{"name": n, "amount": v, "share_pct": round(v / (tot or 1) * 100, 1)}
                for n, v in sorted(d.items(), key=lambda kv: -kv[1])[:10]]

    return {
        "business": {"name": b.name, "tax_code": b.tax_code, "industry": t(lang, f"industry.{b.industry_group}"),
                     "industry_group": b.industry_group},
        "lang": lang, "score": S, "financial_score": F, "grade": grade, "revenue_12m": rev, "avg_monthly_net": avg_net,
        "reasons": reasons, "suggested_limit": limit,
        "evidence": ev, "metrics": metrics, "pillars": pillars,
        "monthly": [{"month": m["month"], "income": m["income"], "expense": m["expense"], "net": m["income"] - m["expense"]} for m in raw_ms],
        "limit_calc": {"rv": round(Rv), "ncf": round(NCF), "existing_debt_service": round(old_debt), "pmax": round(Pmax),
                       "l_rev": round(L_rev), "l_dscr": round(L_dscr), "haircut": H, "grade_factor": gf, "dscr": dscr,
                       "min_dscr": MIN_DSCR, "tenor": TENOR, "rate": RATE_PCT, "cap": LIMIT_CAP, "limit": limit},
        "appendix": {"tier_monthly": [{"month": k, **v} for k, v in tier_m.items()],
                     "top_customers": top(cust, rev), "top_suppliers": top(supp, exp_tot)},
        "methodology_version": METHODOLOGY_VERSION,
    }


def _ledger_head(db, bid):
    """Mã băm chuỗi sổ cái: SHA-256 nối tiếp (id, ngày, số tiền, chiều, nguồn) theo thứ tự id."""
    h = hashlib.sha256(b"trustledger-ledger").hexdigest()
    T = Transaction
    q = select(T.id, T.date, T.amount, T.direction, T.source_kind).where(T.business_id == bid).order_by(T.id)
    n = 0
    for r in db.execute(q):
        h = hashlib.sha256(f"{h}|{r[0]}|{r[1]}|{r[2]}|{r[3]}|{r[4]}".encode()).hexdigest()
        n += 1
    return h, n


def canonical(payload: dict) -> str:
    body = {k: v for k, v in payload.items() if k not in ("document", "consent")}
    return json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def base_url(request) -> str:
    env = (os.getenv("PUBLIC_BASE_URL") or "").rstrip("/")
    return env or str(request.base_url).rstrip("/")


def issue(db, bid, payload: dict, request, actor_id=None, action=None) -> dict:
    """Gắn khối document (id, hạn, sha256, verify_url). Dùng lại tài liệu còn hạn nếu nội dung không đổi."""
    head, n = _ledger_head(db, bid)
    imports = (db.query(AuditLog).filter(AuditLog.business_id == bid, AuditLog.action.like("ingest.%"))
               .order_by(AuditLog.at.desc()).limit(10).all())
    edits = db.query(AuditLog).filter(AuditLog.business_id == bid, AuditLog.action == "tx.recategorize").count()
    payload["audit"] = {"ledger_hash_head": head, "ledger_tx_count": n, "category_edits": edits,
                        "imports": [{"at": iso_z(a.at), "detail": a.detail} for a in imports]}
    body = canonical(payload)
    sha = hashlib.sha256(body.encode()).hexdigest()
    now = now_utc()
    doc = (db.query(PassportDocument).filter(PassportDocument.business_id == bid, PassportDocument.sha256 == sha,
                                             PassportDocument.revoked.is_(False), PassportDocument.valid_until > now)
           .order_by(PassportDocument.issued_at.desc()).first())
    if not doc:
        doc = PassportDocument(id=f"TL-{now.year}-{secrets.token_hex(4).upper()}", business_id=bid, lang=payload.get("lang", "vi"),
                               payload_json=body, sha256=sha, issued_at=now.replace(microsecond=0),
                               valid_until=(now + timedelta(days=VALID_DAYS)).replace(microsecond=0))
        db.add(doc)
        db.add(AuditLog(actor_user_id=actor_id, business_id=bid, action="passport.issue", detail=f"Phát hành hộ chiếu {doc.id}"))
    if action:
        db.add(AuditLog(actor_user_id=actor_id, business_id=bid, action=action, detail=f"Xuất PDF hộ chiếu {doc.id} ({payload.get('lang')})"))
    db.commit()
    payload["document"] = {"id": doc.id, "issued_at": iso_z(doc.issued_at), "valid_until": iso_z(doc.valid_until),
                           "sha256": doc.sha256, "verify_url": f"{base_url(request)}/verify/{doc.id}"}
    return payload


def mask_name(name: str) -> str:
    parts = (name or "").split()
    if not parts:
        return ""
    return " ".join([parts[0]] + [p[0] + "***" for p in parts[1:]])


def verify(db, doc_id: str) -> dict | None:
    doc = db.get(PassportDocument, doc_id)
    if not doc:
        return None
    ok = hashlib.sha256(doc.payload_json.encode()).hexdigest() == doc.sha256
    try:
        p = json.loads(doc.payload_json)
    except ValueError:
        p, ok = {}, False
    valid = ok and not doc.revoked and doc.valid_until > now_utc()
    return {"valid": valid, "id": doc.id, "business_name_masked": mask_name(p.get("business", {}).get("name", "")),
            "issued_at": iso_z(doc.issued_at), "valid_until": iso_z(doc.valid_until), "sha256": doc.sha256,
            "grade": p.get("grade"), "revoked": bool(doc.revoked)}

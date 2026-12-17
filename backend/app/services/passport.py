"""Hộ chiếu tín dụng TL-SCORE-3.0: 5 trụ tài chính (F) + chất lượng bằng chứng (E) + hệ số toàn vẹn (I),
giới hạn hạng, điều kiện loại trực tiếp, hạn mức v3, mã lý do, dải PD tham khảo, và phát hành tài liệu có mã băm SHA-256.

build_core() là hàm thuần (không truy cập CSDL) để bộ gợi ý có thể mô phỏng "nếu ... thì điểm thay đổi bao nhiêu"."""
import hashlib
import json
import os
import secrets
import statistics
from collections import defaultdict
from datetime import date, timedelta
from sqlalchemy import select
from ..i18n import t, norm_lang
from ..models import Business, AuditLog, PassportDocument, Transaction, DebtDeclaration, Representation, CicReport, now_utc, iso_z
from . import analytics as A
from . import integrity as IG
from . import cic as CIC
from .evidence import (evaluate, w_eff, grade_of_score, METHODOLOGY_VERSION, EXTERNAL, EVIDENCE_TIERS, TIER_KEYS,
                       COVERAGE_CAP, LATE_TIER, DOWNGRADED_BANK, THREE_WAY_BONUS)

RATE_PCT = float(os.getenv("PASSPORT_RATE_PCT") or 12)
TENOR = int(os.getenv("PASSPORT_TENOR_MONTHS") or 12)
LIMIT_CAP = int(os.getenv("PASSPORT_LIMIT_CAP") or 500_000_000)  # thí điểm 500 triệu
EINV_THRESHOLD = int(os.getenv("EINV_THRESHOLD") or 1_000_000_000)
SIMPLIFIED_APPRAISAL = 100_000_000
MIN_DSCR = 1.25
VALID_DAYS = 30
STALE_DAYS = 45
REPRESENTATION_VERSION = "REP-1.0"
GRADE_FACTOR = {"A": 1.0, "B": 0.85, "C": 0.6, "D": 0.3, "E": 0.0}
PD_BANDS = {"A": "<1%", "B": "1-3%", "C": "3-8%", "D": "8-20%", "E": "n/a"}
ORDER = "ABCDE"
PILLAR_W = {"capacity": 30, "stability": 20, "history": 15, "tax": 15, "conduct": 20}
SUB_W = {"capacity": {"dscr": 0.7, "margin": 0.3}, "stability": {"cv": 0.5, "trend": 0.25, "drawdown": 0.25},
         "history": {"months": 0.5, "top1": 0.3, "repeat": 0.2}, "tax": {"declared": 0.4, "gap": 0.4, "einvoice": 0.2},
         "conduct": {"timeliness": 0.35, "debt_declared": 0.25, "debt_group": 0.25, "buffer": 0.15}}
E_W = {"R": 0.35 / 0.9, "C": 0.25 / 0.9, "X": 0.20 / 0.9, "T": 0.10 / 0.9}
F_SHARE, E_SHARE = 0.65, 0.35
# mã lý do cho từng tín hiệu: (âm, dương)
SIGNAL_CODE = {("capacity", "dscr"): ("R01", "P01"), ("capacity", "margin"): ("R06", None),
               ("stability", "cv"): ("R03", "P02"), ("stability", "trend"): ("R13", None), ("stability", "drawdown"): ("R03", None),
               ("history", "months"): ("R02", None), ("history", "top1"): ("R07", None), ("history", "repeat"): ("R07", None),
               ("tax", "declared"): ("R09", "P04"), ("tax", "gap"): ("R10", None), ("tax", "einvoice"): ("R04", None),
               ("conduct", "timeliness"): ("R08", "P05"), ("conduct", "debt_declared"): ("R12", None),
               ("conduct", "debt_group"): ("R12", None), ("conduct", "buffer"): ("R01", None),
               ("evidence", "R"): ("R04", None), ("evidence", "C"): ("R04", None), ("evidence", "X"): ("R11", "P03"),
               ("evidence", "T"): ("R14", None)}


def params() -> dict:
    """Mọi trọng số và ngưỡng của mô hình: băm lại thành params_hash in trên hộ chiếu."""
    return {"model_version": METHODOLOGY_VERSION, "pillar_w": PILLAR_W, "sub_w": SUB_W, "f_share": F_SHARE, "e_share": E_SHARE,
            "e_w": {k: round(v, 6) for k, v in E_W.items()}, "tiers": EVIDENCE_TIERS, "late_tier": LATE_TIER,
            "downgraded_bank": DOWNGRADED_BANK, "three_way_bonus": THREE_WAY_BONUS, "coverage_cap": COVERAGE_CAP,
            "penalty": IG.PENALTY, "margin_bands": IG.MARGIN_BANDS, "grade_factor": GRADE_FACTOR, "pd_bands": PD_BANDS,
            "min_dscr": MIN_DSCR, "tenor": TENOR, "rate_pct": RATE_PCT, "limit_cap": LIMIT_CAP, "einv_threshold": EINV_THRESHOLD,
            "limit": {"l_rev_x": 3, "l_ann": 0.30, "l_first": 0.15, "ncf_share": 0.5, "integrity": [0.6, 0.4]},
            "grade_cuts": [80, 65, 50, 35], "stale_days": STALE_DAYS, "cic": CIC.params()}


def params_hash() -> str:
    return hashlib.sha256(json.dumps(params(), sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()


PARAMS_HASH = params_hash()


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


def lin(x, x0, x1):
    """Nội suy tuyến tính 0..100: x0 -> 0, x1 -> 100 (x1 có thể nhỏ hơn x0)."""
    if x0 == x1:
        return 100.0
    v = (x - x0) / (x1 - x0)
    return max(0.0, min(100.0, 100 * v))


def mask_name(name: str) -> str:
    parts = (name or "").split()
    if not parts:
        return ""
    return " ".join([parts[0]] + [p[0] + "***" for p in parts[1:]])


def load_ctx(db, bid, today=None) -> dict:
    """Mọi dữ liệu ngoài giao dịch mà build_core cần (hồ sơ, nợ tự khai, cam kết, lịch sử chỉnh sửa và phát hành)."""
    b = db.get(Business, bid)
    now = now_utc()
    debts = [{"lender": d.lender, "monthly_payment": d.monthly_payment, "outstanding": d.outstanding, "debt_group": d.debt_group,
              "declared_at": iso_z(d.declared_at)} for d in db.query(DebtDeclaration).filter_by(business_id=bid).all()]
    rep = db.query(Representation).filter_by(business_id=bid).order_by(Representation.at.desc()).first()
    edits = db.query(AuditLog).filter(AuditLog.business_id == bid, AuditLog.action.like("tx.%"),
                                      AuditLog.at > now - timedelta(days=7)).count()
    docs = (db.query(PassportDocument.payload_json).filter(PassportDocument.business_id == bid,
                                                         PassportDocument.issued_at > now - timedelta(days=30))
            .order_by(PassportDocument.issued_at).all())
    hist = []
    for (pj,) in docs:
        try:
            hist.append(json.loads(pj).get("grade"))
        except ValueError:
            pass
    cic, req = cic_ctx(db, bid)
    return {"business_id": bid, "name": b.name, "tax_code": b.tax_code, "industry_group": b.industry_group,
            "sector": b.sector or IG.SECTOR_OF_GROUP.get(b.industry_group, "other"), "owner_name": b.owner_name or "",
            "cash_balance": b.cash_balance, "declared_revenue_12m": b.declared_revenue_12m,
            "tax_filing_date": b.tax_filing_date, "debts": debts,
            "representation": {"at": iso_z(rep.at), "version": rep.version} if rep else None,
            "recent_edits": edits, "passport_history": hist, "cic": cic, "cic_request": req, "sim": {}}


def cic_out(r) -> dict:
    return {"id": r.id, "source": r.source, "report_date": r.report_date.isoformat() if r.report_date else None,
            "cic_score": r.cic_score, "score_band": r.score_band, "debt_group": r.debt_group, "total_outstanding": r.total_outstanding,
            "lenders_count": r.lenders_count, "monthly_debt_service": r.monthly_debt_service, "has_bad_debt_5y": bool(r.has_bad_debt_5y),
            "card_overdue": bool(r.card_overdue), "file_sha256": r.file_sha256, "parsed_ok": bool(r.parsed_ok), "verified": bool(r.verified),
            "request_status": r.request_status, "consent_version": r.consent_version, "consent_at": iso_z(r.consent_at),
            "created_at": iso_z(r.created_at)}


def cic_ctx(db, bid):
    """Báo cáo CIC đủ số liệu mới nhất (theo ngày báo cáo) và yêu cầu tra cứu hỗ trợ mới nhất."""
    rs = db.query(CicReport).filter_by(business_id=bid).order_by(CicReport.id.desc()).all()
    done = [r for r in rs if r.debt_group is not None and r.report_date is not None]
    best = max(done, key=lambda r: (r.report_date, r.id)) if done else None
    req = next((r for r in rs if r.source == "assisted"), None)
    return (cic_out(best) if best else None), ({"id": req.id, "status": req.request_status} if req else None)


def build(db, bid, c, lang="vi") -> dict:
    rows_all, today = c
    return cached_core(rows_all, today, load_ctx(db, bid, today), lang)


# ---- Bộ nhớ đệm kết quả chấm điểm theo NỘI DUNG dữ liệu (tự vô hiệu khi giao dịch/hồ sơ/CIC/nợ thay đổi).
# build_core() là hàm thuần nên kết quả chỉ phụ thuộc (rows, today, ctx, lang): khóa = sha1 của các đầu vào đó.
# Không cần hủy thủ công khi ghi: mọi thay đổi dữ liệu làm khóa khác đi. Mỗi tiến trình serverless giữ tối đa _MAX mục.
_CACHE: "dict[str, object]" = {}
_MAX = 128


def fingerprint(rows_all, today, ctx, lang, tag="core") -> str:
    h = hashlib.sha1(f"{tag}|{lang}|{today}|{os.getenv('DEMO_MODE')}|{len(rows_all)}".encode())
    h.update(repr(rows_all).encode())
    # passport_history chỉ ảnh hưởng IG22 qua (đủ 3 lần?, số lần đổi hạng): rút gọn để phát hành lại không làm trượt bộ đệm
    hist = ctx.get("passport_history") or []
    hk = (len(hist) >= 3, sum(1 for a, b in zip(hist, hist[1:]) if a != b))
    h.update(repr((hk, sorted((k, v) for k, v in ctx.items() if k not in ("sim", "passport_history")))).encode())
    h.update(repr(ctx.get("sim")).encode())
    return h.hexdigest()


def memo(key: str, fn):
    """Trả bản sao sâu (nơi gọi như issue() sửa payload tại chỗ)."""
    import copy
    if key not in _CACHE:
        if len(_CACHE) >= _MAX:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[key] = fn()
    return copy.deepcopy(_CACHE[key])


def cached_core(rows_all, today, ctx, lang="vi") -> dict:
    return memo(fingerprint(rows_all, today, ctx, lang), lambda: build_core(rows_all, today, ctx, lang))


def cached_core_and_suggest(rows_all, today, ctx, lang="vi"):
    """(payload, suggestions) cho góc nhìn chủ hộ; bộ gợi ý chạy ~14 lần build_core nên rất đáng lưu đệm."""
    from .suggest import suggest

    def run():
        p = cached_core(rows_all, today, ctx, lang)
        return p, suggest(rows_all, today, ctx, p, lang)
    return memo(fingerprint(rows_all, today, ctx, lang, "core+sg"), run)


def _months(keys_all, rows):
    return {r.date.strftime("%Y-%m") for r in rows} & set(keys_all)


def build_core(rows_all, today: date, ctx: dict, lang="vi") -> dict:
    """Hàm thuần: tính toàn bộ nội dung hộ chiếu từ giao dịch + ctx."""
    lang = norm_lang(lang)
    sim = ctx.get("sim") or {}
    since = today - timedelta(days=365)
    rows = [r for r in rows_all if r.date >= since]
    integ = IG.run(rows, ctx, today, lang)
    ev = evaluate(rows, today, lang, integ, sim)
    rows, ws, tiers = ev.pop("_rows"), ev.pop("_weights"), ev.pop("_tiers")
    matched = ev.pop("_matched")
    has_ext, last_date = ev.pop("_has_external"), ev.pop("_last_date")
    excluded = integ["excluded"]
    E = ev["score"]

    # Doanh thu "đã xác minh": amt × (0,5 + 0,5·w), dòng bị loại = 0
    weighted = []
    for i, (r, w) in enumerate(zip(rows, ws)):
        if A.is_revenue(r):
            weighted.append(r._replace(amount=0 if i in excluded else round(r.amount * w_eff(w))))
        else:
            weighted.append(r)
    raw_ms = A.monthly_rows(rows, today)
    w_ms = A.monthly_rows(weighted, today)
    keys = [m["month"] for m in raw_ms]
    months_set = _months(keys, rows)
    months_of_data = len(months_set)
    if sim.get("months"):
        months_of_data = max(months_of_data, sim["months"])
    gap_months = [k for k in keys[:-1] if k not in months_set and k >= min(months_set, default=keys[-1])]
    rev = A.rev12_rows(rows, today)
    ver12 = A.rev12_rows(weighted, today)
    exp12 = sum(m["expense"] for m in raw_ms)
    full = raw_ms[:-1]
    avg_net = round(sum(m["income"] - m["expense"] for m in full) / len(full))

    # ---- số liệu 6 tháng trọn vẹn gần nhất
    last6 = keys[-7:-1]
    opex, ldebt = defaultdict(int), defaultdict(int)
    for r in rows:
        k = r.date.strftime("%Y-%m")
        if k in last6 and r.direction == "out":
            (ldebt if r.category == A.LOAN_PAY else opex)[k] += r.amount
    wrev = {m["month"]: m["income"] for m in w_ms}
    Rv = statistics.median([wrev[k] for k in last6])
    NCF = statistics.median([wrev[k] - opex[k] for k in last6])
    declared_debt = sum(d.get("monthly_payment") or 0 for d in ctx.get("debts") or [])
    cic = CIC.effective(ctx, today)
    cic_svc = (cic.get("monthly_debt_service") or 0) if cic else 0
    debt_svc = max(statistics.median([ldebt[k] for k in last6]), declared_debt, cic_svc)

    # ---- P1 khả năng trả nợ
    ref_inst = instalment(2 * Rv)
    dscr_ref = NCF / (debt_svc + ref_inst) if (debt_svc + ref_inst) > 0 else 0.0
    s_dscr = 0.0 if dscr_ref < 1.0 else 50 * (dscr_ref - 1.0) / 0.25 if dscr_ref < 1.25 else min(100.0, 50 + 50 * (dscr_ref - 1.25) / 0.25)
    margin = (rev - integ["excluded_amount"] - exp12) / (rev - integ["excluded_amount"]) if rev > integ["excluded_amount"] else 0.0
    lo, hi = IG.MARGIN_BANDS.get(integ["sector"], IG.MARGIN_BANDS["other"])
    dist = max(0.0, lo - margin, margin - hi)
    s_margin = max(0.0, 100 - dist * 400) if rev else 0.0

    # ---- P2 ổn định
    vm = [wrev[k] for k in keys[:-1] if k in months_set]
    cv = statistics.pstdev(vm) / statistics.mean(vm) if len(vm) >= 3 and statistics.mean(vm) else 1.0
    s_cv = lin(cv, 0.60, 0.20)
    y6 = [wrev[k] for k in last6 if k in months_set]
    slope_pct = 0.0
    if len(y6) >= 3 and statistics.mean(y6):
        xs = list(range(len(y6)))
        mx, my = statistics.mean(xs), statistics.mean(y6)
        slope_pct = sum((x - mx) * (y - my) for x, y in zip(xs, y6)) / (sum((x - mx) ** 2 for x in xs) or 1) / my
    s_trend = lin(slope_pct, -0.10, 0.05)
    cum = peak = dd = 0
    for m in w_ms:
        cum += m["income"] - m["expense"]
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
    avg_rev_m = (ver12 / max(1, months_of_data)) if ver12 else 0
    dd_ratio = dd / avg_rev_m if avg_rev_m else 3.0
    s_dd = lin(dd_ratio, 3.0, 0.0)

    # ---- P3 lịch sử và đa dạng hóa
    s_months = 0.0 if months_of_data < 3 else min(100.0, months_of_data / 12 * 100)
    payer = defaultdict(int)
    seen90 = defaultdict(int)
    for i, r in enumerate(rows):
        if A.is_revenue(r) and i not in excluded:
            cp = IG.norm_cp(r.counterparty)
            if cp in IG.ANON:
                continue
            payer[cp] += r.amount
            if r.date > today - timedelta(days=90):
                seen90[cp] += 1
    ptot = sum(payer.values())
    top1 = max(payer.values()) / ptot if ptot else None
    if sim.get("top1_cap") and top1 is not None:
        top1 = min(top1, sim["top1_cap"])
    s_top1 = lin(top1, 0.60, 0.30) if top1 is not None else 50.0
    rep_share = sum(1 for v in seen90.values() if v >= 2) / len(seen90) if seen90 else None
    s_repeat = lin(rep_share, 0.0, 0.40) if rep_share is not None else 50.0

    # ---- P4 thuế và tuân thủ
    declared = ctx.get("declared_revenue_12m")
    tfd = ctx.get("tax_filing_date")
    has_decl = bool(declared) and (tfd is None or tfd >= today - timedelta(days=366))
    gap = abs(rev - declared) / declared if has_decl else None
    einv_rev = sum(r.amount for i, r in enumerate(rows) if A.is_revenue(r) and i not in excluded and r.source_kind in ("e_invoice", "e_invoice_verified"))
    einv_share = einv_rev / rev if rev else 0.0
    if sim.get("einv_share") is not None:
        einv_share = max(einv_share, sim["einv_share"])
    einv_required = rev >= EINV_THRESHOLD
    s_einv = min(100.0, einv_share / 0.8 * 100) if einv_required else 100.0
    if has_decl:
        s_decl = 100.0
        s_gap = 100.0 if gap <= 0.10 else 100 - 60 * (gap - 0.10) / 0.20 if gap <= 0.30 else max(0.0, 40 - 40 * (gap - 0.30) / 0.20)
    else:
        s_decl = s_gap = None

    # ---- P5 hành vi
    onb = integ["onboarding"]
    elig = [i for i, r in enumerate(rows) if i not in onb and getattr(r, "created_at", None) is not None]
    on_time = sum(1 for i in elig if (rows[i].created_at.date() - rows[i].date).days <= 7)
    timely = on_time / len(elig) if elig else None
    if sim.get("timely"):
        timely = 1.0
    s_timely = lin(timely, 0.50, 0.90) if timely is not None else 60.0
    debts = ctx.get("debts") or []
    hidden = any(s["id"] == "IG16" for s in integ["signals"])
    worst_group = max((d.get("debt_group") or 1 for d in debts), default=None)
    cic_group = cic.get("debt_group") if cic else None
    cic_bad = bool(cic and cic.get("has_bad_debt_5y"))
    cic_clean = cic is not None and cic_group == 1 and not cic_bad
    if cic_group is not None:
        worst_group = max(worst_group or 1, cic_group)
    # CIC nhóm 1, không nợ xấu 5 năm: tín hiệu khai báo nợ và nhóm nợ được xác thực (điểm tối đa)
    s_debt_decl = 0.0 if hidden else 100.0 if (debts or cic_clean) else 50.0
    s_group = 70.0 if worst_group is None else {1: 100.0, 2: 40.0}.get(worst_group, 0.0)
    if cic_bad:
        s_group = 0.0
    monthly_opex = statistics.mean([opex[k] for k in last6]) if last6 else 0
    cash = ctx.get("cash_balance")
    buf = cash / monthly_opex if cash is not None and monthly_opex else None
    if sim.get("buffer") is not None:
        buf = max(buf or 0, sim["buffer"])
    s_buf = min(100.0, buf * 100) if buf is not None else 30.0

    sig = {
        "capacity": {"dscr": (s_dscr, round(dscr_ref, 2)), "margin": (s_margin, round(margin * 100, 1))},
        "stability": {"cv": (s_cv, round(cv * 100, 1)), "trend": (s_trend, round(slope_pct * 100, 1)), "drawdown": (s_dd, round(dd_ratio, 2))},
        "history": {"months": (s_months, months_of_data), "top1": (s_top1, round(top1 * 100, 1) if top1 is not None else None),
                    "repeat": (s_repeat, round(rep_share * 100, 1) if rep_share is not None else None)},
        "tax": ({"declared": (s_decl, True), "gap": (s_gap, round(gap * 100, 1)), "einvoice": (s_einv, round(einv_share * 100, 1))}
                if has_decl else {"declared": (0.0, False), "gap": (None, None), "einvoice": (s_einv, round(einv_share * 100, 1))}),
        "conduct": {"timeliness": (s_timely, round(timely * 100, 1) if timely is not None else None),
                    "debt_declared": (s_debt_decl, bool(debts)), "debt_group": (s_group, worst_group),
                    "buffer": (s_buf, round(buf, 2) if buf is not None else None)},
    }
    pscore = {}
    for k, sub in sig.items():
        if k == "tax" and not has_decl:
            pscore[k] = 30.0  # chưa có tờ khai: trung tính thấp, không phải 0
        else:
            pscore[k] = sum(SUB_W[k][s] * v[0] for s, v in sub.items())
    F = round(sum(pscore[k] * PILLAR_W[k] / 100 for k in PILLAR_W))
    S_raw = F_SHARE * F + E_SHARE * E
    I = integ["I"]
    cic_bonus = CIC.bonus(cic) if cic_clean and not integ["critical"] else 0
    S = min(100, round(S_raw * (0.6 + 0.4 * I)) + cic_bonus)

    # ---- hạng, giới hạn, điều kiện loại trực tiếp
    caps = []
    ab = ev["ab_share"]
    ab_rev = ab  # tỷ trọng doanh thu A+B
    highs = integ["high_count"]
    status, status_reasons = "ok", []
    if months_of_data < 3:
        grade = "E"
        caps.append("no_data")
        status = "building"
    else:
        grade = grade_of_score(S)

        def cap(key, g):
            nonlocal grade
            grade = _cap(grade, g)
            caps.append(key)
        if months_of_data < 6:
            cap("few_months", "C")
        elif months_of_data < 12:
            cap("under_12m", "B")
        if E < 40:
            cap("insufficient_evidence", "D")
        elif E < 60:
            cap("evidence_low", "C")
        elif E < 80:
            cap("evidence_medium", "B")
        if not has_ext:
            cap("no_external", "C")
        elif ab_rev < 0.30:
            cap("low_external", "C")
        elif ab_rev < 0.50:
            cap("mid_external", "B")
        if gap is not None and gap > 0.50:
            cap("tax_mismatch", "C")
        if highs >= 2:
            cap("integrity_review", "C")
            status = "under_review"
        elif highs == 1:
            cap("integrity_high", "B")
        if cic is not None and cic_group == 2:
            cap("cic_group2", "B")
        ab_need = CIC.A_GATE_AB_RELIEF if (cic_clean and cic.get("verified")) else 0.70
        if grade == "A" and not (S >= 80 and months_of_data >= 12 and ab_rev >= ab_need and highs == 0):
            cap("a_gate", "B")
        if months_of_data < 6:
            status = "building" if status == "ok" else status
    if integ["critical"] or (worst_group or 0) >= 3 or cic_bad:
        grade = "D" if "no_data" not in caps else "E"
        caps.append("knockout")
        status = "blocked"
        if integ["critical"]:
            status_reasons += [s["id"] for s in integ["signals"] if s["severity"] == "critical"]
        if (worst_group or 0) >= 3:
            status_reasons.append("debt_group")
        if cic is not None and ((cic_group or 0) >= 3 or cic_bad):
            status_reasons.append("cic_verified" if cic.get("verified") else "cic_self_reported")
            if cic_bad:
                status_reasons.append("cic_bad_debt_5y")
    if not ctx.get("representation") and status != "blocked":
        status_reasons.append("representation_required")
        if status == "ok":
            status = "draft"
    shareable = status not in ("blocked", "draft") and bool(ctx.get("representation"))

    # ---- hạn mức v3
    H = haircut(E)
    gf = GRADE_FACTOR[grade]
    Pmax = max(0.0, min(NCF / MIN_DSCR, 0.5 * NCF) - debt_svc)
    L_rev, L_ann, L_dscr, L_first = 3 * Rv, 0.30 * ver12, annuity(Pmax), 0.15 * ver12
    base = min(L_rev, L_ann, L_dscr, L_first)
    imult = 0.6 + 0.4 * I
    limit = 0
    if grade != "E" and E >= 40 and status not in ("blocked", "under_review"):
        limit = int(base * H * gf * imult // 1_000_000 * 1_000_000)
        limit = max(0, min(limit, LIMIT_CAP))
    binding = min((("l_rev", L_rev), ("l_ann", L_ann), ("l_dscr", L_dscr), ("l_first", L_first)), key=lambda x: x[1])[0]
    pay = instalment(limit) + debt_svc if limit else 0
    dscr = round(NCF / pay, 2) if pay else None

    # ---- mã lý do
    neg, posc = defaultdict(float), defaultdict(float)
    for pk, sub in sig.items():
        if pk == "tax" and not has_decl:
            neg["R09"] += (100 - 30) * PILLAR_W[pk] / 100 * F_SHARE
            continue
        for sk, (sc, _v) in sub.items():
            if sc is None:
                continue
            code_n, code_p = SIGNAL_CODE[(pk, sk)]
            w = SUB_W[pk][sk] * PILLAR_W[pk] / 100
            neg[code_n] += (100 - sc) * w * F_SHARE
            if code_p and sc >= 80:
                posc[code_p] += sc * w * F_SHARE
    comp = ev["components"]
    ev_sc = {"R": comp["R"] * 100, "C": min(1, comp["C"] / 0.8) * 100, "X": comp["X"] * 100, "T": comp["T"] * 100}
    for k, sc in ev_sc.items():
        code_n, code_p = SIGNAL_CODE[("evidence", k)]
        neg[code_n] += (100 - sc) * E_W[k] * E_SHARE
        if code_p and sc >= 70:
            posc[code_p] += sc * E_W[k] * E_SHARE
    if I < 1:
        neg["R05"] += S_raw * 0.4 * (1 - I)
    if months_of_data < 12:
        neg["R02"] += 0  # đã tính qua tín hiệu số tháng
    if cic_bonus:
        posc["P06"] += cic_bonus
    neg_list = sorted(((c, p) for c, p in neg.items() if p >= 0.5), key=lambda x: -x[1])[:4]
    pos_list = sorted(posc.items(), key=lambda x: -x[1])[:3]
    reason_codes = ([{"code": c, "polarity": "negative", "points": round(p, 1), "text": t(lang, f"rc.{c}")} for c, p in neg_list]
                    + [{"code": c, "polarity": "positive", "points": round(p, 1), "text": t(lang, f"rc.{c}")} for c, p in pos_list])

    # ---- lý do dạng chữ (tương thích ngược)
    reasons = []
    if "no_data" in caps:
        reasons.append(t(lang, "insufficient_data"))
    elif E < 40:
        reasons.append(t(lang, "insufficient_evidence"))
    if status == "blocked":
        reasons.append(t(lang, "status.blocked"))
    elif status == "under_review":
        reasons.append(t(lang, "status.under_review"))
    reasons += [f"{rc['code']}: {rc['text']}" for rc in reason_codes if rc["polarity"] == "negative"]
    caps_txt = [t(lang, f"cap.{k}") for k in caps]
    reasons += caps_txt
    if months_of_data >= 3 and Pmax <= 0:
        reasons.append(t(lang, "r.no_capacity"))
    if dscr is not None and dscr < MIN_DSCR:
        reasons.append(t(lang, "dscr_warn"))
    ev["caps_applied"] = caps_txt
    ev["cap_keys"] = caps

    # ---- chỉ số chính (giữ khóa cũ)
    inc = [m["income"] for m in full]
    daily_exp = exp12 / 365 if exp12 else 0
    cash = ctx.get("cash_balance")
    metrics = {
        "months_of_data": len(months_set), "revenue_12m": rev, "revenue_12m_weighted": ver12, "verified_revenue_12m": ver12,
        "excluded_revenue": integ["excluded_amount"], "expense_12m": exp12, "net_12m": rev - exp12,
        "avg_monthly_revenue": round(rev / 12), "median_monthly_revenue": round(statistics.median(inc)) if inc else 0,
        "avg_monthly_net": avg_net, "margin_pct": round((rev - exp12) / rev * 100, 1) if rev else 0.0,
        "revenue_cv_pct": round(cv * 100, 1), "trend_pct_per_month": round(slope_pct * 100, 1),
        "growth_3m_pct": round((sum(inc[-3:]) - sum(inc[-6:-3])) / sum(inc[-6:-3]) * 100, 1) if sum(inc[-6:-3]) else 0.0,
        "anomaly_pct": round(sum(1 for r in rows if r.is_anomaly) / len(rows) * 100, 2) if rows else 0.0,
        "cash_buffer_days": round(cash / daily_exp) if cash is not None and daily_exp else None,
        "cash_buffer_months": round(buf, 2) if buf is not None else None,
        "max_monthly_drawdown": round(dd) if rows else None, "dscr_reference": round(dscr_ref, 2),
        "dscr_at_limit": dscr, "last_data_date": last_date.isoformat() if last_date else None,
        "top1_payer_pct": round(top1 * 100, 1) if top1 is not None else None,
        "repeat_payer_pct": round(rep_share * 100, 1) if rep_share is not None else None,
        "late_entry_pct": round((1 - timely) * 100, 1) if timely is not None else None,
        "einvoice_share_pct": round(einv_share * 100, 1), "ab_share_pct": round(ab * 100, 1),
        "integrity_I": I, "existing_debt_service": round(debt_svc), "cic_debt_service": cic_svc,
    }
    pillars = []
    for k in PILLAR_W:
        sub = sig[k]
        pillars.append({"key": k, "name": t(lang, f"p3.{k}"), "score": round(pscore[k]), "max": 100, "weight_pct": PILLAR_W[k],
                        "reason": t(lang, f"p3r.{k}", **_pillar_kw(k, sub, has_decl, lang)),
                        "signals": [{"key": s, "score": None if v[0] is None else round(v[0]), "value": v[1], "weight": SUB_W[k][s],
                                     "label": t(lang, f"sig.{s}")} for s, v in sub.items()]})
    pillars.append({"key": "evidence", "name": t(lang, "p.evidence"), "score": E, "max": 100, "weight_pct": round(E_SHARE * 100),
                    "reason": t(lang, "r.evidence", e=E, lvl=ev["level_label"], cov=ev["coverage_pct"],
                                rec=round((ev["reconciled_ratio"] or 0) * 100, 1)),
                    "signals": [{"key": k, "score": round(v), "value": comp[k], "weight": round(E_W[k], 3), "label": t(lang, f"sig.E{k}")}
                                for k, v in ev_sc.items()]})

    # ---- phụ lục: cơ cấu hạng theo tháng, đối chiếu theo tháng, đối tác lớn
    tier_m = {k: {"A": 0, "B": 0, "C": 0, "D": 0} for k in keys}
    rec_m = {k: [0, 0, 0] for k in keys}  # ledger, bank credits (A/B), matched (A/B + C/D khớp)
    cust, supp = defaultdict(int), defaultdict(int)
    for i, r in enumerate(rows):
        k = r.date.strftime("%Y-%m")
        if A.is_revenue(r):
            if i in excluded:
                continue
            if k in tier_m:
                tier_m[k][tiers[i][0]] += r.amount
                rec_m[k][0] += r.amount
                if tiers[i] in EXTERNAL:
                    rec_m[k][1] += r.amount
                if tiers[i] in EXTERNAL or i in matched:
                    rec_m[k][2] += r.amount
            cust[r.counterparty or "-"] += r.amount
        elif r.direction == "out":
            supp[r.counterparty or "-"] += r.amount
    decl_m = round(declared / 12) if has_decl else None
    recon = []
    for k in keys:
        led, bkc, mt = rec_m[k]
        if not led:
            continue
        um = led - mt
        ush = um / led
        recon.append({"month": k, "ledger_revenue": led, "bank_credits": bkc, "matched_pct": round(mt / led * 100, 1),
                      "unmatched_amount": um, "tax_declared": decl_m,
                      "variance_pct": round((led - bkc) / led * 100, 1),
                      "status": "red" if ush > 0.60 else "amber" if ush > 0.40 else "green"})

    def top(d, tot):
        return [{"name": n, "amount": v, "share_pct": round(v / (tot or 1) * 100, 1)}
                for n, v in sorted(d.items(), key=lambda kv: -kv[1])[:10]]

    ext_dates = [r.date for r, tr in zip(rows, tiers) if tr in EXTERNAL]
    cutoff = max(ext_dates) if ext_dates else None
    fresh_days = (today - cutoff).days if cutoff else None
    onb_dates = [rows[i].created_at.date() for i in integ["onboarding"]]
    pd = {"grade": grade, "band": PD_BANDS[grade], "indicative_pd_pct": PD_BANDS[grade], "calibrated": False,
          "label": t(lang, "pd.label"), "note": t(lang, "pd.label"),
          "table": [{"grade": g, "s_range": rg, "grade_factor": GRADE_FACTOR[g], "band": PD_BANDS[g]}
                    for g, rg in (("A", ">=80"), ("B", "65-79"), ("C", "50-64"), ("D", "35-49"), ("E", "<35"))]}
    limitations = [t(lang, f"lim.{i}") for i in range(1, 6)]
    integrity = {"status": integ["status"], "I": I, "signals": integ["signals"],
                 "flags": [{"id": s["id"], "severity": s["severity"], "text": s["text_bank"]} for s in integ["signals"]],
                 "checks": integ["checks"], "excluded_count": len(excluded), "excluded_amount": integ["excluded_amount"],
                 "high_count": highs, "critical": integ["critical"], "label": t(lang, f"ig.status.{integ['status']}")}
    completeness = round(len(months_set) / 12 * 100, 1)
    assurance = {
        "scope": t(lang, "assurance.scope"), "completeness_pct": completeness,
        "period_from": rows[0].date.isoformat() if rows else None, "period_to": last_date.isoformat() if last_date else None,
        "cutoff": cutoff.isoformat() if cutoff else None, "freshness_days": fresh_days,
        "stale": fresh_days is None or fresh_days > STALE_DAYS, "gap_months": gap_months,
        "onboarding_batch_date": min(onb_dates).isoformat() if onb_dates else None,
        "reconciliation": {"external_confirmed_pct": round(ab * 100, 1), "matched_pct": round((ev["reconciled_ratio"] or 0) * 100, 1),
                           "months": recon},
        "model_version": METHODOLOGY_VERSION, "params_hash": PARAMS_HASH, "limitations": limitations,
        "representation": ctx.get("representation"),
    }
    sector = integ["sector"]
    cic_block = CIC.view(ctx, today, lang)
    cic_block["bonus_points"] = cic_bonus
    cic_block["badge"] = cic_block["badge"] and "knockout" not in caps
    cic_block["verified_signals"] = ["debt_declared", "debt_group"] if cic_clean and cic.get("verified") and not hidden else []
    return {
        "business": {"name": ctx.get("name", ""), "tax_code": ctx.get("tax_code", ""), "mst_verified": False,
                     "mst_note": t(lang, "id.mst_pending"), "industry": t(lang, f"industry.{ctx.get('industry_group') or 4}"),
                     "industry_group": ctx.get("industry_group"), "sector": sector, "sector_label": t(lang, f"sector.{sector}"),
                     "owner_masked": mask_name(ctx.get("owner_name", ""))},
        "lang": lang, "score": S, "score_raw": round(S_raw, 1), "financial_score": F, "evidence_score": E, "integrity_I": I,
        "grade": grade, "grade_label": t(lang, f"grade.{grade}") if grade != "E" or "no_data" in caps else t(lang, "grade.E"),
        "status": status, "status_label": t(lang, f"status.{status}"), "status_reasons": status_reasons, "shareable": shareable,
        "revenue_12m": rev, "avg_monthly_net": avg_net, "reasons": reasons, "reason_codes": reason_codes,
        "suggested_limit": limit, "simplified_appraisal": 0 < limit <= SIMPLIFIED_APPRAISAL,
        "simplified_appraisal_label": t(lang, "limit.simplified") if 0 < limit <= SIMPLIFIED_APPRAISAL else None,
        "evidence": ev, "metrics": metrics, "pillars": pillars, "integrity": integrity, "pd_band": pd, "assurance": assurance, "cic": cic_block,
        "period": {"period_start": assurance["period_from"], "period_end": assurance["period_to"], "data_cut_off": assurance["cutoff"],
                   "freshness_days": fresh_days, "stale": assurance["stale"], "completeness_pct": completeness,
                   "gap_months": gap_months, "onboarding_batch_date": assurance["onboarding_batch_date"]},
        "monthly": [{"month": m["month"], "income": m["income"], "expense": m["expense"], "net": m["income"] - m["expense"]} for m in raw_ms],
        "limit_calc": {"rv": round(Rv), "ncf": round(NCF), "existing_debt_service": round(debt_svc), "pmax": round(Pmax),
                       "l_rev": round(L_rev), "l_ann": round(L_ann), "l_dscr": round(L_dscr), "l_first": round(L_first),
                       "cic_debt_service": cic_svc, "binding": binding, "haircut": H, "grade_factor": gf, "integrity_multiplier": round(imult, 3),
                       "dscr": dscr, "min_dscr": MIN_DSCR, "tenor": TENOR, "rate": RATE_PCT, "cap": LIMIT_CAP, "limit": limit,
                       "verified_revenue_12m": ver12},
        "appendix": {"tier_monthly": [{"month": k, **v} for k, v in tier_m.items()],
                     "top_customers": top(cust, rev), "top_suppliers": top(supp, exp12 or 1)},
        "governance": {"model_version": METHODOLOGY_VERSION, "params_hash": PARAMS_HASH, "changelog": "docs/METHODOLOGY.md#14-limitations-and-change-log",
                       "validation": t(lang, "gov.validation"), "no_retroactive": t(lang, "gov.no_retro")},
        "methodology_version": METHODOLOGY_VERSION, "model_version": METHODOLOGY_VERSION, "params_hash": PARAMS_HASH,
    }


def _pillar_kw(k, sub, has_decl, lang):
    from ..i18n import num
    v = {s: x[1] for s, x in sub.items()}
    na = t(lang, "na")
    f = lambda x: na if x is None else num(x, lang) if isinstance(x, float) else str(x)  # noqa: E731
    if k == "capacity":
        return {"dscr": f(v["dscr"]), "m": f(v["margin"])}
    if k == "stability":
        return {"cv": f(v["cv"]), "tr": f(v["trend"])}
    if k == "history":
        return {"n": f(v["months"]), "top": f(v["top1"]), "rep": f(v["repeat"])}
    if k == "tax":
        return {"st": t(lang, "tax.on_file" if has_decl else "tax.missing"), "gap": f(v["gap"]), "einv": f(v["einvoice"])}
    return {"late": f(None if v["timeliness"] is None else round(100 - v["timeliness"], 1)),
            "debt": t(lang, "debt.declared" if v["debt_declared"] else "debt.none"), "buf": f(v["buffer"])}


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


OWNER_ONLY = ("document", "consent", "suggestions", "verification")


def canonical(payload: dict) -> str:
    body = {k: v for k, v in payload.items() if k not in OWNER_ONLY}
    return json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def base_url(request) -> str:
    env = (os.getenv("PUBLIC_BASE_URL") or "").rstrip("/")
    if env:
        return env
    # Trên Vercel không tin header Host do client gửi: dùng tên miền production do Vercel cấp
    prod = os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL")
    if prod:
        return "https://" + prod.strip().removeprefix("https://").rstrip("/")
    return str(request.base_url).rstrip("/")


def issue(db, bid, payload: dict, request, actor_id=None, action=None) -> dict:
    """Gắn khối document (id, hạn, sha256, verify_url) và khối verification (phiên bản trước/sau).
    Dùng lại tài liệu còn hạn nếu nội dung không đổi; mỗi lần phát hành mới ghi prev_id để ngân hàng thấy mọi lần tạo lại."""
    payload.pop("suggestions", None)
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
        prev = (db.query(PassportDocument).filter(PassportDocument.business_id == bid)
                .order_by(PassportDocument.issued_at.desc()).first())
        doc = PassportDocument(id=f"TL-{now.year}-{secrets.token_hex(8).upper()}", business_id=bid, lang=payload.get("lang", "vi"),
                               payload_json=body, sha256=sha, issued_at=now.replace(microsecond=0),
                               valid_until=(now + timedelta(days=VALID_DAYS)).replace(microsecond=0),
                               model_version=METHODOLOGY_VERSION, params_hash=PARAMS_HASH, prev_id=prev.id if prev else None)
        db.add(doc)
        db.add(AuditLog(actor_user_id=actor_id, business_id=bid, action="passport.issue", detail=f"Phát hành hộ chiếu {doc.id}"))
    if action:
        db.add(AuditLog(actor_user_id=actor_id, business_id=bid, action=action, detail=f"Xuất PDF hộ chiếu {doc.id} ({payload.get('lang')})"))
    db.commit()
    nxt = db.query(PassportDocument.id).filter(PassportDocument.prev_id == doc.id).first()
    prevs = (db.query(PassportDocument).filter(PassportDocument.business_id == bid, PassportDocument.id != doc.id)
             .order_by(PassportDocument.issued_at.desc()).limit(10).all())
    payload["document"] = {"id": doc.id, "issued_at": iso_z(doc.issued_at), "valid_until": iso_z(doc.valid_until),
                           "sha256": doc.sha256, "verify_url": f"{base_url(request)}/verify/{doc.id}",
                           "model_version": doc.model_version or METHODOLOGY_VERSION, "params_hash": doc.params_hash or PARAMS_HASH,
                           "prev_id": doc.prev_id}
    payload["verification"] = {"superseded_by": nxt[0] if nxt else None,
                               "previous_versions": [{"id": d.id, "issued_at": iso_z(d.issued_at), "sha256": d.sha256,
                                                      "grade": _grade_of(d), "revoked": bool(d.revoked)} for d in prevs]}
    return payload


def _grade_of(d):
    try:
        return json.loads(d.payload_json).get("grade")
    except ValueError:
        return None


def verify(db, doc_id: str) -> dict | None:
    """Trả về tối thiểu: hợp lệ, thu hồi, hết hạn, sha256, hạng, phiên bản mô hình, tên đã che."""
    doc = db.get(PassportDocument, doc_id)
    if not doc:
        return None
    ok = hashlib.sha256(doc.payload_json.encode()).hexdigest() == doc.sha256
    try:
        p = json.loads(doc.payload_json)
    except ValueError:
        p, ok = {}, False
    expired = doc.valid_until <= now_utc()
    valid = ok and not doc.revoked and not expired
    return {"valid": valid, "id": doc.id, "business_name_masked": mask_name(p.get("business", {}).get("name", "")),
            "issued_at": iso_z(doc.issued_at), "valid_until": iso_z(doc.valid_until), "sha256": doc.sha256,
            "grade": p.get("grade"), "revoked": bool(doc.revoked), "expired": expired,
            "model_version": doc.model_version or p.get("methodology_version")}

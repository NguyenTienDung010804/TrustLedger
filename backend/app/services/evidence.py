"""Chấm điểm bằng chứng (Evidence score E) theo nguyên tắc độ tin cậy ISA/VSA 500 A31.

Thuần Python, không phụ thuộc nặng. Xem API.md mục "Phương pháp chấm điểm bằng chứng".
"""
import statistics
from collections import defaultdict
from datetime import date, timedelta
from ..i18n import t, T as _T

METHODOLOGY_VERSION = "TL-EVID-1.0"

# source_kind -> (hạng, trọng số cơ sở w)
EVIDENCE_TIERS: dict[str, tuple[str, float]] = {
    "bank_api": ("A", 1.00),
    "e_invoice_verified": ("A", 1.00),
    "tax_filing": ("A", 0.90),
    "bank": ("B", 0.80),
    "pos_platform": ("B", 0.75),
    "e_invoice": ("C", 0.70),
    "file": ("C", 0.50),
    "photo": ("D", 0.30),
    "manual": ("D", 0.20),
}
EVIDENCE_WEIGHTS: dict[str, float] = {k: w for k, (_, w) in EVIDENCE_TIERS.items()}
DEFAULT_TIER = ("D", 0.20)
MATCHED_WEIGHT = 0.90
EXTERNAL = ("A", "B")


def tier_of(tx, *, edited: bool = False, ocr_conf: float | None = None, matched: bool = False) -> tuple[str, float]:
    """(hạng, trọng số hiệu lực) của 1 giao dịch. Dữ liệu cũ không có hạng -> theo source_kind."""
    kind = getattr(tx, "source_kind", None) or "manual"
    tier, w = EVIDENCE_TIERS.get(kind, DEFAULT_TIER)
    if edited:
        w *= 0.8
    if ocr_conf is not None and ocr_conf < 0.7:
        w *= 0.7
    if matched:
        w = max(w, MATCHED_WEIGHT)
    return tier, max(0.1, min(1.0, w))


def w_eff(w: float) -> float:
    """Doanh thu chưa xác minh bị chiết khấu, không bị loại bỏ."""
    return 0.5 + 0.5 * w


def level_of(e: int) -> str:
    return "high" if e >= 80 else "medium" if e >= 60 else "low" if e >= 40 else "insufficient"


def grade_of_score(s: float) -> str:
    return "A" if s >= 80 else "B" if s >= 65 else "C" if s >= 50 else "D" if s >= 35 else "E"


def _is_rev(r):
    return r.direction == "in" and r.category != "Vốn vay"


def reconcile(rows) -> set[int]:
    """Chỉ số các giao dịch khớp với giao dịch cùng chiều ở nguồn khác: số tiền ±max(1%, 5.000đ), ngày ±3.
    Sắp theo số tiền + cửa sổ trượt: O(n log n + n·k)."""
    idx = sorted(range(len(rows)), key=lambda i: rows[i].amount)
    matched: set[int] = set()
    n = len(idx)
    for a in range(n):
        i = idx[a]
        ri = rows[i]
        tol = max(ri.amount * 0.01, 5000)
        b = a + 1
        while b < n and rows[idx[b]].amount - ri.amount <= tol:
            j = idx[b]
            rj = rows[j]
            if (rj.source_kind != ri.source_kind and rj.direction == ri.direction
                    and abs((rj.date - ri.date).days) <= 3):
                matched.add(i)
                matched.add(j)
            b += 1
    return matched


def evaluate(rows, today: date, lang: str = "vi") -> dict:
    """rows: giao dịch (namedtuple Row) trong ~13 tháng; chỉ dùng cửa sổ 12 tháng."""
    since = today - timedelta(days=365)
    rows = [r for r in rows if r.date >= since]
    matched = reconcile(rows)
    weights, tiers = [], []
    for i, r in enumerate(rows):
        tr, w = tier_of(r, matched=i in matched)
        tiers.append(tr)
        weights.append(w)

    ins = [i for i, r in enumerate(rows) if _is_rev(r)]
    outs = [i for i, r in enumerate(rows) if r.direction == "out"]
    tot_in = sum(rows[i].amount for i in ins)
    tot_out = sum(rows[i].amount for i in outs)
    r_in = sum(rows[i].amount * weights[i] for i in ins) / tot_in if tot_in else 0.0
    r_out = sum(rows[i].amount * weights[i] for i in outs) / tot_out if tot_out else 0.0
    R = 0.7 * r_in + 0.3 * r_out

    ext_in = sum(rows[i].amount for i in ins if tiers[i] in EXTERNAL)
    C = ext_in / tot_in if tot_in else 0.0

    # Đối chiếu chéo: doanh thu từ tệp/ảnh/hóa đơn có khớp với nguồn khác không
    matchable = [i for i in ins if tiers[i] not in EXTERNAL]
    m_amt = sum(rows[i].amount for i in matchable)
    X = sum(rows[i].amount for i in matchable if i in matched) / m_amt if m_amt else 0.5
    rec_ratio = X if m_amt else None
    led, bk = defaultdict(int), defaultdict(int)
    for i in ins:
        k = rows[i].date.strftime("%Y-%m")
        led[k] += rows[i].amount
        if tiers[i] in EXTERNAL:
            bk[k] += rows[i].amount
    gaps = [(led[k] - 1.3 * bk[k]) / led[k] for k in led if bk[k] > 0 and led[k] > 1.3 * bk[k]]
    flags = []
    if gaps:
        X = max(0.0, X - max(gaps))
        flags.append({"key": "unexplained_gap", "text": t(lang, "flag.unexplained_gap", n=len(gaps))})

    # Tính liên tục & độ mới của nguồn bên ngoài
    ext_dates = [r.date for r, tr in zip(rows, tiers) if tr in EXTERNAL]
    ext_months = {d.strftime("%Y-%m") for d in ext_dates}
    if ext_dates:
        age = (today - max(ext_dates)).days
        fresh = 1.0 if age <= 35 else max(0.0, 1 - (age - 35) / 85)
    else:
        fresh = 0.0
    T_ = 0.5 * min(1, len(ext_months) / 12) + 0.5 * fresh

    # Phạt bất thường
    P = 0
    rev_rows = [rows[i] for i in ins]
    round_amt = sum(r.amount for r in rev_rows if r.amount >= 5_000_000 and r.amount % 1_000_000 == 0)
    if tot_in and round_amt / tot_in > 0.3:
        P += 5
        flags.append({"key": "round_numbers", "text": t(lang, "flag.round_numbers", pct=round(round_amt / tot_in * 100))})
    daily_in, daily_out = defaultdict(int), defaultdict(int)
    for r in rev_rows:
        daily_in[r.date] += r.amount
    for i in outs:
        daily_out[rows[i].date] += rows[i].amount
    if len(daily_in) >= 10:
        med = statistics.median(daily_in.values())
        for d, v in daily_in.items():
            if (d + timedelta(days=3)).month != d.month and v > 3 * med:
                if sum(daily_out.get(d + timedelta(days=k), 0) for k in range(0, 4)) >= 0.5 * v:
                    P += 5
                    flags.append({"key": "window_dressing", "text": t(lang, "flag.window_dressing")})
                    break
    seen, dups = defaultdict(int), 0
    for r in rows:
        if r.amount >= 1_000_000:
            k = (r.date, r.amount, r.direction, r.source_kind)
            seen[k] += 1
            if seen[k] > 1:
                dups += 1
    if dups >= max(3, len(rows) // 100):
        P += 5
        flags.append({"key": "duplicates", "text": t(lang, "flag.duplicates", n=dups)})
    P = min(P, 20)

    pos = 0.35 * R + 0.25 * min(1, C / 0.8) + 0.20 * X + 0.10 * T_
    E = int(max(0, min(100, round(100 * pos / 0.90) - P))) if rows else 0
    lvl = level_of(E)

    # Cơ cấu theo nguồn/hạng
    tot_abs = (tot_in + tot_out) or 1
    by_kind = defaultdict(lambda: [0, 0, 0, 0.0])  # count, amount, matched amount, Σ amt·w
    tier_amt = defaultdict(int)
    for i, r in enumerate(rows):
        if r.direction == "in" and not _is_rev(r):
            continue
        k = by_kind[r.source_kind or "manual"]
        k[0] += 1
        k[1] += r.amount
        k[2] += r.amount if i in matched else 0
        k[3] += r.amount * weights[i]
        tier_amt[tiers[i]] += r.amount
    sources = []
    for kind, (cnt, amt, mamt, wsum) in sorted(by_kind.items(), key=lambda kv: -kv[1][1]):
        tr, base = EVIDENCE_TIERS.get(kind, DEFAULT_TIER)
        rat = t(lang, f"rat.{tr}")
        if mamt and tr not in EXTERNAL:
            rat += t(lang, "rat.matched", pct=round(mamt / amt * 100))
        lbl_key = f"src.{kind}" if f"src.{kind}" in _T["vi"] else "src.other"
        sources.append({"kind": kind, "label": t(lang, lbl_key), "tier": tr, "tier_label": t(lang, f"tier.{tr}"),
                        "weight": round(wsum / amt, 2) if amt else base, "base_weight": base,
                        "tx_count": cnt, "amount_share_pct": round(amt / tot_abs * 100, 1), "rationale": rat})
    cov = round(C * 100, 1)
    notes = [t(lang, "note.coverage", pct=cov)]
    notes.append(t(lang, "note.reconciled", pct=round(rec_ratio * 100, 1)) if rec_ratio is not None else t(lang, "note.no_matchable"))
    notes.append(t(lang, "note.discount"))
    notes.append(t(lang, "note.backdate_na"))
    notes += [f["text"] for f in flags]

    # Trọng số theo từng giao dịch để chấm điểm tài chính (doanh thu × w_eff)
    return {
        "score": E, "grade": grade_of_score(E), "level": lvl, "level_label": t(lang, f"lvl.{lvl}"),
        "coverage_pct": cov, "sources": sources, "notes": notes,
        "components": {"R": round(R, 3), "C": round(C, 3), "X": round(X, 3), "T": round(T_, 3), "P": P},
        "tier_mix": {k: round(tier_amt.get(k, 0) / tot_abs * 100, 1) for k in ("A", "B", "C", "D")},
        "external_coverage": round(C, 3), "reconciled_ratio": round(rec_ratio, 3) if rec_ratio is not None else None,
        "flags": [f["key"] for f in flags], "flag_details": [f["text"] for f in flags], "caps_applied": [],
        "_rows": rows, "_weights": weights, "_has_external": bool(ext_dates), "_last_date": max((r.date for r in rows), default=None),
    }

"""Chấm điểm bằng chứng (Evidence score E) theo nguyên tắc độ tin cậy ISA/VSA 500 A31.

Thuần Python, không phụ thuộc nặng. Xem API.md mục "Phương pháp chấm điểm bằng chứng".
"""
import statistics
from collections import defaultdict
from datetime import date, timedelta
from ..i18n import t, T as _T

METHODOLOGY_VERSION = "TL-SCORE-3.0"

# source_kind -> (hạng, trọng số cơ sở w). Thứ bậc theo ISA/VSA 500 A31 và ISA 505 (xác nhận trực tiếp).
EVIDENCE_TIERS: dict[str, tuple[str, float]] = {
    "bank_api": ("A", 1.00),             # kéo trực tiếp từ ngân hàng
    "e_invoice_verified": ("A", 0.95),   # tra cứu GDT khớp (mã, MST, số tiền)
    "tax_filing": ("B+", 0.85),          # tờ khai được cơ quan thuế chấp nhận; chỉ chứng thực tổng
    "bank": ("B", 0.80),                 # sao kê tải lên, qua kiểm tra toàn vẹn
    "pos_platform": ("B", 0.75),
    "e_invoice": ("C+", 0.70),           # XML, chưa kiểm chữ ký
    "file": ("C", 0.50),
    "photo": ("D", 0.30),
    "manual": ("D", 0.20),
}
EVIDENCE_WEIGHTS: dict[str, float] = {k: w for k, (_, w) in EVIDENCE_TIERS.items()}
DEFAULT_TIER = ("D", 0.20)
DOWNGRADED_BANK = ("B-", 0.60)
LATE_TIER = ("D-", 0.15)
LATE_DAYS = 30
THREE_WAY_BONUS = 0.10
MATCHED_WEIGHT = 0.90
EXTERNAL = ("A", "B+", "B", "B-")
TIER_KEYS = ("A", "B+", "B", "B-", "C+", "C", "D", "D-")
COVERAGE_CAP = (0.40, 50)  # độ phủ sao kê < 40% doanh thu sổ: E tối đa 50


def tier_of(tx, *, edited: bool = False, ocr_conf: float | None = None, matched: bool = False,
            late_days: int | None = None, integrity_downgrade: bool = False, three_way: bool = False) -> tuple[str, float]:
    """(hạng, trọng số hiệu lực) của 1 giao dịch."""
    kind = getattr(tx, "source_kind", None) or "manual"
    tier, w = EVIDENCE_TIERS.get(kind, DEFAULT_TIER)
    if integrity_downgrade and kind == "bank":
        tier, w = DOWNGRADED_BANK
    if edited:
        w *= 0.8
    if ocr_conf is not None and ocr_conf < 0.7:
        w *= 0.7
    if matched:
        w = max(w, MATCHED_WEIGHT)
    if late_days is not None and late_days > LATE_DAYS and not matched:
        tier, w = LATE_TIER[0], min(w, LATE_TIER[1])
    if three_way:
        w += THREE_WAY_BONUS
    return tier, max(0.05, min(1.0, w))


def w_eff(w: float) -> float:
    """Doanh thu chưa xác minh bị chiết khấu, không bị loại bỏ."""
    return 0.5 + 0.5 * w


def level_of(e: int) -> str:
    return "high" if e >= 80 else "medium" if e >= 60 else "low" if e >= 40 else "insufficient"


def grade_of_score(s: float) -> str:
    return "A" if s >= 80 else "B" if s >= 65 else "C" if s >= 50 else "D" if s >= 35 else "E"


def _is_rev(r):
    return r.direction == "in" and r.category != "Vốn vay"


def reconcile(rows, partners: dict | None = None) -> set[int]:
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
                if partners is not None:
                    partners.setdefault(i, set()).add(rj.source_kind)
                    partners.setdefault(j, set()).add(ri.source_kind)
            b += 1
    return matched


INVOICE = {"e_invoice", "e_invoice_verified"}
BANK = {"bank", "bank_api"}


def evaluate(rows, today: date, lang: str = "vi", integ: dict | None = None, sim: dict | None = None) -> dict:
    """rows: giao dịch (Row) trong ~13 tháng; chỉ dùng cửa sổ 12 tháng. integ: kết quả integrity.run trên CÙNG cửa sổ.
    E chỉ đo chất lượng bằng chứng; các phạt bất thường cũ (số tròn, làm đẹp số liệu, trùng) đã chuyển sang integrity."""
    since = today - timedelta(days=365)
    rows = [r for r in rows if r.date >= since]
    sim = sim or {}
    integ = integ or {}
    excluded = integ.get("excluded", {})
    late = integ.get("late", {})
    partners: dict = {}
    matched = reconcile(rows, partners)
    if sim.get("all_matched"):
        matched = set(range(len(rows)))
    weights, tiers = [], []
    for i, r in enumerate(rows):
        pk = partners.get(i, set())
        tw = (r.source_kind in INVOICE and bool(pk & BANK)) or (r.source_kind in BANK and bool(pk & INVOICE))
        tr, w = tier_of(r, matched=i in matched, late_days=late.get(i), three_way=tw)
        if i in excluded:
            w = 0.0
        tiers.append(tr)
        weights.append(w)

    ins = [i for i, r in enumerate(rows) if _is_rev(r) and i not in excluded]
    outs = [i for i, r in enumerate(rows) if r.direction == "out"]
    tot_in = sum(rows[i].amount for i in ins)
    tot_out = sum(rows[i].amount for i in outs)
    r_in = sum(rows[i].amount * weights[i] for i in ins) / tot_in if tot_in else 0.0
    r_out = sum(rows[i].amount * weights[i] for i in outs) / tot_out if tot_out else 0.0
    R = 0.7 * r_in + 0.3 * r_out

    ext_in = sum(rows[i].amount for i in ins if tiers[i] in EXTERNAL)
    m_cd = sum(rows[i].amount for i in ins if tiers[i] not in EXTERNAL and i in matched)
    ab_share = ext_in / tot_in if tot_in else 0.0
    C = (ext_in + 0.5 * m_cd) / tot_in if tot_in else 0.0

    # Đối chiếu chéo: doanh thu từ tệp/ảnh/hóa đơn có khớp với nguồn khác không
    matchable = [i for i in ins if tiers[i] not in EXTERNAL]
    m_amt = sum(rows[i].amount for i in matchable)
    X = sum(rows[i].amount for i in matchable if i in matched) / m_amt if m_amt else 0.5
    rec_ratio = X if m_amt else None
    unmatched_count = sum(1 for i in matchable if i not in matched)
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
    P = 0

    pos = 0.35 * R + 0.25 * min(1, C / 0.8) + 0.20 * X + 0.10 * T_
    E = int(max(0, min(100, round(100 * pos / 0.90)))) if rows else 0
    if rows and ab_share < COVERAGE_CAP[0] and E > COVERAGE_CAP[1]:
        E = COVERAGE_CAP[1]
        flags.append({"key": "coverage_cap", "text": t(lang, "flag.coverage_cap", pct=round(ab_share * 100))})
    lvl = level_of(E)

    # Cơ cấu theo nguồn/hạng
    tot_abs = (tot_in + tot_out) or 1
    by_kind = defaultdict(lambda: [0, 0, 0, 0.0])  # count, amount, matched amount, Σ amt·w
    tier_amt = defaultdict(int)
    for i, r in enumerate(rows):
        if (r.direction == "in" and not _is_rev(r)) or i in excluded:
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
    if late:
        notes.append(t(lang, "note.late", n=len(late)))
    if excluded:
        notes.append(t(lang, "note.excluded", n=len(excluded)))
    notes += [f["text"] for f in flags]

    # Trọng số theo từng giao dịch để chấm điểm tài chính (doanh thu × w_eff)
    return {
        "score": E, "grade": grade_of_score(E), "level": lvl, "level_label": t(lang, f"lvl.{lvl}"),
        "coverage_pct": cov, "sources": sources, "notes": notes,
        "components": {"R": round(R, 3), "C": round(C, 3), "X": round(X, 3), "T": round(T_, 3), "P": P},
        "tier_mix": {k: round(tier_amt.get(k, 0) / tot_abs * 100, 1) for k in TIER_KEYS},
        "tier_mix_grouped": {g: round(sum(v for k, v in tier_amt.items() if k[0] == g) / tot_abs * 100, 1) for g in "ABCD"},
        "ab_share": round(ab_share, 3), "unmatched_count": unmatched_count,
        "external_coverage": round(C, 3), "reconciled_ratio": round(rec_ratio, 3) if rec_ratio is not None else None,
        "flags": [f["key"] for f in flags], "flag_details": [f["text"] for f in flags], "caps_applied": [],
        "_rows": rows, "_weights": weights, "_tiers": tiers, "_matched": matched, "_has_external": bool(ext_dates), "_last_date": max((r.date for r in rows), default=None),
    }

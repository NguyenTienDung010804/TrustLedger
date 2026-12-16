"""Bộ kiểm tra toàn vẹn dữ liệu / chống gian lận (TL-SCORE-3.0, mục 2).

Hàm thuần: không truy cập CSDL. Đầu vào là các dòng giao dịch (analytics.Row) trong cửa sổ 12 tháng và ctx (dict)
do passport.load_ctx() nạp. Kết quả gồm danh sách tín hiệu, hệ số toàn vẹn I trong [0,1], danh sách MỌI phép kiểm tra
đã chạy (đạt / không đạt / không áp dụng) để ngân hàng thấy những gì đã được kiểm tra, và các dòng bị loại khỏi doanh thu.
"""
import re
import statistics
from collections import defaultdict
from datetime import date, timedelta
from ..i18n import t
from .classifier import norm

PENALTY = {"info": 0.0, "warn": 0.05, "high": 0.15, "critical": 1.0}
SEV_ORDER = {"info": 0, "warn": 1, "high": 2, "critical": 3}
RULES = [f"IG{i:02d}" for i in range(1, 24)]
NOT_CAPTURED = {"IG07", "IG17", "IG20", "IG21"}  # cần dữ liệu chưa thu thập (bảng Document, siêu dữ liệu sao kê, trạng thái hóa đơn)
BANKISH = {"bank", "bank_api", "pos_platform"}
EXTERNAL_KINDS = {"bank", "bank_api", "pos_platform", "e_invoice_verified", "tax_filing"}

# Khoảng biên lợi nhuận theo nhóm ngành (cấu hình được), đơn vị tỷ lệ
MARGIN_BANDS = {"fnb": (0.40, 0.70), "grocery": (0.08, 0.30), "agri": (0.08, 0.30), "fashion": (0.25, 0.60),
                "services": (0.40, 0.85), "other": (0.05, 0.85)}
RETAIL_SECTORS = {"fnb", "grocery", "agri", "fashion"}
SECTOR_OF_GROUP = {1: "grocery", 2: "services", 3: "fnb", 4: "other"}
STRUCT_THRESHOLDS = (10_000_000, 400_000_000)  # bước xác thực sinh trắc học 10tr; báo cáo giao dịch tiền mặt 400tr (TT 09/2023)
LOAN_RE = re.compile(r"\b(tra no|tra goc|goc|lai vay|vay|khoan vay|tra gop|loan|loans|installment|repayment)\b")
LENDER_RE = re.compile(r"\b(ngan hang|bank|tai chinh|finance|credit|tin dung)\b")
CP_STRIP = re.compile(r"\b(ct tnhh|cong ty|ctcp|hkd|ck|chuyen khoan|ib|mbvcb|ft\d+)\b")
ANON = {"", "khach le", "-", "khong ro", "walk in customer", "walk in", "unknown"}
INTERNAL_CATS = {"internal_transfer", "Chuyển nội bộ"}


def norm_cp(s: str) -> str:
    s = CP_STRIP.sub(" ", norm(s or ""))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", s)).strip()


def is_rev(r) -> bool:
    return r.direction == "in" and r.category != "Vốn vay"


def _lag(r) -> int | None:
    ca = getattr(r, "created_at", None)
    if ca is None:
        return None
    return (ca.date() - r.date).days


def onboarding_set(rows) -> set[int]:
    """Lô khởi tạo: lô nhập đầu tiên (import_batch_id của dòng tạo sớm nhất) hoặc mọi dòng tạo trong ngày đầu tiên.
    Nhập dữ liệu lịch sử khi mới dùng là bình thường, nên không bị tính là ghi muộn (nhưng vẫn được đánh dấu)."""
    cr = [(r.created_at, i) for i, r in enumerate(rows) if getattr(r, "created_at", None) is not None]
    if not cr:
        return set()
    first_at, fi = min(cr)
    batch = rows[fi].import_batch_id
    out = set()
    for at, i in cr:
        b = rows[i].import_batch_id
        if (batch and b == batch) or (not b and at.date() <= first_at.date() + timedelta(days=1)):
            out.add(i)
    return out


def _check(id_, lang, result, severity=None, value=None, threshold=None):
    return {"id": id_, "code": t(lang, f"ig.{id_}.code"), "name": t(lang, f"ig.{id_}.name"), "result": result,
            "passed": None if result == "n/a" else result == "pass", "severity": severity if result == "fail" else None,
            "value": value, "threshold": threshold,
            "detail": t(lang, "ig.na_not_captured") if id_ in NOT_CAPTURED else t(lang, f"ig.{id_}" if result == "fail" else "ig.pass" if result == "pass" else "ig.na_insufficient")}


def run(rows, ctx: dict, today: date, lang: str = "vi") -> dict:
    sim = ctx.get("sim") or {}
    drop = set(sim.get("drop", ()))
    signals, checks, excluded = [], {}, {}
    owner = norm_cp(ctx.get("owner_name") or "")
    sector = ctx.get("sector") or SECTOR_OF_GROUP.get(ctx.get("industry_group") or 4, "other")
    ncp = [norm_cp(r.counterparty) for r in rows]
    rev = [i for i, r in enumerate(rows) if is_rev(r)]
    tot_rev = sum(rows[i].amount for i in rev) or 0

    def sig(id_, sev, value, threshold, ids=(), **kw):
        if id_ in drop:
            checks[id_] = _check(id_, lang, "pass", None, value, threshold)
            return
        checks[id_] = _check(id_, lang, "fail", sev, value, threshold)
        signals.append({"id": id_, "code": t(lang, f"ig.{id_}.code"), "severity": sev, "value": value, "threshold": threshold,
                        "evidence_ids": [rows[i].id for i in list(ids)[:20] if rows[i].id is not None],
                        "text_bank": t(lang, f"ig.{id_}"), "text_owner": t(lang, f"ig.{id_}.owner", **kw) if kw else t(lang, f"ig.{id_}.owner")})

    def ok(id_, value=None, threshold=None):
        checks[id_] = _check(id_, lang, "pass", None, value, threshold)

    def na(id_, threshold=None):
        checks[id_] = _check(id_, lang, "n/a", None, None, threshold)

    # IG03 chuyển khoản nội bộ / chính chủ: tự động loại, mức info
    self_ids = [i for i in rev if rows[i].category in INTERNAL_CATS or "chuyen noi bo" in norm(rows[i].description)
                or (owner and len(owner) >= 6 and owner in ncp[i])]
    for i in self_ids:
        excluded[i] = "IG03"
    if self_ids:
        sig("IG03", "info", len(self_ids), "0")
    else:
        ok("IG03", 0, "0")

    # IG01 vòng tiền: tiền vào từ X được chuyển lại X trong ±7 ngày, ±2%
    outs_by_cp = defaultdict(list)
    for i, r in enumerate(rows):
        if r.direction == "out" and ncp[i] not in ANON:
            outs_by_cp[ncp[i]].append(i)
    used, rt = set(), []
    for i in rev:
        if i in excluded or ncp[i] in ANON or ncp[i] not in outs_by_cp:
            continue
        r = rows[i]
        for j in outs_by_cp[ncp[i]]:
            if j in used:
                continue
            o = rows[j]
            if abs((o.date - r.date).days) <= 7 and abs(o.amount - r.amount) <= 0.02 * r.amount:
                used.add(j)
                rt.append(i)
                break
    rt_amt = sum(rows[i].amount for i in rt)
    ratio = rt_amt / tot_rev if tot_rev else 0
    if ratio > 0.10:
        for i in rt:
            excluded[i] = "IG01"
        sig("IG01", "high" if ratio > 0.25 else "warn", round(ratio, 3), "0.10 / 0.25", rt, pct=round(ratio * 100))
    else:
        for i in rt:  # ít: vẫn loại khỏi doanh thu nhưng không phạt
            excluded[i] = "IG01"
        ok("IG01", round(ratio, 3), "0.10 / 0.25")

    # IG02 dòng tiền hai chiều với cùng đối tác
    sides = defaultdict(lambda: [0, 0])
    for i, r in enumerate(rows):
        if ncp[i] in ANON:
            continue
        sides[ncp[i]][0 if r.direction == "in" else 1] += r.amount
    circ = [cp for cp, (a, b) in sides.items() if a >= 10_000_000 and b >= 10_000_000 and abs(a - b) / (a + b) < 0.2]
    if circ:
        sig("IG02", "warn", len(circ), "|net|/gross < 0.2", [i for i in range(len(rows)) if ncp[i] in circ])
    else:
        ok("IG02", 0, "|net|/gross < 0.2")

    # IG08 giao dịch trùng (cùng ngày, số tiền, đối tác, chiều, nguồn): gộp, mức info
    seen, dups = {}, []
    for i, r in enumerate(rows):
        if r.amount < 500_000:
            continue
        k = (r.date, r.amount, ncp[i], r.direction, r.source_kind)
        if k in seen:
            dups.append(i)
            if is_rev(r):
                excluded.setdefault(i, "IG08")
        else:
            seen[k] = i
    if dups:
        sig("IG08", "info", len(dups), "0", dups)
    else:
        ok("IG08", 0, "0")

    def rev_between(a: date, b: date, skip=True):
        return sum(rows[i].amount for i in rev if a <= rows[i].date <= b and not (skip and i in excluded))

    # IG04 làm đẹp số liệu: doanh thu 30 ngày gần nhất / trung vị 6 khối 30 ngày trước đó
    blocks = [rev_between(today - timedelta(days=30 * k + 29), today - timedelta(days=30 * k)) for k in range(7)]
    prior = [x for x in blocks[1:] if x > 0]
    if len(prior) >= 3:
        med = statistics.median(prior)
        wr = blocks[0] / med if med else 0
        if wr > 2.0:
            excess = blocks[0] - 1.5 * med
            cand = sorted([i for i in rev if rows[i].date > today - timedelta(days=30) and i not in excluded],
                          key=lambda i: -rows[i].amount)
            acc, ids = 0, []
            for i in cand:
                if acc >= excess:
                    break
                excluded[i] = "IG04"
                acc += rows[i].amount
                ids.append(i)
            sig("IG04", "high" if wr > 3.0 else "warn", round(wr, 2), "2.0 / 3.0", ids, x=f"{wr:.1f}")
        else:
            ok("IG04", round(wr, 2), "2.0 / 3.0")
    else:
        na("IG04", "2.0 / 3.0")

    # IG05 dồn doanh thu cuối tháng (5 ngày cuối > 35% doanh thu tháng, ≥ 2 trong 3 tháng gần nhất)
    first_this = today.replace(day=1)
    hits, months_checked = 0, 0
    m_end = first_this - timedelta(days=1)
    for _ in range(3):
        m_start = m_end.replace(day=1)
        tot = rev_between(m_start, m_end)
        if tot > 0:
            months_checked += 1
            if rev_between(m_end - timedelta(days=4), m_end) / tot > 0.35:
                hits += 1
        m_end = m_start - timedelta(days=1)
    if months_checked < 2:
        na("IG05", "35% x 2/3")
    elif hits >= 2:
        sig("IG05", "warn", hits, "35% x 2/3")
    else:
        ok("IG05", hits, "35% x 2/3")

    # IG06 chia nhỏ sát ngưỡng báo cáo (30 ngày gần nhất)
    recent_in = [i for i, r in enumerate(rows) if r.direction == "in" and r.date > today - timedelta(days=30)]
    st = [i for i in recent_in if any(0.9 * T <= rows[i].amount <= 0.999 * T for T in STRUCT_THRESHOLDS)]
    share = len(st) / len(recent_in) if recent_in else 0
    if len(st) >= 5 and share > 0.15:
        sig("IG06", "warn", len(st), ">=5 & >15%", st)
    else:
        ok("IG06", len(st), ">=5 & >15%")

    na("IG07")

    # IG09 ghi muộn (> 30 ngày sau ngày giao dịch), không tính lô khởi tạo
    onb = onboarding_set(rows)
    late = {}
    if not sim.get("timely"):
        for i, r in enumerate(rows):
            lg = _lag(r)
            if lg is not None and i not in onb and lg > 30:
                late[i] = lg
    has_ts = any(getattr(r, "created_at", None) is not None for r in rows)
    late_rev = sum(rows[i].amount for i in late if i in rev)
    lshare = late_rev / tot_rev if tot_rev else 0
    if not has_ts:
        na("IG09", "20%")
    elif lshare > 0.20:
        sig("IG09", "high", round(lshare, 3), "20%", list(late), pct=round(lshare * 100))
    else:
        ok("IG09", round(lshare, 3), "20%")

    # IG10 sửa hàng loạt trong 7 ngày trước khi phát hành
    edits = int(ctx.get("recent_edits") or 0)
    eshare = edits / len(rows) if rows else 0
    if eshare > 0.10:
        sig("IG10", "high", round(eshare, 3), "10%")
    else:
        ok("IG10", round(eshare, 3), "10%")

    # IG11 Benford chữ số đầu (chỉ nguồn không phải ngân hàng; n ≥ 100 và trải ≥ 2 bậc độ lớn)
    nb = sorted(rows[i].amount for i in rev if rows[i].source_kind not in BANKISH and rows[i].amount > 0)
    if len(nb) >= 100 and nb[int(len(nb) * 0.95)] >= 100 * max(1, nb[int(len(nb) * 0.05)]):
        cnt = defaultdict(int)
        for a in nb:
            cnt[int(str(a)[0])] += 1
        import math
        mad = sum(abs(cnt[d] / len(nb) - math.log10(1 + 1 / d)) for d in range(1, 10)) / 9
        if mad > 0.015:
            sig("IG11", "high" if mad > 0.022 else "warn", round(mad, 4), "0.015 / 0.022")
        else:
            ok("IG11", round(mad, 4), "0.015 / 0.022")
    else:
        na("IG11", "0.015 / 0.022")

    # IG12 tỷ lệ số tròn 100.000đ ở doanh thu không qua ngân hàng
    nbr = [i for i in rev if rows[i].source_kind not in BANKISH]
    if len(nbr) >= 20:
        rs = sum(1 for i in nbr if rows[i].amount % 100_000 == 0) / len(nbr)
        if rs > 0.60:
            sig("IG12", "warn", round(rs, 3), "60%", pct=round(rs * 100))
        else:
            ok("IG12", round(rs, 3), "60%")
    else:
        na("IG12", "60%")

    # IG13 tập trung bên trả tiền
    payer = defaultdict(int)
    for i in rev:
        if i not in excluded and ncp[i] not in ANON:
            payer[ncp[i]] += rows[i].amount
    ptot = sum(payer.values())
    top1 = max(payer.values()) / ptot if ptot else 0
    hhi = sum((v / ptot) ** 2 for v in payer.values()) if ptot else 0
    if not ptot:
        na("IG13", "top1 50% / HHI 0.25")
    elif sector in RETAIL_SECTORS and not ctx.get("wholesale_annotated") and (top1 > 0.5 or hhi > 0.25):
        sig("IG13", "warn", round(top1, 3), "top1 50% / HHI 0.25", pct=round(top1 * 100))
    else:
        ok("IG13", round(top1, 3), "top1 50% / HHI 0.25")

    # IG14 biên lợi nhuận lệch khoảng ngành > 20 điểm %
    rv = sum(rows[i].amount for i in rev if i not in excluded)
    ex = sum(r.amount for r in rows if r.direction == "out")
    lo, hi = MARGIN_BANDS.get(sector, MARGIN_BANDS["other"])
    margin = (rv - ex) / rv if rv else None
    if margin is None:
        na("IG14", f"{lo:.0%}-{hi:.0%} ±20pp")
    elif margin < lo - 0.20 or margin > hi + 0.20:
        sig("IG14", "warn", round(margin, 3), f"{lo:.0%}-{hi:.0%} ±20pp")
    else:
        ok("IG14", round(margin, 3), f"{lo:.0%}-{hi:.0%} ±20pp")

    # IG15 doanh thu sổ / doanh thu tờ khai thuế
    declared = ctx.get("declared_revenue_12m")
    ext_rev = sum(rows[i].amount for i in rev if rows[i].source_kind in EXTERNAL_KINDS and i not in excluded)
    if declared:
        tr = rv / declared
        if tr > 3 and not ext_rev:
            sig("IG15", "critical", round(tr, 2), "1.3 / 2.0 / 3.0")
        elif tr > 2.0:
            sig("IG15", "high", round(tr, 2), "1.3 / 2.0 / 3.0")
        elif tr > 1.3:
            sig("IG15", "warn", round(tr, 2), "1.3 / 2.0 / 3.0")
        else:
            ok("IG15", round(tr, 2), "1.3 / 2.0 / 3.0")
    else:
        na("IG15", "1.3 / 2.0 / 3.0")

    # IG16 khoản trả nợ định kỳ chưa khai báo
    debts = ctx.get("debts") or []
    cand = [i for i, r in enumerate(rows) if r.direction == "out" and (LOAN_RE.search(norm(r.description)) or r.category == "Trả nợ vay"
                                                                         or LENDER_RE.search(ncp[i]))]
    groups = []  # [(amount, set(months), ids)]
    for i in sorted(cand, key=lambda i: rows[i].amount):
        a = rows[i].amount
        for g in groups:
            if abs(a - g[0]) <= 0.01 * g[0]:
                g[1].add(rows[i].date.strftime("%Y-%m"))
                g[2].append(i)
                break
        else:
            groups.append([a, {rows[i].date.strftime("%Y-%m")}, [i]])
    hidden = []
    for amt, months, ids in groups:
        if len(months) >= 3 and not any(d.get("monthly_payment") and abs(d["monthly_payment"] - amt) <= 0.05 * amt for d in debts):
            hidden.append((amt, ids))
    if hidden:
        amt, ids = max(hidden, key=lambda h: h[0])
        sig("IG16", "critical", amt, "declared", ids, amt=f"{amt:,}".replace(",", "."))
    else:
        ok("IG16", 0, "declared")

    na("IG17")

    # IG18 tiền vào ra nhanh (30 ngày): ra trong 48h / vào > 0.8 và giữ lại < 5%
    d_in, d_out = defaultdict(int), defaultdict(int)
    for r in rows:
        if r.date > today - timedelta(days=30):
            (d_in if r.direction == "in" else d_out)[r.date] += r.amount
    tin = sum(d_in.values())
    if tin:
        passed = sum(min(v, d_out.get(d, 0) + d_out.get(d + timedelta(days=1), 0) + d_out.get(d + timedelta(days=2), 0))
                     for d, v in d_in.items())
        pr, ret = passed / tin, (tin - sum(d_out.values())) / tin
        if pr > 0.8 and ret < 0.05:
            sig("IG18", "high", round(pr, 3), "0.8 & <5%")
        else:
            ok("IG18", round(pr, 3), "0.8 & <5%")
    else:
        na("IG18", "0.8 & <5%")

    # IG19 thay đổi hành vi đột ngột: |z| > 3 trên ≥ 2 chỉ số so với 6 khối 30 ngày trước
    feats, seen_cp = [], set()
    for k in range(6, -1, -1):
        a, b = today - timedelta(days=30 * k + 29), today - timedelta(days=30 * k)
        ids = [i for i in rev if a <= rows[i].date <= b]
        amt = sum(rows[i].amount for i in ids)
        cps = {ncp[i] for i in ids if ncp[i] not in ANON}
        new = len(cps - seen_cp) / len(cps) if cps else 0
        seen_cp |= cps
        feats.append((amt, len(ids), amt / len(ids) if ids else 0, new))
    base = [f for f in feats[:-1] if f[1] > 0]
    if len(base) >= 3 and feats[-1][1] > 0:
        zs = 0
        for j, floor in ((0, 0.1), (1, 0.1), (2, 0.1), (3, None)):
            xs = [f[j] for f in base]
            mu = statistics.mean(xs)
            sd = max(statistics.pstdev(xs), (floor * mu) if floor else 0.05)
            if sd and abs(feats[-1][j] - mu) / sd > 3:
                zs += 1
        if zs >= 2:
            sig("IG19", "warn", zs, "|z|>3 x2")
        else:
            ok("IG19", zs, "|z|>3 x2")
    else:
        na("IG19", "|z|>3 x2")

    na("IG20")
    na("IG21")

    # IG22 tạo lại hộ chiếu nhiều lần với hạng thay đổi (30 ngày)
    hist = ctx.get("passport_history") or []
    changes = sum(1 for a, b in zip(hist, hist[1:]) if a != b)
    if len(hist) >= 3 and changes >= 1:
        sig("IG22", "warn", changes, ">=3 & grade change")
    else:
        ok("IG22", changes, ">=3 & grade change")

    # IG23 khai báo nợ mâu thuẫn với báo cáo CIC (khai không có khoản vay, khai nhóm nợ hoặc dư nợ thấp hơn CIC)
    from . import cic as CIC
    rep = CIC.effective(ctx, today)
    kind = CIC.undeclared(rep, ctx.get("debts") or [])
    if kind:
        amt = rep.get("total_outstanding") or 0
        sig("IG23", "high" if rep.get("verified") else "warn", amt, kind, (), amt=f"{amt:,}".replace(",", "."))
    elif rep:
        ok("IG23", 0, "consistent")
    else:
        na("IG23", "consistent")

    signals.sort(key=lambda s: (-SEV_ORDER[s["severity"]], s["id"]))
    crit = any(s["severity"] == "critical" for s in signals)
    I = 0.0 if crit else max(0.0, 1 - sum(PENALTY[s["severity"]] for s in signals))
    highs = sum(1 for s in signals if s["severity"] == "high")
    status = "alert" if crit or highs >= 2 else "review" if any(s["severity"] in ("warn", "high") for s in signals) else "clear"
    return {"signals": signals, "I": round(I, 3), "checks": [checks[k] for k in RULES], "excluded": excluded, "late": late,
            "onboarding": onb, "status": status, "high_count": highs, "critical": crit,
            "excluded_amount": sum(rows[i].amount for i in excluded if is_rev(rows[i])), "sector": sector}

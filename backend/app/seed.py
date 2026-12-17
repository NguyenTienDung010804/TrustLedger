import json
import random
from datetime import date, datetime, timedelta
from .models import Bank, Business, User, Transaction, Consent, AuditLog, DebtDeclaration, Representation, CicReport, now_utc
from .security import hash_pw
from .services.classifier import classify
from .services.anomaly import mad_flags
from sqlalchemy import insert

PW = "Demo1234"

DOMAIN = "demo.trustledger.app"
BANKS = {"green": ("Green Bank (Demo)", "banker@greenbank.demo", "Green Bank Credit Officer", "Ngân hàng Xanh Demo", "canbo@nganhangxanh.vn"),
         "star": ("Star Bank (Demo)", "banker@starbank.demo", "Star Bank Credit Officer", "Ngân hàng Sao Demo", "canbo@nganhangsao.vn")}
OLD_DEMO_KEYS = ("cafe", "nongsan", "thoitrang", "taphoa")

PROFILES = {
    # Strong profile: 13 months, ~75% revenue via bank/QR, tax filing within 5%, declared debt (group 1), timely bookkeeping
    "cafe": dict(name="Corner Brew Coffee", tax="0312345678", group=3, sector="fnb", owner="Daniel Tran", days=395,
                 daily=(2_400_000, 4_400_000), n_in=(1, 3), src=([("bank", 0.75), ("file", 0.15), ("photo", 0.10)]),
                 sells=["Morning shift sales", "Afternoon shift sales", "Customer QR payment", "Takeaway drink sales", "POS card sales"],
                 rent=8_000_000, salary=14_000_000, utilities=(2_800_000, 4_000_000), cogs=0.20, cash=25_000_000,
                 debt=(BANKS["green"][0], 5_000_000, 50_000_000, 1), declare_tax=0.97, onboard_days=60,
                 buys=["Purchase coffee beans", "Purchase fresh milk and cream", "Purchase paper cups and straws", "Purchase sugar and syrup"]),
    # 6.5 months, ~40% bank, rest spreadsheets and photos; strong seasonality; no tax filing yet
    "produce": dict(name="Green Valley Produce", tax="0398765432", group=1, sector="agri", owner="Sarah Pham", days=200,
                    daily=(5_800_000, 8_400_000), n_in=(1, 3), src=([("bank", 0.55), ("file", 0.25), ("photo", 0.20)]), season=0.6,
                    sells=["Vegetable sales to customers", "Wholesale produce sales", "Customer transfer for fruit", "Rice sales", "Online order sales"],
                    rent=12_000_000, salary=15_000_000, utilities=(3_500_000, 5_500_000), cogs=0.40, cash=None, onboard_days=100,
                    buys=["Purchase produce from farms", "Purchase seasonal fruit", "Purchase packaging supplies"]),
    # FRAUD PROFILE (red-team): 30-day spike, round-trip funds with "Henry Nguyen", backdated entries, round numbers, hidden debt
    "fashion": dict(name="Urban Thread Boutique", tax="0311122233", group=2, sector="fashion", owner="Emily Le", days=240,
                    daily=(800_000, 2_200_000), n_in=(1, 3), src=([("bank", 0.45), ("file", 0.45), ("photo", 0.10)]),
                    sells=["In-store sales", "Customer e-wallet payment", "Online sales via Facebook", "Customer payment for dresses"],
                    rent=6_000_000, salary=9_000_000, utilities=(1_500_000, 2_400_000), cogs=0.40, cash=None, onboard_days=0,
                    buys=["Purchase apparel stock from workshop", "Purchase gift bags and boxes", "Courier shipping fee"], fraud=True),
    # New user: 2.5 months, all manual entry
    "grocery": dict(name="Sunrise Mini Mart", tax="0315556667", group=1, sector="grocery", owner="Michael Hoang", days=75,
                    daily=(1_500_000, 3_000_000), n_in=(1, 3), src=([("manual", 1.0)]),
                    sells=["Grocery sales", "Soft drink sales", "Rice and cooking oil sales", "Walk-in customer sales"],
                    rent=5_000_000, salary=0, utilities=(800_000, 1_400_000), cogs=0.72, cash=None, onboard_days=0,
                    buys=["Purchase grocery stock from distributor", "Purchase soft drinks", "Purchase rice and cooking oil"]),
}
NAMES = ["Alex Nguyen", "Bella Tran", "Chris Le", "David Pham", "Grace Vo", "Kevin Dang", "Walk-in customer"]
RING = "Henry Nguyen"


def demo_email(key):
    return f"{key}@{DOMAIN}"

def gen(db, key, p, bid, rnd):
    """Sinh dữ liệu tất định (random.Random cố định). created_at mô phỏng độ trễ ghi sổ thực tế."""
    import math
    from .services.analytics import today_vn
    today = today_vn()
    start = today - timedelta(days=p["days"] - 1)
    onb = today - timedelta(days=p["onboard_days"]) if p["onboard_days"] else start
    rows = []
    kinds, kw = zip(*p["src"])

    def add(d, amt, direction, desc, cp="", src=None, lag=None, batch=None, exact=False):
        src = src or rnd.choices(kinds, kw)[0]
        if not exact:
            amt = int(round(amt / 1000) * 1000)
            if p.get("fraud") and src in ("file", "photo") and direction == "in" and rnd.random() < 0.7:
                amt = max(100_000, int(round(amt / 100_000) * 100_000))
        if d < onb:  # lô khởi tạo: dữ liệu lịch sử nhập một lần khi bắt đầu dùng
            ca, b = datetime.combine(onb, datetime.min.time()) + timedelta(hours=7), f"onb-{key}"
        else:
            lg = rnd.choice([0, 0, 0, 1, 1, 2, 3]) if lag is None else lag
            ca, b = datetime.combine(d, datetime.min.time()) + timedelta(days=lg, hours=rnd.randint(8, 22)), batch
        rows.append(dict(business_id=bid, date=d, amount=int(amt), direction=direction, description=desc,
                         counterparty=cp, category=classify(desc, direction), category_by="rule", source_kind=src,
                         dedup_key=f"seed|{len(rows)}", is_anomaly=False, created_at=ca, import_batch_id=b, edited_count=0))

    d = start
    acc = 0.0
    while d <= today:
        wd = d.weekday()
        x = (today - d).days
        mult = 1.25 if wd >= 5 else 1.0
        if p.get("season"):
            mult *= 1 - p["season"] * math.sin(2 * math.pi * x / 365)
        trend = 1 + 0.10 * ((d - start).days / 365)
        n = rnd.randint(*p["n_in"])
        total = rnd.uniform(*p["daily"]) * mult * trend
        acc += total
        w = [rnd.random() + 0.3 for _ in range(n)]
        for wi in w:
            add(d, total * wi / sum(w), "in", rnd.choice(p["sells"]), rnd.choice(NAMES))
        if wd in (0, 3):  # nhập hàng theo tỷ lệ giá vốn của doanh thu đã bán
            add(d, acc * p["cogs"], "out", rnd.choice(p["buys"]), "Supplier " + rnd.choice("ABCDE"))
            acc = 0.0
        if d.day == 5:
            add(d, p["rent"], "out", f"Shop rent payment M{d.month}", "Landlord", "bank")
        if d.day == 28 and p["salary"]:
            add(d, p["salary"] * rnd.uniform(0.95, 1.05), "out", f"Staff salary M{d.month}", "Staff", "bank")
        if d.day == 12:
            add(d, rnd.uniform(*p["utilities"]), "out", f"Electricity, water and internet M{d.month}", "City Utilities", "bank" if key != "grocery" else "manual")
        if p.get("debt") and d.day == 15:
            add(d, p["debt"][1], "out", f"Bank loan repayment M{d.month}", p["debt"][0], "bank", exact=True)
        if p.get("fraud") and d.day == 10:
            add(d, 8_500_000, "out", f"Loan installment M{d.month}", "QuickCash Finance Co", "bank", exact=True)
        d += timedelta(days=1)
    if p.get("fraud"):
        # 4 cặp vòng tiền: nhận 80tr từ Nguyễn Văn Hải rồi trả lại 2-3 ngày sau
        for k, ago in enumerate((70, 85, 100, 115)):
            di = today - timedelta(days=ago)
            add(di, 80_000_000, "in", "Customer transfer for order", RING, "bank", exact=True)
            add(di + timedelta(days=2 + k % 2), 79_200_000, "out", "Money transfer", RING, "bank", exact=True)
        # tăng đột biến 30 ngày trước khi phát hành (~3,2 lần trung vị)
        for k in range(14):
            add(today - timedelta(days=1 + k * 2), rnd.uniform(8_300_000, 8_900_000), "in", "Customer payment for dresses",
                rnd.choice(NAMES[:6]), "bank")
        # ghi lùi ngày: ~25% doanh thu được nhập 45-90 ngày sau ngày giao dịch
        for r in rows:
            if r["direction"] == "in" and r["date"] <= today - timedelta(days=95) and r["date"] > start + timedelta(days=7) \
                    and r["counterparty"] != RING and rnd.random() < 0.85:
                r["created_at"] = datetime.combine(r["date"], datetime.min.time()) + timedelta(days=rnd.randint(45, 90), hours=20)
                r["import_batch_id"] = f"late-{r['date'].isoformat()[:7]}"
    else:
        # vài giao dịch lớn bất thường để minh họa phát hiện bất thường
        for _ in range(2):
            dd = today - timedelta(days=rnd.randint(5, p["days"] - 5))
            add(dd, p["daily"][1] * rnd.uniform(3, 5), "in", "Bulk order sales", rnd.choice(NAMES[:6]))
    for dr in ("in", "out"):
        sub = [r for r in rows if r["direction"] == dr]
        for r, f in zip(sub, mad_flags([float(x["amount"]) for x in sub])):
            r["is_anomaly"] = f
    db.execute(insert(Transaction), rows)
    rev12 = sum(r["amount"] for r in rows if r["direction"] == "in" and r["category"] != "Vốn vay" and r["date"] > today - timedelta(days=365))
    return rev12


def cleanup_old_demo(db):
    """Remove legacy Vietnamese demo accounts (@demo.vn seeds and the two old bank officers) and rename old demo banks in place.
    Only touches the exact legacy seed emails, so real users are never affected."""
    from .models import PassportDocument
    olds = db.query(User).filter(User.email.in_([f"{k}@demo.vn" for k in OLD_DEMO_KEYS] + [b[4] for b in BANKS.values()])).all()
    for key, (name, _e, _n, old_name, _oe) in BANKS.items():
        ob = db.query(Bank).filter_by(name=old_name).first()
        if ob and not db.query(Bank).filter_by(name=name).first():
            ob.name = name
    if not olds:
        db.commit()
        return
    bids = [u.business_id for u in olds if u.business_id]
    if bids:
        for M in (Transaction, Consent, PassportDocument, DebtDeclaration, Representation, CicReport, AuditLog):
            db.query(M).filter(M.business_id.in_(bids)).delete(synchronize_session=False)
    for u in olds:
        db.delete(u)
    db.flush()
    if bids:
        db.query(Business).filter(Business.id.in_(bids)).delete(synchronize_session=False)
    db.commit()
    if bids:  # đã xóa nhật ký của tài khoản demo cũ: nối lại chuỗi băm để bước kiểm tra toàn vẹn vẫn đúng
        from .models import rebuild_audit_chain
        rebuild_audit_chain(db)


def _bank(db, key):
    name = BANKS[key][0]
    b = db.query(Bank).filter_by(name=name).first()
    if not b:
        b = Bank(name=name)
        db.add(b)
        db.flush()
    return b


def seed(db):
    cleanup_old_demo(db)
    if db.query(User).filter_by(email=demo_email("cafe")).first():
        return
    green, star = _bank(db, "green"), _bank(db, "star")
    pw_hash = hash_pw(PW)  # băm 1 lần cho mọi tài khoản demo (mỗi lần bcrypt tốn hàng trăm ms khi khởi động lạnh)
    biz = {}
    for i, (k, p) in enumerate(PROFILES.items()):
        if db.query(User).filter_by(email=demo_email(k)).first():
            continue
        b = Business(name=p["name"], tax_code=p["tax"], industry_group=p["group"], sector=p["sector"], owner_name=p["owner"],
                     cash_balance=p["cash"])
        db.add(b)
        db.flush()
        biz[k] = b
        u = User(email=demo_email(k), password_hash=pw_hash, role="hkd", name=p["name"], business_id=b.id)
        db.add(u)
        db.flush()
        rev12 = gen(db, k, p, b.id, random.Random(1000 + i))
        if p.get("declare_tax"):
            from .services.analytics import today_vn
            b.declared_revenue_12m = int(rev12 * p["declare_tax"])
            b.tax_filing_date = today_vn() - timedelta(days=40)
        if p.get("debt"):
            lender, pay, outst, grp = p["debt"]
            db.add(DebtDeclaration(business_id=b.id, lender=lender, monthly_payment=pay, outstanding=outst, debt_group=grp))
        db.add(Representation(business_id=b.id, user_id=u.id, version="REP-1.0", ip="seed"))
    for key, bank in (("green", green), ("star", star)):
        _n, email, officer, _o, _oe = BANKS[key]
        if not db.query(User).filter_by(email=email).first():
            db.add(User(email=email, password_hash=pw_hash, role="bank", name=officer, bank_id=bank.id))
    now = now_utc()
    if "cafe" in biz:
        db.add(Consent(business_id=biz["cafe"].id, bank_id=green.id, scopes_json=json.dumps(["passport", "monthly", "health", "stress"]),
                       purpose="Working capital loan assessment", created_at=now, expires_at=now + timedelta(days=90)))
        db.add(AuditLog(business_id=biz["cafe"].id, action="consent.create", detail=f"Access granted to {green.name} (90 days)"))
    db.commit()
    seed_cic(db)

# Demo CIC reports: cafe group 1 small loan (matches declaration); produce none; fashion group 2, credit card overdue
CIC_SEED = {
    "cafe": dict(age=20, cic_score=652, debt_group=1, total_outstanding=50_000_000, monthly_debt_service=5_000_000, lenders_count=1,
                 has_bad_debt_5y=False, card_overdue=False),
    "fashion": dict(age=35, cic_score=548, debt_group=2, total_outstanding=38_000_000, monthly_debt_service=3_200_000,
                      lenders_count=2, has_bad_debt_5y=False, card_overdue=True),
}


def seed_cic(db):
    """Idempotent: chỉ thêm khi bảng CIC còn trống và CSDL là dữ liệu demo (chạy cả với CSDL cũ đã seed trước đây)."""
    import hashlib
    from .services import cic as CIC
    from .services.analytics import today_vn
    if not CIC.demo_mode():
        return
    for k, v in CIC_SEED.items():
        u = db.query(User).filter_by(email=demo_email(k)).first()
        if not u or not u.business_id or db.query(CicReport).filter_by(business_id=u.business_id).first():
            continue
        v = dict(v)
        rd = today_vn() - timedelta(days=v.pop("age"))
        db.add(CicReport(business_id=u.business_id, source="upload", report_date=rd, score_band=CIC.score_band(v["cic_score"]),
                         file_sha256=hashlib.sha256(f"demo-cic-{k}".encode()).hexdigest(), parsed_ok=True, verified=True,
                         created_at=now_utc(), **v))
        db.add(AuditLog(business_id=u.business_id, action="cic.upload", detail="Demo CIC report (seed)"))
    db.commit()

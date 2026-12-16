import json
import random
from datetime import date, datetime, timedelta
from .models import Bank, Business, User, Transaction, Consent, AuditLog, DebtDeclaration, Representation, CicReport, now_utc
from .security import hash_pw
from .services.classifier import classify
from .services.anomaly import mad_flags
from sqlalchemy import insert

PW = "Demo1234"

PROFILES = {
    # Hồ sơ tốt: 14 tháng, ~75% doanh thu qua ngân hàng/VietQR, tờ khai thuế lệch < 5%, nợ đã khai báo (nhóm 1), ghi sổ đúng hạn
    "cafe": dict(name="Quán Cà Phê Góc Phố", tax="0312345678", group=3, sector="fnb", owner="Trần Văn Phúc", days=425,
                 daily=(2_400_000, 4_400_000), n_in=(4, 9), src=([("bank", 0.75), ("file", 0.15), ("photo", 0.10)]),
                 sells=["Bán hàng ca sáng", "Bán hàng ca chiều", "Khách thanh toán QR", "Bán đồ uống mang đi", "Thu tiền POS"],
                 rent=8_000_000, salary=14_000_000, utilities=(2_800_000, 4_000_000), cogs=0.20, cash=25_000_000,
                 debt=("Ngân hàng Xanh Demo", 5_000_000, 50_000_000, 1), declare_tax=0.97, onboard_days=60,
                 buys=["Mua cà phê hạt", "Nhập sữa tươi và kem", "Mua ly giấy, ống hút", "Nhập đường, siro"]),
    # 10 tháng, ~40% ngân hàng, còn lại bảng tính và ảnh; mùa vụ mạnh (CV ~0,45); chưa có tờ khai thuế
    "nongsan": dict(name="Cửa Hàng Nông Sản Sạch Bốn Mùa", tax="0398765432", group=1, sector="agri", owner="Phạm Thị Thu", days=300,
                    daily=(3_000_000, 4_600_000), n_in=(3, 8), src=([("bank", 0.40), ("file", 0.25), ("photo", 0.35)]), season=0.6,
                    sells=["Bán rau củ cho khách", "Bán hàng nông sản sỉ", "Khách chuyển khoản mua trái cây", "Thu tiền bán gạo", "Bán hàng online"],
                    rent=12_000_000, salary=15_000_000, utilities=(3_500_000, 5_500_000), cogs=0.40, cash=None, onboard_days=100,
                    buys=["Nhập nông sản từ nhà vườn", "Nhập trái cây theo mùa", "Mua vật tư đóng gói"]),
    # HỒ SƠ GIAN LẬN (kiểm thử đỏ): tăng đột biến 30 ngày, vòng tiền với "Nguyễn Văn Hải", ghi lùi ngày, số tròn, nợ ẩn
    "thoitrang": dict(name="Shop Thời Trang Hoa Mai", tax="0311122233", group=2, sector="fashion", owner="Lê Thị Mai", days=365,
                      daily=(800_000, 2_200_000), n_in=(2, 6), src=([("bank", 0.45), ("file", 0.45), ("photo", 0.10)]),
                      sells=["Bán hàng tại cửa hàng", "Khách thanh toán Momo", "Bán hàng online qua Facebook", "Thu tiền khách mua áo váy"],
                      rent=6_000_000, salary=9_000_000, utilities=(1_500_000, 2_400_000), cogs=0.40, cash=None, onboard_days=0,
                      buys=["Nhập hàng thời trang từ xưởng", "Mua túi giấy, hộp đóng gói", "Phí giao hàng ship"], fraud=True),
    # Mới dùng: 4 tháng, toàn bộ nhập tay
    "taphoa": dict(name="Tiệm Tạp Hóa Minh An", tax="0315556667", group=1, sector="grocery", owner="Hoàng Minh An", days=100,
                   daily=(1_500_000, 3_000_000), n_in=(3, 7), src=([("manual", 1.0)]),
                   sells=["Bán hàng tạp hóa", "Khách mua nước giải khát", "Bán gạo, dầu ăn", "Khách lẻ mua hàng"],
                   rent=5_000_000, salary=0, utilities=(800_000, 1_400_000), cogs=0.72, cash=None, onboard_days=0,
                   buys=["Nhập hàng tạp hóa từ đại lý", "Nhập nước giải khát", "Nhập gạo, dầu ăn"]),
}
NAMES = ["Nguyễn Văn An", "Trần Thị Bích", "Lê Hoàng Nam", "Phạm Minh Tuấn", "Võ Thị Lan", "Đặng Quốc Huy", "Khách lẻ"]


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
            ca, b = datetime.combine(onb, datetime.min.time()) + timedelta(hours=9), f"onb-{key}"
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
            add(d, acc * p["cogs"], "out", rnd.choice(p["buys"]), "Nhà cung cấp " + rnd.choice("ABCDE"))
            acc = 0.0
        if d.day == 5:
            add(d, p["rent"], "out", f"Thanh toán tiền thuê mặt bằng T{d.month}", "Chủ nhà", "bank")
        if d.day == 28 and p["salary"]:
            add(d, p["salary"] * rnd.uniform(0.95, 1.05), "out", f"Trả lương nhân viên T{d.month}", "Nhân viên", "bank")
        if d.day == 12:
            add(d, rnd.uniform(*p["utilities"]), "out", f"Tiền điện nước internet T{d.month}", "EVN", "bank" if key != "taphoa" else "manual")
        if p.get("debt") and d.day == 15:
            add(d, p["debt"][1], "out", f"Trả nợ vay ngân hàng T{d.month}", p["debt"][0], "bank", exact=True)
        if p.get("fraud") and d.day == 10:
            add(d, 8_500_000, "out", f"Tra gop khoan vay T{d.month}", "Cong ty Tai chinh FE Credit", "bank", exact=True)
        d += timedelta(days=1)
    if p.get("fraud"):
        # 4 cặp vòng tiền: nhận 80tr từ Nguyễn Văn Hải rồi trả lại 2-3 ngày sau
        for k, ago in enumerate((70, 85, 100, 115)):
            di = today - timedelta(days=ago)
            add(di, 80_000_000, "in", "Khach chuyen khoan thanh toan don", "Nguyễn Văn Hải", "bank", exact=True)
            add(di + timedelta(days=2 + k % 2), 79_200_000, "out", "Chuyen tien", "Nguyễn Văn Hải", "bank", exact=True)
        # tăng đột biến 30 ngày trước khi phát hành (~3,2 lần trung vị)
        for k in range(14):
            add(today - timedelta(days=1 + k * 2), rnd.uniform(8_300_000, 8_900_000), "in", "Thu tiền khách mua áo váy",
                rnd.choice(NAMES[:6]), "bank")
        # ghi lùi ngày: ~25% doanh thu được nhập 45-90 ngày sau ngày giao dịch
        for r in rows:
            if r["direction"] == "in" and r["date"] <= today - timedelta(days=95) and r["date"] > start + timedelta(days=7) \
                    and r["counterparty"] != "Nguyễn Văn Hải" and rnd.random() < 0.6:
                r["created_at"] = datetime.combine(r["date"], datetime.min.time()) + timedelta(days=rnd.randint(45, 90), hours=20)
                r["import_batch_id"] = f"late-{r['date'].isoformat()[:7]}"
    else:
        # vài giao dịch lớn bất thường để minh họa phát hiện bất thường
        for _ in range(2):
            dd = today - timedelta(days=rnd.randint(5, p["days"] - 5))
            add(dd, p["daily"][1] * rnd.uniform(3, 5), "in", "Bán hàng số lượng lớn", rnd.choice(NAMES[:6]))
    for dr in ("in", "out"):
        sub = [r for r in rows if r["direction"] == dr]
        for r, f in zip(sub, mad_flags([float(x["amount"]) for x in sub])):
            r["is_anomaly"] = f
    db.execute(insert(Transaction), rows)
    rev12 = sum(r["amount"] for r in rows if r["direction"] == "in" and r["category"] != "Vốn vay" and r["date"] > today - timedelta(days=365))
    return rev12


def seed(db):
    if db.query(User).first():
        return
    xanh, sao = Bank(name="Ngân hàng Xanh Demo"), Bank(name="Ngân hàng Sao Demo")
    db.add_all([xanh, sao])
    db.flush()
    biz = {}
    for i, (k, p) in enumerate(PROFILES.items()):
        b = Business(name=p["name"], tax_code=p["tax"], industry_group=p["group"], sector=p["sector"], owner_name=p["owner"],
                     cash_balance=p["cash"])
        db.add(b)
        db.flush()
        biz[k] = b
        u = User(email=f"{k}@demo.vn", password_hash=hash_pw(PW), role="hkd", name=p["name"], business_id=b.id)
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
    db.add(User(email="canbo@nganhangxanh.vn", password_hash=hash_pw(PW), role="bank", name="Cán bộ Ngân hàng Xanh", bank_id=xanh.id))
    db.add(User(email="canbo@nganhangsao.vn", password_hash=hash_pw(PW), role="bank", name="Cán bộ Ngân hàng Sao", bank_id=sao.id))
    now = now_utc()
    db.add(Consent(business_id=biz["cafe"].id, bank_id=xanh.id, scopes_json=json.dumps(["passport", "monthly", "health", "stress"]),
                   purpose="Thẩm định khoản vay vốn lưu động", created_at=now, expires_at=now + timedelta(days=90)))
    db.add(AuditLog(business_id=biz["cafe"].id, action="consent.create", detail="Cấp quyền cho Ngân hàng Xanh Demo (90 ngày)"))
    db.commit()
    seed_cic(db)


# Báo cáo CIC demo: cafe nhóm 1 khoản vay nhỏ (khớp khai báo); nongsan chưa có; thoitrang nhóm 2, thẻ tín dụng quá hạn
CIC_SEED = {
    "cafe": dict(age=20, cic_score=652, debt_group=1, total_outstanding=50_000_000, monthly_debt_service=5_000_000, lenders_count=1,
                 has_bad_debt_5y=False, card_overdue=False),
    "thoitrang": dict(age=35, cic_score=548, debt_group=2, total_outstanding=38_000_000, monthly_debt_service=3_200_000,
                      lenders_count=2, has_bad_debt_5y=False, card_overdue=True),
}


def seed_cic(db):
    """Idempotent: chỉ thêm khi bảng CIC còn trống và CSDL là dữ liệu demo (chạy cả với CSDL cũ đã seed trước đây)."""
    import hashlib
    from .services import cic as CIC
    from .services.analytics import today_vn
    if not CIC.demo_mode() or db.query(CicReport).first():
        return
    for k, v in CIC_SEED.items():
        u = db.query(User).filter_by(email=f"{k}@demo.vn").first()
        if not u or not u.business_id:
            continue
        v = dict(v)
        rd = today_vn() - timedelta(days=v.pop("age"))
        db.add(CicReport(business_id=u.business_id, source="upload", report_date=rd, score_band=CIC.score_band(v["cic_score"]),
                         file_sha256=hashlib.sha256(f"demo-cic-{k}".encode()).hexdigest(), parsed_ok=True, verified=True,
                         created_at=now_utc(), **v))
        db.add(AuditLog(business_id=u.business_id, action="cic.upload", detail="Báo cáo CIC demo (seed)"))
    db.commit()

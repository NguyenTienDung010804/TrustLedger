import json
import random
from datetime import date, datetime, timedelta
from .models import Bank, Business, User, Transaction, Consent, AuditLog, now_utc
from .security import hash_pw
from .services.classifier import classify
from .services.anomaly import mad_flags
from sqlalchemy import insert

PW = "Demo1234"

PROFILES = {
    "cafe": dict(name="Quán Cà Phê Góc Phố", tax="0312345678", group=3, daily=(1_300_000, 2_600_000), n_in=(4, 9),
                 sells=["Bán hàng ca sáng", "Bán hàng ca chiều", "Khách thanh toán QR", "Bán đồ uống mang đi", "Thu tiền POS"],
                 rent=8_000_000, salary=14_000_000, utilities=(2_800_000, 4_000_000),
                 buys=[("Mua cà phê hạt", 1_500_000, 3_000_000), ("Nhập sữa tươi và kem", 600_000, 1_400_000), ("Mua ly giấy, ống hút", 600_000, 1_400_000), ("Nhập đường, siro", 500_000, 1_200_000)]),
    "nongsan": dict(name="Cửa Hàng Nông Sản Sạch Bốn Mùa", tax="0398765432", group=1, daily=(2_300_000, 4_300_000), n_in=(3, 8),
                    sells=["Bán rau củ cho khách", "Bán hàng nông sản sỉ", "Khách chuyển khoản mua trái cây", "Thu tiền bán gạo", "Bán hàng online"],
                    rent=12_000_000, salary=20_000_000, utilities=(3_500_000, 5_500_000),
                    buys=[("Nhập nông sản từ nhà vườn", 7_000_000, 14_000_000), ("Nhập trái cây theo mùa", 3_000_000, 7_000_000), ("Mua vật tư đóng gói", 800_000, 2_000_000), ("Cước giao hàng", 700_000, 1_800_000)]),
    "thoitrang": dict(name="Shop Thời Trang Hoa Mai", tax="0311122233", group=2, daily=(800_000, 2_200_000), n_in=(2, 6),
                      sells=["Bán hàng tại cửa hàng", "Khách thanh toán Momo", "Bán hàng online qua Facebook", "Thu tiền khách mua áo váy"],
                      rent=6_000_000, salary=9_000_000, utilities=(1_500_000, 2_400_000),
                      buys=[("Nhập hàng thời trang từ xưởng", 4_000_000, 9_000_000), ("Mua túi giấy, hộp đóng gói", 400_000, 900_000), ("Chạy quảng cáo Facebook", 1_000_000, 3_000_000), ("Phí giao hàng ship", 500_000, 1_200_000)]),
}
NAMES = ["Nguyễn Văn An", "Trần Thị Bích", "Lê Hoàng Nam", "Phạm Minh Tuấn", "Võ Thị Lan", "Đặng Quốc Huy", "Khách lẻ"]


def gen(db, key, p, bid, rnd):
    from .services.analytics import today_vn
    today = today_vn()
    start = today - timedelta(days=364)
    rows = []

    def add(d, amt, direction, desc, cp="", src=None):
        rows.append(dict(business_id=bid, date=d, amount=int(round(amt / 1000) * 1000), direction=direction, description=desc,
                         counterparty=cp, category=classify(desc, direction), category_by="rule",
                         source_kind=src or rnd.choices(["bank", "file", "photo"], [0.8, 0.14, 0.06])[0],
                         dedup_key=f"seed|{len(rows)}", is_anomaly=False))

    d = start
    while d <= today:
        wd = d.weekday()
        mult = 1.25 if wd >= 5 else 1.0
        if key == "thoitrang" and d.month in (1, 2, 9, 12):
            mult *= 1.3
        if key == "nongsan" and d.month in (6, 7, 8):
            mult *= 1.2
        trend = 1 + 0.15 * ((d - start).days / 365)
        n = rnd.randint(*p["n_in"])
        total = rnd.uniform(*p["daily"]) * mult * trend
        w = [rnd.random() + 0.3 for _ in range(n)]
        for wi in w:
            add(d, total * wi / sum(w), "in", rnd.choice(p["sells"]), rnd.choice(NAMES))
        if wd in (0, 3) or (key == "nongsan" and wd in (1, 4, 6)):
            desc, lo, hi = rnd.choice(p["buys"])
            add(d, rnd.uniform(lo, hi), "out", desc, "Nhà cung cấp " + rnd.choice("ABCDE"))
        if d.day == 5:
            add(d, p["rent"], "out", f"Thanh toán tiền thuê mặt bằng T{d.month}", "Chủ nhà", "bank")
        if d.day == 28:
            add(d, p["salary"] * rnd.uniform(0.95, 1.05), "out", f"Trả lương nhân viên T{d.month}", "Nhân viên", "bank")
        if d.day == 12:
            add(d, rnd.uniform(*p["utilities"]), "out", f"Tiền điện nước internet T{d.month}", "EVN", "bank")
        if d.day == 20 and rnd.random() < 0.5:
            add(d, rnd.uniform(500_000, 2_500_000), "out", "Chi phí quảng cáo Facebook", "Meta", "bank")
        d += timedelta(days=1)
    # outliers for anomaly demo
    for _ in range(3):
        dd = today - timedelta(days=rnd.randint(5, 300))
        add(dd, p["daily"][1] * rnd.uniform(9, 14), rnd.choice(["in", "out"]), "Giao dịch lớn bất thường", "Không rõ", "photo")
    # Đánh dấu bất thường trong bộ nhớ rồi chèn 1 lệnh hàng loạt (nhanh qua mạng tới Postgres)
    for dr in ("in", "out"):
        sub = [r for r in rows if r["direction"] == dr]
        for r, f in zip(sub, mad_flags([float(x["amount"]) for x in sub])):
            r["is_anomaly"] = f
    db.execute(insert(Transaction), rows)


def seed(db):
    if db.query(User).first():
        return
    xanh, sao = Bank(name="Ngân hàng Xanh Demo"), Bank(name="Ngân hàng Sao Demo")
    db.add_all([xanh, sao])
    db.flush()
    biz = {}
    for i, (k, p) in enumerate(PROFILES.items()):
        b = Business(name=p["name"], tax_code=p["tax"], industry_group=p["group"])
        db.add(b)
        db.flush()
        biz[k] = b
        db.add(User(email=f"{k}@demo.vn", password_hash=hash_pw(PW), role="hkd", name=p["name"], business_id=b.id))
        gen(db, k, p, b.id, random.Random(1000 + i))
    db.add(User(email="canbo@nganhangxanh.vn", password_hash=hash_pw(PW), role="bank", name="Cán bộ Ngân hàng Xanh", bank_id=xanh.id))
    db.add(User(email="canbo@nganhangsao.vn", password_hash=hash_pw(PW), role="bank", name="Cán bộ Ngân hàng Sao", bank_id=sao.id))
    now = now_utc()
    db.add(Consent(business_id=biz["cafe"].id, bank_id=xanh.id, scopes_json=json.dumps(["passport", "monthly", "health", "stress"]),
                   purpose="Thẩm định khoản vay vốn lưu động", created_at=now, expires_at=now + timedelta(days=90)))
    db.add(AuditLog(business_id=biz["cafe"].id, action="consent.create", detail="Cấp quyền cho Ngân hàng Xanh Demo (90 ngày)"))
    db.commit()

import re
import unicodedata

CATEGORIES = [
    "Doanh thu bán hàng", "Nguyên vật liệu", "Lương nhân công", "Thuê mặt bằng", "Điện nước",
    "Vận chuyển", "Marketing", "Thuế & phí", "Trả nợ vay", "Vốn vay", "Khác",
]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    return re.sub(r"[̀-ͯ]", "", s)


OUT_RULES = [
    ("Lương nhân công", ["luong", "nhan vien", "cong nhat", "thuong", "salary", "salaries", "payroll", "wage"]),
    ("Thuê mặt bằng", ["thue mat bang", "tien thue", "thue cua hang", "thue kiot", "thue nha", " rent", " lease"]),
    ("Điện nước", ["dien", "nuoc", "internet", "wifi", "gas", "electricity", "utilit", "water bill"]),
    ("Vận chuyển", ["van chuyen", "ship", "xang", "grab", "giao hang", "cuoc xe", "shipping", "delivery", "fuel", "freight"]),
    ("Marketing", ["quang cao", "facebook", "tiktok", "marketing", "in an", "khuyen mai", "advertis", "promotion"]),
    ("Thuế & phí", ["thue", "phi ", "le phi", "bao hiem", "vat", " tax", " fee"]),
    ("Trả nợ vay", ["tra no", "tra goc", "lai vay", "khoan vay", "loan", "installment"]),
    ("Nguyên vật liệu", ["nhap", "mua", "nguyen lieu", "nguyen vat lieu", "hang hoa", "vai", "ca phe", "sua", "rau", "nong san", "vat tu", "phan bon", "purchase", "restock", "supplies", "inventory", "wholesale stock", "coffee beans"]),
]
IN_RULES = [
    ("Vốn vay", ["giai ngan", "vay von", "khoan vay", "loan disbursement"]),
    ("Doanh thu bán hàng", ["ban", "doanh thu", "thanh toan don", "khach", "thu tien", "momo", "qr", "pos", "chuyen khoan", "sales", "sale", "customer", "payment", "order"]),
]


def classify(description: str, direction: str) -> str:
    t = " " + norm(description) + " "
    for cat, kws in (IN_RULES if direction == "in" else OUT_RULES):
        if any(k in t for k in kws):
            return cat
    return "Doanh thu bán hàng" if direction == "in" else "Khác"

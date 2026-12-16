"""Bảng quy tắc thuế hộ kinh doanh có ngày hiệu lực và nguồn. Mục needs_verification=True phải đối chiếu
https://gdt.gov.vn và https://thuvienphapluat.vn trước khi dùng thật. Đây không phải tư vấn thuế."""
import os
from datetime import date, timedelta

SOURCE_TT40 = "https://thuvienphapluat.vn/van-ban/Thue-Phi-Le-Phi/Thong-tu-40-2021-TT-BTC-huong-dan-thue-gia-tri-gia-tang-ca-nhan-kinh-doanh-479550.aspx"
SOURCE_GDT = "https://gdt.gov.vn"

RULES_VERSION = "2026-12-01"

# (GTGT%, TNCN%) theo nhóm ngành, Phụ lục I Thông tư 40/2021/TT-BTC
RATES = [
    {"group": 1, "name_vi": "Phân phối, cung cấp hàng hóa", "name_en": "Distribution and supply of goods",
     "vat": 1.0, "pit": 0.5, "effective_from": "2021-08-01", "source": SOURCE_TT40, "needs_verification": False},
    {"group": 2, "name_vi": "Dịch vụ, xây dựng không bao thầu nguyên vật liệu", "name_en": "Services, construction without materials",
     "vat": 5.0, "pit": 2.0, "effective_from": "2021-08-01", "source": SOURCE_TT40, "needs_verification": False},
    {"group": 3, "name_vi": "Sản xuất, vận tải, dịch vụ gắn với hàng hóa, xây dựng có bao thầu nguyên vật liệu",
     "name_en": "Manufacturing, transport, goods-related services, construction with materials",
     "vat": 3.0, "pit": 1.5, "effective_from": "2021-08-01", "source": SOURCE_TT40, "needs_verification": False},
    {"group": 4, "name_vi": "Hoạt động kinh doanh khác", "name_en": "Other business activities",
     "vat": 2.0, "pit": 1.0, "effective_from": "2021-08-01", "source": SOURCE_TT40, "needs_verification": False},
]


def revenue_exempt() -> int:
    try:
        return int(os.getenv("REVENUE_EXEMPT") or 500_000_000)
    except ValueError:
        return 500_000_000


def threshold_rule() -> dict:
    return {"id": "threshold", "value": revenue_exempt(), "effective_from": "2026-01-01", "source": SOURCE_GDT,
            "needs_verification": True,
            "vi": "Ngưỡng doanh thu năm không phải nộp GTGT, TNCN (cấu hình qua REVENUE_EXEMPT).",
            "en": "Annual revenue threshold below which VAT and PIT are not due (set by REVENUE_EXEMPT)."}


def rate_for(group: int) -> dict:
    return next((r for r in RATES if r["group"] == group), RATES[1])


def _last_day(y: int, m: int) -> date:
    return date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)


def deadlines(year: int) -> list[dict]:
    """Hạn nộp tờ khai: quý = ngày cuối tháng đầu quý sau; năm = ngày cuối tháng 1 năm sau. Cần kiểm chứng."""
    out = []
    for q in range(1, 5):
        y, m = (year + 1, 1) if q == 4 else (year, 3 * q + 1)
        out.append({"id": f"Q{q}", "period": f"{year}-Q{q}", "due": _last_day(y, m).isoformat(), "kind": "quarterly",
                    "source": SOURCE_GDT, "needs_verification": True})
    out.append({"id": "Y", "period": str(year), "due": _last_day(year + 1, 1).isoformat(), "kind": "annual",
                "source": SOURCE_GDT, "needs_verification": True})
    return out


def compute(revenue: int, year_revenue: int, group: int) -> dict:
    """GTGT và TNCN theo tỷ lệ trên doanh thu; dưới ngưỡng năm thì bằng 0."""
    r = rate_for(group)
    exempt = year_revenue <= revenue_exempt()
    vat = 0 if exempt else round(revenue * r["vat"] / 100)
    pit = 0 if exempt else round(revenue * r["pit"] / 100)
    return {"revenue": revenue, "vat": vat, "pit": pit, "total": vat + pit, "exempt": exempt,
            "vat_rate": r["vat"], "pit_rate": r["pit"]}


# Đoạn trích pháp lý đã tuyển chọn cho Q&A (RAG đơn giản theo từ khóa)
SNIPPETS = [
    {"id": "S1", "source": SOURCE_TT40, "tags": ["rate", "tỷ lệ", "gtgt", "vat", "tncn", "pit", "nhóm", "group", "thuế suất", "bao nhiêu", "how much"],
     "vi": "Hộ kinh doanh nộp thuế khoán theo tỷ lệ % trên doanh thu: phân phối hàng hóa GTGT 1%, TNCN 0,5%; dịch vụ GTGT 5%, TNCN 2%; sản xuất, vận tải GTGT 3%, TNCN 1,5%; hoạt động khác GTGT 2%, TNCN 1%.",
     "en": "Household businesses pay VAT and PIT as a percentage of revenue: goods distribution VAT 1%, PIT 0.5%; services VAT 5%, PIT 2%; manufacturing and transport VAT 3%, PIT 1.5%; other activities VAT 2%, PIT 1%."},
    {"id": "S2", "source": SOURCE_GDT, "tags": ["ngưỡng", "threshold", "miễn", "exempt", "500", "100 triệu", "dưới"],
     "vi": "Hộ có doanh thu năm không vượt ngưỡng chịu thuế thì không phải nộp GTGT, TNCN. Ngưỡng năm 2026 cần kiểm chứng trên gdt.gov.vn (mặc định trong hệ thống 500 triệu đồng).",
     "en": "Households whose annual revenue does not exceed the taxable threshold pay no VAT or PIT. The 2026 threshold must be verified on gdt.gov.vn (system default 500 million VND)."},
    {"id": "S3", "source": SOURCE_GDT, "tags": ["hạn", "deadline", "khi nào", "when", "quý", "quarter", "nộp", "file", "tờ khai", "declaration"],
     "vi": "Hộ kê khai nộp tờ khai theo quý chậm nhất ngày cuối cùng của tháng đầu quý sau; quyết toán năm chậm nhất ngày cuối tháng 1 năm sau. Cần kiểm chứng quy định mới nhất.",
     "en": "Self-declaring households file quarterly returns by the last day of the first month of the next quarter, and the annual return by the end of January of the next year. Verify the latest rules."},
    {"id": "S4", "source": SOURCE_GDT, "tags": ["sổ", "book", "s1a", "s2a", "chứng từ", "evidence", "ghi chép", "record"],
     "vi": "Hộ kinh doanh cần ghi sổ doanh thu (mẫu S1a hoặc S2a) và lưu chứng từ làm căn cứ kê khai.",
     "en": "Household businesses should keep a revenue book (form S1a or S2a) and retain supporting evidence for their declarations."},
]


def retrieve(question: str, k: int = 3) -> list[dict]:
    q = question.lower()
    scored = [(sum(1 for t in s["tags"] if t in q), s) for s in SNIPPETS]
    scored.sort(key=lambda x: -x[0])
    hits = [s for n, s in scored if n > 0][:k]
    return hits or [SNIPPETS[0], SNIPPETS[1]]

"""Xuất PDF hộ chiếu tín dụng (vi/en) bằng fpdf2 + phông Be Vietnam Pro (OFL) nhúng sẵn.

Bố cục 4 đến 5 trang theo docs/PASSPORT_CREDIBILITY.md mục 4: trang 1 tóm tắt quyết định, trang 2 bằng chứng và đối soát,
trang 3 kiểm tra toàn vẹn và CIC, trang 4 phụ lục phương pháp, sổ bằng chứng, phạm vi, đồng ý và nhà phát hành.
Mọi con số lấy từ payload (một nguồn duy nhất); passport.assert_footing() chạy trước khi vẽ, và bộ lọc chữ chặn xuất
nếu còn chuỗi nội bộ/demo/gạch dài. Import fpdf/segno trễ để không làm chậm khởi động lạnh."""
from pathlib import Path
from ..i18n import t, money, num, norm_lang

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FONTS = ASSETS / "fonts"
LOGO = ASSETS / "brand" / "logo-mark.png"
NAVY = (15, 30, 74)
BLUE = (37, 99, 235)
MID = (96, 165, 250)
PALE = (199, 214, 242)
TINT = (241, 245, 252)
LINE = (221, 228, 240)
INK = (17, 24, 39)
GREY = (100, 112, 135)
AMBER = (180, 83, 9)
RED = (185, 28, 28)
GREEN = (4, 120, 87)
GRADE_COLORS = {"A": (4, 120, 87), "B": BLUE, "C": (217, 119, 6), "D": (234, 88, 12), "E": RED}
FORBIDDEN = ("—", "–", "[legal", "[cần", "docs/", "PASSPORT_", "Demo", "(demo", "METHODOLOGY.md")


class ExportBlocked(Exception):
    """PDF không được phát hành vì vi phạm quy tắc trình bày (chuỗi nội bộ, demo, gạch dài)."""

    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


# Nhãn song ngữ: (vi, en). Bản VI in nhãn tiếng Anh nhỏ bên dưới và ngược lại.
LB = {
    "title": ("HỘ CHIẾU TÍN DỤNG", "CREDIT PASSPORT"),
    "subtitle": ("Báo cáo bằng chứng dòng tiền hộ kinh doanh", "Household business cash-flow evidence report"),
    "report_id": ("Mã báo cáo", "Report ID"), "version": ("Phiên bản", "Version"), "issued": ("Phát hành", "Issued"),
    "valid": ("Hiệu lực đến", "Valid until"), "page": ("Trang", "Page"),
    "issued_to": ("Cấp cho", "Issued to"), "copy": ("bản sao", "copy"), "method": ("Phương pháp", "Methodology"),
    "period": ("Kỳ dữ liệu", "Data period"), "to": ("đến", "to"), "months_word": ("tháng", "months"), "months_with_data": ("tháng có dữ liệu", "months with data"),
    "s1": ("THÔNG TIN HỘ KINH DOANH", "BUSINESS IDENTITY"),
    "name": ("Tên hộ kinh doanh", "Business name"), "tax": ("Mã số thuế", "Tax code (MST)"), "industry": ("Ngành", "Industry"),
    "reg": ("Số ĐKKD", "HKD registration no."), "owner": ("Chủ hộ", "Owner"), "cccd": ("CCCD", "Citizen ID"),
    "address": ("Địa chỉ", "Address"), "data_months": ("Số tháng dữ liệu", "Months of data"),
    "na": ("Chưa cung cấp", "Not provided"), "gdt_pending": ("Chưa tra cứu GDT", "GDT lookup pending"),
    "s2": ("KẾT LUẬN", "ASSESSMENT"), "grade": ("Hạng", "Grade"),
    "limit": ("Hạn mức gợi ý", "Suggested credit limit"),
    "limit_note": ("không phải hạn mức được duyệt", "not an approved limit"),
    "limit_basis": ("{n} tháng, chỉ tính trên dòng tiền đã qua ngân hàng, DSCR tối thiểu {d}",
                    "{n} months, based on bank-verified cash flow only, minimum DSCR {d}"),
    "bank_rev": ("Tiền vào ngân hàng 12 tháng", "Bank-verified revenue (12 mo)"),
    "dscr_limit": ("DSCR tại hạn mức gợi ý", "DSCR at suggested limit"),
    "confidence": ("Độ tin cậy dữ liệu", "Data confidence"),
    "conf": ({"high": "Cao", "medium": "Trung bình", "low": "Thấp"}, {"high": "High", "medium": "Medium", "low": "Low"}),
    "conf_note": ("Điểm bằng chứng E = {e}/100. {p}% doanh thu sổ có nguồn bên ngoài (mục 6)",
                  "Evidence score E = {e}/100. {p}% of ledger revenue has an external source (section 6)"),
    "score_line": ("Điểm {s}/100.", "Score {s}/100."), "capped": ("Giới hạn hạng", "Grade cap"),
    "s3": ("CHỈ SỐ CHÍNH", "KEY METRICS"), "metric": ("Chỉ số", "Metric"), "value": ("Giá trị", "Value"), "source": ("Nguồn", "Source"),
    "median6": ("trung vị 6 tháng trọn gần nhất, khác bình quân ở mục 3", "median of last 6 full months, differs from the averages in section 3"),
    "m_bank": ("Tiền vào ngân hàng TB tháng", "Avg. monthly bank inflow"),
    "m_self": ("Tự kê chưa khớp ngân hàng", "Self-reported, not matched"),
    "m_ncf": ("TB tháng: tiền vào NH trừ tổng chi", "Avg. month: bank inflow less all outflows"),
    "m_trend": ("Xu hướng doanh thu/tháng", "Revenue trend / month"), "m_top": ("Tập trung khách hàng lớn nhất", "Top customer share"),
    "m_ig": ("Kiểm tra toàn vẹn", "Integrity checks"),
    "src_bank": ("Sao kê", "Bank stmt"), "src_ledger": ("Sổ tự ghi", "Ledger"), "see31": ("Xem 3.1", "See 3.1"), "src_see24": ("Xem 2.4", "See 2.4"),
    "m_warn": ("Tháng sổ vượt 1,30 lần ngân hàng", "Months ledger > 1.30x bank"), "see22": ("Xem 2.2", "See 2.2"),
    "ig_sum": ("{p} đạt, {w} cảnh báo, {n} không áp dụng", "{p} pass, {w} warn, {n} n/a"),
    "s4": ("YẾU TỐ CHÍNH", "TOP FACTORS"), "s5": ("ĐIỀU GÌ LÀM ĐỔI HẠNG", "WHAT WOULD CHANGE THE GRADE"),
    "no_up": ("Không có điều kiện lên hạng khi còn điều kiện loại trực tiếp.", "No upgrade path while a knock-out condition applies."),
    "no_down": ("Không áp dụng.", "Not applicable."),
    "s6": ("ĐỘ PHỦ NGUỒN DỮ LIỆU", "EVIDENCE COVERAGE"), "months": ("Số tháng", "Months"),
    "share": ("Tỷ trọng doanh thu", "Share of revenue"), "status": ("Trạng thái", "Status"), "verif": ("Xác minh", "Verification"),
    "cic_row": ("Báo cáo CIC", "CIC report"), "cic_file": ("1 tệp", "1 file"), "none_short": ("Không có", "None"),
    "st_linked": ("Đã kết nối", "Linked"), "st_partial": ("Một phần", "Partial"), "st_self": ("Tự kê khai", "Self-reported"),
    "st_owner_up": ("Chủ hộ tải lên", "Owner-uploaded"),
    "v_bank": ("Dùng để tính hạn mức", "Used for the limit"), "v_ext": ("Nguồn bên ngoài, không tính hạn mức", "External, not used for limit"),
    "v_self": ("Không dùng để tính hạn mức", "Not used for limit"),
    "v_cic": ("Chưa đối chiếu trực tiếp với CIC", "Not checked with CIC directly"),
    "dc": ("Kiểm soát tài liệu", "Document control"), "dc_id": ("Mã báo cáo / phiên bản", "Report ID / version"),
    "dc_cut": ("Ngày chốt dữ liệu", "Data cut-off"), "dc_sup": ("Thay thế bản", "Supersedes"),
    "dc_first": ("Không (bản đầu tiên)", "None (first issue)"), "dc_cons": ("Mã đồng ý của chủ hộ", "Owner consent ID"),
    "dc_hash": ("Mã băm nội dung (SHA-256)", "Content hash (SHA-256)"), "dc_method": ("Phiên bản phương pháp", "Methodology version"),
    "planned": ("TÍNH NĂNG DỰ KIẾN", "PLANNED FEATURE"),
    "sig_t": ("Ký số bởi tổ chức phát hành qua CA được cấp phép", "Digital signature by the issuer via a licensed CA"),
    "sig_b": ("Chữ ký PAdES-B-LTA, chứng thư tổ chức và dấu thời gian. Chưa áp dụng ở phiên bản này: tài liệu chưa được ký số.",
              "PAdES-B-LTA signature with an organisation certificate and trusted timestamp. Not yet applied: this document is not digitally signed."),
    "foot1": ("Không phải báo cáo kiểm toán, không phải báo cáo CIC. Bằng chứng bổ trợ cho thẩm định của ngân hàng. Xem mục 4.3.",
              "Not an audit report and not a CIC report. Supplementary evidence for the lender's own appraisal. See 4.3."),
    "foot2": ("Bản sao chỉ có giá trị khi xác minh trực tuyến.", "A copy is valid only when checked online."),
    "p2": ("BẰNG CHỨNG TÀI CHÍNH VÀ ĐỐI SOÁT", "FINANCIAL EVIDENCE AND RECONCILIATION"),
    "summary": ("TÓM TẮT CHO CÁN BỘ TÍN DỤNG", "ANALYST SUMMARY"),
    "s21": ("DOANH THU THEO THÁNG VÀ NGUỒN", "MONTHLY REVENUE BY SOURCE"), "mvnd": ("triệu đồng", "million VND"),
    "lg_bank": ("Tiền vào ngân hàng", "Bank inflow"), "lg_ext": ("Nguồn ngoài khác", "Other verified"),
    "lg_self": ("Tự kê khai", "Self-reported"),
    "s22": ("MA TRẬN ĐỐI SOÁT", "RECONCILIATION MATRIX"), "month": ("Tháng", "Month"), "c_bank": ("Ngân hàng", "Bank inflow"),
    "c_ext": ("Nguồn ngoài", "Other verif."), "c_self": ("Tự kê", "Self-rep."), "c_excl": ("Loại trừ", "Excluded"),
    "c_led": ("Sổ", "Ledger"), "c_ratio": ("Sổ/NH", "Ledger/bank"), "c_match": ("Khớp NH", "Matched"),
    "ok": ("Đạt", "OK"), "warn": ("Cảnh báo", "Warn"), "total": ("Tổng", "Total"), "partial": ("đến ngày", "to date"),
    "rule": ("Quy tắc: Cảnh báo khi Sổ/NH > {r} lần hoặc không có tiền vào ngân hàng. Khớp NH là phần tự kê đã khớp giao dịch ngân hàng, "
             "không bao giờ vượt tiền vào. Sổ = Ngân hàng + Nguồn ngoài + Tự kê + Loại trừ. Đơn vị: nghìn đồng.",
             "Rule: Warn when ledger/bank > {r}x or there is no bank inflow. Matched is self-reported revenue matched to bank "
             "transactions and never exceeds bank inflow. Ledger = Bank + Other verified + Self-reported + Excluded. Amounts in thousand VND."),
    "decl": ("Doanh thu kê khai thuế 12 tháng", "Declared tax revenue (12 months)"),
    "decl_ratio": ("Tiền vào ngân hàng / kê khai = {b} lần. Phép kiểm tra IG15 (mục 3.1) so doanh thu sổ trong cửa sổ chấm điểm với tờ khai. "
                   "IG15 đạt nghĩa là sổ khớp tờ khai, không có nghĩa là doanh thu đã qua ngân hàng.",
                   "Bank inflow / declared = {b}x. Check IG15 (section 3.1) compares ledger revenue in the scoring window with the filing. "
                   "IG15 passing means the ledger agrees with the filing, not that revenue went through the bank."),
    "s23": ("DÒNG TIỀN VÀ NGHĨA VỤ NỢ", "CASH FLOW AND OBLIGATIONS"),
    "cf_bank": ("Tiền vào ngân hàng (12 tháng)", "Bank inflows (12 mo)"), "cf_out": ("Tổng chi (12 tháng)", "Total outflows (12 mo)"),
    "cf_net": ("Tiền vào ngân hàng trừ tổng chi", "Bank inflows less total outflows"),
    "cf_net_m": ("Bình quân mỗi tháng có dữ liệu ({n} tháng)", "Average per month with data ({n} months)"),
    "cf_self_m": ("Tự kê đã khớp giao dịch ngân hàng", "Self-reported matched to bank"),
    "cf_debt": ("Trả nợ hiện có/tháng", "Existing debt service / month"), "cf_buf": ("Số dư đệm (tháng chi phí)", "Cash buffer (months of costs)"),
    "s24": ("MỨC ĐỘ TẬP TRUNG", "CONCENTRATION"), "cust": ("Khách hàng", "Customer"), "supp": ("Nhà cung cấp", "Supplier"),
    "withheld": ("Tên đối tác được ẩn để bảo vệ dữ liệu cá nhân.", "Counterparty names are withheld to protect personal data."),
    "p3": ("KIỂM TRA TOÀN VẸN VÀ RỦI RO", "INTEGRITY AND RISK CHECKS"),
    "s31": ("CÁC PHÉP KIỂM TRA TOÀN VẸN", "INTEGRITY CHECKS"), "rule_c": ("Quy tắc", "Rule"), "result": ("Kết quả", "Result"),
    "thr": ("Ngưỡng", "Threshold"), "pass": ("Đạt", "Pass"), "fail": ("Cảnh báo", "Warn"), "nap": ("Không áp dụng", "n/a"),
    "na_reason": ("Không áp dụng: dữ liệu không đủ điều kiện để chạy phép kiểm tra này.",
                  "n/a: the data does not meet the conditions to run these checks."),
    "na_why": ({"IG07": "cần siêu dữ liệu tệp sao kê gốc (nhà phát hành, ngày tạo); dự kiến thu thập khi tải tệp lên.",
                "IG11": "phép thử Benford chỉ chạy trên doanh thu không qua ngân hàng, cần ít nhất 100 giao dịch trải rộng 2 bậc độ lớn.",
                "IG17": "cần sổ quản lý chứng từ gốc (bảng Document) để phát hiện tệp trùng; chưa thu thập.",
                "IG20": "cần trạng thái hóa đơn điện tử từ GDT (hủy, thay thế); chưa có kết nối GDT.",
                "IG21": "cần siêu dữ liệu sao kê để so số dư đầu kỳ và cuối kỳ; chưa thu thập."},
               {"IG07": "needs metadata of the original statement file (producer, creation date); planned at upload.",
                "IG11": "the Benford test runs only on non-bank revenue and needs at least 100 transactions spanning 2 orders of magnitude.",
                "IG17": "needs a source-document register to detect duplicate files; not captured yet.",
                "IG20": "needs e-invoice status from GDT (cancelled, replaced); no GDT connection yet.",
                "IG21": "needs statement metadata to compare opening and closing balances; not captured yet."}),
    "s32": ("BÁO CÁO CIC", "CIC REPORT"), "cic_label": ("Báo cáo CIC: chủ hộ tải lên, chưa đối chiếu trực tiếp với CIC",
                                                     "CIC report: owner-uploaded, not verified with CIC"),
    "cic_manual": ("Thông tin CIC do chủ hộ tự nhập, chưa đối chiếu với CIC", "CIC data entered by the owner, not verified with CIC"),
    "cic_assisted": ("Tra cứu CIC hỗ trợ có đồng ý của chủ hộ", "Assisted CIC check with the owner's consent"),
    "cic_none": ("Chưa có báo cáo CIC. Ngân hàng tự tra cứu CIC theo quy định.", "No CIC report. The bank performs its own CIC check."),
    "cic_date": ("Ngày báo cáo", "Report date"), "cic_group": ("Nhóm nợ", "Debt group"), "cic_lenders": ("Số tổ chức cho vay", "Lenders"),
    "cic_out": ("Tổng dư nợ", "Total outstanding"), "cic_svc": ("Trả nợ hằng tháng", "Monthly debt service"),
    "cic_bad": ("Nợ xấu 5 năm", "Bad debt in 5 years"), "cic_bonus": ("Điểm cộng", "Bonus points"), "cic_file_hash": ("SHA-256 tệp", "File SHA-256"),
    "cic_st": ({"verified": "Đã đọc từ tệp tải lên", "self_reported": "Chủ hộ tự nhập", "stale": "Quá hạn"},
               {"verified": "Parsed from uploaded file", "self_reported": "Self-reported", "stale": "Stale"}),
    "yes": ("Có", "Yes"), "no": ("Không", "No"),
    "s33": ("BẤT THƯỜNG VÀ GHI CHÚ", "ANOMALIES AND NOTES"), "no_flags": ("Không có cảnh báo trọng yếu.", "No material flags."),
    "s34": ("ĐIỂM THEO TRỤ CỘT", "PILLAR SCORES"), "pillar": ("Trụ cột", "Pillar"), "score": ("Điểm", "Score"), "weight": ("Trọng số", "Weight"),
    "p4": ("PHỤ LỤC: PHƯƠNG PHÁP, PHẠM VI VÀ XÁC NHẬN", "APPENDIX: METHODOLOGY, SCOPE AND CONFIRMATION"),
    "s41": ("PHƯƠNG PHÁP VÀ ĐỊNH NGHĨA HẠNG", "METHODOLOGY AND GRADE DEFINITIONS"),
    "s42": ("SỔ ĐĂNG KÝ BẰNG CHỨNG", "EVIDENCE REGISTER"), "tier": ("Hạng BC", "Tier"), "tx": ("Số GD", "Tx"),
    "ledger_head": ("Mã băm đầu chuỗi sổ cái", "Ledger hash-chain head"), "tx_all": ("Tổng số giao dịch trong sổ, mọi thời điểm, gồm cả giao dịch trước cửa sổ 12 tháng và giao dịch chi",
               "Ledger transactions, all time, including those before the 12-month window and outflows"),
    "window": ("doanh thu trong cửa sổ 12 tháng", "revenue in the 12-month window"),
    "c_excl_long": ("Loại trừ do kiểm tra toàn vẹn", "Excluded by integrity checks"),
    "w_base": ("TS gốc", "Base wt."), "w_avg": ("TS bình quân", "Avg. wt. applied"),
    "params": ("Mã băm tham số mô hình", "Model parameter hash"), "imports": ("Lần nhập dữ liệu gần nhất", "Recent imports"),
    "s43": ("PHẠM VI VÀ GIỚI HẠN", "SCOPE AND LIMITATIONS"),
    "s44": ("XÁC NHẬN VÀ ĐỒNG Ý CỦA CHỦ HỘ", "OWNER CONFIRMATION AND CONSENT"),
    "rep_ok": ("Chủ hộ đã xác nhận cam kết phiên bản {v} lúc {at}. Bản tiếng Việt là bản gốc.",
               "The owner confirmed representation version {v} at {at}. The Vietnamese text is the original."),
    "rep_missing": ("Chưa có cam kết của chủ hộ.", "Owner representation missing."),
    "consent_line": ("Mã đồng ý {id}, ghi nhận lúc {at}, điều khoản {v}, địa chỉ IP lưu dưới dạng mã băm.",
                     "Consent {id}, recorded at {at}, terms {v}, IP address stored as a hash only."),
    "bank_consent": ("Đồng ý chia sẻ với ngân hàng số {id}, phạm vi: {sc}, hết hạn {exp}. Chủ hộ có thể thu hồi bất cứ lúc nào.",
                     "Bank data-sharing consent no. {id}, scope: {sc}, expires {exp}. The owner may revoke it at any time."),
    "s45": ("NHÀ PHÁT HÀNH VÀ XÁC MINH", "ISSUER AND VERIFICATION"),
    "iss_name": ("Pháp nhân phát hành", "Issuing entity"), "iss_tax": ("Mã số thuế nhà phát hành", "Issuer tax code"),
    "iss_addr": ("Địa chỉ", "Address"), "iss_contact": ("Liên hệ", "Contact"),
    "verify_how": ("Cách xác minh: quét mã QR hoặc mở địa chỉ bên dưới để xem trạng thái (còn hiệu lực, hết hạn, thu hồi, đã thay thế), "
                   "bên nhận bản sao và ngày phát hành. Tải tệp PDF này lên trang xác minh để so khớp SHA-256 của chính tệp với mã đã "
                   "đăng ký lúc phát hành. Mã băm chỉ chứng minh tệp không bị sửa sau khi phát hành, không chứng minh dữ liệu là thật.",
                   "How to verify: scan the QR code or open the address below to see status (valid, expired, revoked, superseded), "
                   "the copy recipient and issue date. Upload this PDF on the verification page to compare the SHA-256 of the file itself "
                   "with the hash registered at issuance. A hash proves the file was not altered after issue, not that the data is true."),
    "history": ("Lịch sử phiên bản", "Version history"),
}

METHOD = {
    "vi": [
        "Hạng bằng chứng (tham khảo chuẩn mực ISA/VSA 500, 505; đây không phải kiểm toán): A kết nối trực tiếp ngân hàng (1,00), hóa đơn điện tử đã tra cứu GDT (0,95); B+ tờ khai thuế được chấp nhận (0,85); B sao kê tải lên (0,80), POS (0,75); B- sao kê có cảnh báo toàn vẹn (0,60); C+ hóa đơn XML chưa xác minh (0,70); C bảng tính (0,50); D ảnh (0,30), nhập tay (0,20).",
        "Điểm bằng chứng E = 100 x (0,35R + 0,25 min(1, C/0,8) + 0,20X + 0,10T) / 0,90. Độ phủ sao kê dưới 40% thì E tối đa 50.",
        "Điểm tài chính F = 30% khả năng trả nợ + 20% ổn định + 15% lịch sử và đa dạng hóa + 15% thuế và tuân thủ + 20% hành vi (tổng 100%).",
        "Điểm tổng hợp S = (0,65F + 0,35E) x (0,6 + 0,4I), I là hệ số toàn vẹn (1 trừ phạt cảnh báo). Hạng: A từ 80, B 65 đến 79, C 50 đến 64, D 35 đến 49, E dưới 35 hoặc dưới 3 tháng dữ liệu. Hạng là thứ tự rủi ro, chưa hiệu chỉnh xác suất vỡ nợ.",
        "Hạn mức = min(L_rev, L_ann, L_DSCR, L_first) x H(E) x hệ số hạng x (0,6 + 0,4I), làm tròn xuống triệu, trần thí điểm {cap}. Trong đó Rv là trung vị tiền vào ngân hàng mỗi tháng của 6 tháng trọn gần nhất; NCF là trung vị (tiền vào ngân hàng trừ chi phí hoạt động) của cùng 6 tháng; L_rev = 3 x Rv; L_ann = 30% tiền vào ngân hàng 12 tháng (trần theo năm); L_first = 15% tiền vào ngân hàng 12 tháng (trần cho khoản vay đầu tiên); L_DSCR là số tiền vay {n} tháng có khoản trả góp không vượt NCF / 1,25 trừ nợ hiện có. H(E) là hệ số chiết khấu theo điểm bằng chứng: 1,00 khi E từ 80, 0,80 khi E 60 đến 79, 0,50 khi E 40 đến 59, 0 khi E dưới 40. Doanh thu tự kê khai không dùng để tính hạn mức.",
        "Trọng số trong sổ đăng ký bằng chứng (mục 4.2) là trọng số bình quân thực tế của từng nguồn: bằng trọng số gốc ở trên, cộng thêm khi giao dịch khớp với ngân hàng hoặc hóa đơn, trừ đi khi có cảnh báo toàn vẹn.",
    ],
    "en": [
        "Evidence tiers (with reference to ISA/VSA 500 and 505; this is not an audit): A direct bank connection (1.00), GDT-verified e-invoice (0.95); B+ accepted tax filing (0.85); B uploaded statement (0.80), POS (0.75); B- statement with an integrity warning (0.60); C+ unverified e-invoice XML (0.70); C spreadsheet (0.50); D photo (0.30), manual entry (0.20).",
        "Evidence score E = 100 x (0.35R + 0.25 min(1, C/0.8) + 0.20X + 0.10T) / 0.90. Bank coverage below 40% caps E at 50.",
        "Financial score F = 30% capacity + 20% stability + 15% history and diversification + 15% tax and compliance + 20% conduct (total 100%).",
        "Overall score S = (0.65F + 0.35E) x (0.6 + 0.4I), where I is the integrity multiplier (1 minus warning penalties). Grades: A 80 or more, B 65 to 79, C 50 to 64, D 35 to 49, E below 35 or under 3 months of data. Grades rank-order risk and are not a calibrated probability of default.",
        "Limit = min(L_rev, L_ann, L_DSCR, L_first) x H(E) x grade factor x (0.6 + 0.4I), floored to the million, pilot cap {cap}. Rv is the median monthly bank inflow over the last 6 full months; NCF is the median of (bank inflow minus operating costs) over the same months; L_rev = 3 x Rv; L_ann = 30% of 12-month bank inflow (annual cap); L_first = 15% of 12-month bank inflow (first-loan cap); L_DSCR is the {n}-month loan whose instalment fits within NCF / 1.25 less existing debt service. H(E) is the evidence haircut: 1.00 for E of 80 or more, 0.80 for E 60 to 79, 0.50 for E 40 to 59, 0 below 40. Self-reported revenue is never used to size the limit.",
        "Weights in the evidence register (section 4.2) are the average weight actually applied to each source: the base weight above, raised when transactions match bank or invoice records and lowered when an integrity warning applies.",
    ],
}
SCOPE = {"vi": {"passport": "hộ chiếu tín dụng", "monthly": "thu chi theo tháng", "health": "sức khỏe tài chính", "stress": "thử sức chịu tải khoản vay"},
         "en": {"passport": "credit passport", "monthly": "monthly cash flow", "health": "financial health", "stress": "loan stress test"}}


def sentence(x: str) -> str:
    if not x.isupper():
        return x
    out = x.capitalize()
    for w in ("CIC", "GDT", "POS", "VND"):
        out = out.replace(w.lower(), w).replace(w.capitalize(), w)
    return out


def _dt(iso, lang):
    if not iso:
        return "-"
    return f"{_d(iso, lang)} {iso[11:16]} UTC"


def _d(iso, lang):
    if not iso:
        return "-"
    y, m, d = iso[:10].split("-")
    if lang == "vi":
        return f"{d}/{m}/{y}"
    mon = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(m) - 1]
    return f"{int(d)} {mon} {y}"


def confidence(p) -> tuple[str, float]:
    """Mức tin cậy theo điểm bằng chứng E (cùng thang với mục 3.4); tỷ lệ % lấy từ bảng độ phủ (mục 6)."""
    m = p.get("metrics") or {}
    ext = m.get("external_revenue_share_pct")
    if ext is None:
        ext = m.get("ab_share_pct", 0)
    e = p.get("evidence_score") or 0
    return ("high" if e >= 80 else "medium" if e >= 60 else "low"), round(ext)


def analyst_summary(p, lang) -> str:
    """Tóm tắt bằng lời, sinh từ chính các con số trong payload."""
    m, rc = p["metrics"], p["assurance"]["reconciliation"]
    months = rc["months"]
    n_full = m.get("data_months_in_window", m.get("months_of_data"))
    warn = rc["warn_months"]
    bank, selfr = m["bank_verified_revenue_12m"], m.get("self_reported_unmatched_12m", m["self_reported_revenue_12m"])
    tr = m.get("trend_pct_per_month") or 0
    debt = p["limit_calc"]["existing_debt_service"]
    lim = p["suggested_limit"]
    if lang == "vi":
        trend = "tăng" if tr > 0.5 else "giảm" if tr < -0.5 else "đi ngang"
        s = (f"{p['business']['name']} có tiền vào ngân hàng {money(bank, lang)} đồng trong kỳ ({n_full} tháng có dữ liệu), "
             f"xu hướng {trend} ({num(tr, lang, 1)}%/tháng). ")
        if not bank:
            s += "Không có tiền vào ngân hàng để đối chứng doanh thu tự kê khai. "
        elif warn:
            s += (f"Doanh thu tự kê khai {money(selfr, lang)} đồng chưa được đối chứng với ngân hàng; sổ vượt tiền vào ngân hàng hơn "
                  f"{num(rc['ratio_warn'], lang, 2)} lần ở {warn} tháng. Phần này không được dùng để tính hạn mức. ")
        else:
            s += f"Doanh thu sổ khớp tiền vào ngân hàng trong ngưỡng {num(rc['ratio_warn'], lang, 2)} lần ở mọi tháng. "
        s += f"Nghĩa vụ trả nợ hiện có {money(debt, lang)} đồng/tháng. "
        s += (f"Gợi ý: cân nhắc cho vay trên dòng tiền đã qua ngân hàng, hạn mức gợi ý {money(lim, lang)} đồng." if lim else
              "Chưa đủ điều kiện gợi ý hạn mức với dữ liệu hiện có.")
    else:
        trend = "an upward" if tr > 0.5 else "a downward" if tr < -0.5 else "a flat"
        s = (f"{p['business']['name']} received {money(bank, lang)} VND of bank inflows in the period ({n_full} months with data), with {trend} trend ({num(tr, lang, 1)}% per month). ")
        if not bank:
            s += "There are no bank inflows to corroborate self-reported revenue. "
        elif warn:
            s += (f"Self-reported revenue of {money(selfr, lang)} VND is not matched to bank records; the ledger exceeds bank inflow by "
                  f"more than {num(rc['ratio_warn'], lang, 2)}x in {warn} month(s). This excess is excluded from the suggested limit. ")
        else:
            s += f"Ledger revenue stays within {num(rc['ratio_warn'], lang, 2)}x of bank inflow in every month. "
        s += f"Existing debt service is {money(debt, lang)} VND per month. "
        s += (f"Suggested condition: lend on bank-verified cash flow only; suggested limit {money(lim, lang)} VND." if lim else
              "The data does not yet support a suggested limit.")
    return s


def render(p: dict, lang: str = "vi", consent: dict | None = None) -> bytes:
    from fpdf import FPDF
    import segno
    from .passport import assert_footing, LIMIT_CAP

    assert_footing(p)
    lang = norm_lang(lang)
    li, lo = (0, 1) if lang == "vi" else (1, 0)

    def L(k):
        return LB[k][li]

    def L2(k):
        return LB[k][lo]

    doc = p["document"]
    iss = p.get("issuance") or {}
    verify_url = iss.get("verify_url") or doc["verify_url"]
    foot_url = verify_url.split("://", 1)[-1]
    cur = "đ" if lang == "vi" else "VND"
    m, lc, ev = p["metrics"], p["limit_calc"], p["evidence"]
    rc = p["assurance"]["reconciliation"]
    first = m.get("data_first_month")
    # chỉ in các tháng từ tháng đầu tiên có dữ liệu (không in hàng 0 trước khi bắt đầu ghi sổ)
    months = [r for r in rc["months"] if first and r["month"] >= first] or rc["months"]
    n_data = m.get("data_months_in_window", m["months_of_data"])
    seen: list[str] = []

    def vnd(v):
        return f"{money(v, lang)} {cur}" if v is not None else "-"

    def pct(v, d=1):
        return f"{num(v, lang, d)}%" if v is not None else "-"

    pe = p.get("period") or {}
    head_meta = f"{doc['id']} · v{doc.get('version', '1.0')} · {_d(doc['issued_at'], lang)}"
    recip = iss.get("recipient")
    wm = (f"{L('issued_to').upper()}: {recip.upper()} · {doc['id']}" if recip else doc["id"])

    class PDF(FPDF):
        def cell(self, w=None, h=None, text="", *a, **k):
            seen.append(str(text))
            return super().cell(w, h, text, *a, **k)

        def multi_cell(self, w, h=None, text="", *a, **k):
            seen.append(str(text))
            if not a:
                k.setdefault("align", "L")
            return super().multi_cell(w, h, text, *a, **k)

        def header(self):
            # watermark chéo nhạt ở mọi trang, vẽ trước nội dung
            with self.local_context(fill_opacity=0.06, text_color=NAVY):
                self.set_font("bv", "B", 30)
                with self.rotation(32, self.w / 2, self.h / 2):
                    tw = self.get_string_width(wm)
                    for dy in (-70, 0, 70):
                        self.text(self.w / 2 - tw / 2, self.h / 2 + dy, wm)
            if self.page_no() == 1:
                return
            self.set_fill_color(*NAVY)
            self.rect(0, 0, self.w, 20, "F")
            if LOGO.exists():
                self.image(str(LOGO), 15, 4.5, 11, 11)
            self.set_xy(29, 4.5)
            self.set_text_color(255, 255, 255)
            self.set_font("bv", "B", 10.5)
            self.cell(166, 5.5, page_title.get(self.page_no(), (L("p4"), L2("p4")))[0])
            self.set_xy(29, 11)
            self.set_font("bv", "", 7)
            self.set_text_color(*PALE)
            self.cell(90, 4, page_title.get(self.page_no(), (L("p4"), L2("p4")))[1])
            self.set_xy(105, 11)
            self.set_font("bv", "", 6.8)
            self.set_text_color(255, 255, 255)
            self.cell(90, 4, f"{head_meta} · {L('page')} {self.page_no()}/{{nb}}", align="R")
            self.set_y(26)

        def footer(self):
            self.set_y(-15)
            self.set_draw_color(*LINE)
            self.set_line_width(0.2)
            self.line(15, self.get_y(), self.w - 15, self.get_y())
            y = self.get_y() + 1
            self.set_font("bv", "", 5.8)
            self.set_text_color(*GREY)
            self.set_xy(15, y)
            self.cell(132, 3.2, L("foot1"))
            self.set_xy(147, y)
            self.set_font("bv", "B", 6.2)
            self.cell(48, 3.2, f"{L('page')} {self.page_no()}/{{nb}}", align="R")
            self.set_font("bv", "", 5.8)
            self.set_xy(15, y + 3.4)
            self.cell(132, 3.2, L2("foot1"))
            self.set_xy(15, y + 6.8)
            self.cell(100, 3.2, L("foot2"))
            self.set_xy(95, y + 6.8)
            self.cell(100, 3.2, foot_url, align="R", link=verify_url)
            self.set_xy(15, y + 10.4)
            self.set_font("bv", "", 3.2)
            self.set_text_color(*PALE)
            micro = f"TRUSTLEDGER {doc['id']} {doc['sha256']} "
            self.cell(self.w - 30, 1.8, (micro * 3)[:220])

    page_title = {2: (L("p2"), L2("p2")), 3: (L("p3"), L2("p3"))}
    pdf = PDF(format="A4", unit="mm")
    pdf.set_title(f"TrustLedger {L('title')} {doc['id']}")
    pdf.set_author("TrustLedger")
    pdf.set_subject(L("title"))
    pdf.set_creator("TrustLedger")
    pdf.set_lang("vi-VN" if lang == "vi" else "en-US")
    pdf.add_font("bv", "", str(FONTS / "BeVietnamPro-Regular.ttf"))
    pdf.add_font("bv", "B", str(FONTS / "BeVietnamPro-Bold.ttf"))
    pdf.set_margins(15, 14, 15)
    pdf.set_auto_page_break(True, 18)
    pdf.alias_nb_pages()
    W = 180

    def font(size, bold=False, color=INK):
        pdf.set_font("bv", "B" if bold else "", size)
        pdf.set_text_color(*color)

    def section(num_, key, gap=3.0):
        if pdf.get_y() > pdf.h - 45:
            pdf.add_page()
        pdf.ln(gap)
        y = pdf.get_y()
        font(9.5, True, BLUE)
        pdf.set_xy(15, y)
        title = f"{num_} {L(key)}" if num_ else L(key)
        pdf.cell(130, 5.5, title)
        font(6.8, False, GREY)
        pdf.set_xy(130, y + 0.6)
        pdf.cell(65, 5, sentence(L2(key)), align="R")
        pdf.set_draw_color(*LINE)
        pdf.set_line_width(0.3)
        pdf.line(15, y + 6.2, 195, y + 6.2)
        pdf.set_y(y + 8)

    def label(x, y, k, w, value, sub=None, sub_color=AMBER):
        pdf.set_xy(x, y)
        font(6.4, False, GREY)
        pdf.cell(w, 3, L(k))
        pdf.set_xy(x, y + 3)
        font(5.6, False, (150, 160, 180))
        pdf.cell(w, 2.8, L2(k))
        pdf.set_xy(x, y + 6.2)
        font(8.6, True, INK)
        pdf.cell(w, 4.4, str(value)[:44])
        if sub:
            pdf.set_xy(x, y + 10.6)
            font(6.2, True, sub_color)
            pdf.cell(w, 3, sub)

    def table(headers, widths, rows, aligns=None, fs=7.0, rh=5.0, bold_last=False, colors=None):
        aligns = aligns or ["L"] + ["R"] * (len(headers) - 1)
        font(fs, True, NAVY)
        pdf.set_fill_color(*TINT)
        for h, w, a in zip(headers, widths, aligns):
            pdf.cell(w, rh + 0.6, h, align=a, fill=True)
        pdf.ln()
        pdf.set_draw_color(*LINE)
        pdf.set_line_width(0.15)
        for n, r in enumerate(rows):
            if pdf.get_y() > pdf.h - 24:
                pdf.add_page()
            last = bold_last and n == len(rows) - 1
            for j, (v, w, a) in enumerate(zip(r, widths, aligns)):
                col = (colors[n][j] if colors and colors[n] and colors[n][j] else INK)
                font(fs, last or (colors is not None and colors[n] is not None and colors[n][j] is not None), col)
                pdf.cell(w, rh, str(v), border="B", align=a)
            pdf.ln()

    def para(text, size=7.4, color=INK, h=3.8, w=W, x=15):
        pdf.set_x(x)
        font(size, False, color)
        pdf.multi_cell(w, h, text, new_x="LMARGIN", new_y="NEXT")

    # ======================= PAGE 1: executive summary =======================
    pdf.add_page()
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, pdf.w, 34, "F")
    if LOGO.exists():
        pdf.set_fill_color(255, 255, 255)
        pdf.rect(15, 8, 17, 17, "F")
        pdf.image(str(LOGO), 16, 9, 15, 15)
    pdf.set_xy(36, 8.5)
    font(17, True, (255, 255, 255))
    pdf.cell(100, 8, L("title"))
    pdf.set_xy(36, 16.5)
    font(7.4, True, PALE)
    pdf.cell(60, 3.6, L2("title"))
    font(6.4, False, PALE)
    pdf.set_xy(36, 20.3)
    pdf.cell(62, 3.2, L("subtitle"))
    pdf.set_xy(36, 23.6)
    pdf.cell(62, 3.2, L2("subtitle"))
    meta = [(L("report_id"), doc["id"]), (L("version"), doc.get("version", "1.0")),
            (L("issued"), _d(doc["issued_at"], lang)), (L("valid"), _d(doc["valid_until"], lang))]
    for i, (k, v) in enumerate(meta):
        pdf.set_xy(100, 6.5 + i * 4.6)
        font(6.8, False, PALE)
        pdf.cell(18, 4.6, k, align="R")
        font(7.2, True, (255, 255, 255))
        pdf.cell(50, 4.6, " " + v)
    # QR thật trỏ tới /verify/{id}?copy=n (không chứa dữ liệu cá nhân)
    qr = segno.make(verify_url, error="m")
    mat = list(qr.matrix)
    qs = 25
    qx, qy = 172, 4.5
    pdf.set_fill_color(255, 255, 255)
    pdf.rect(qx - 1, qy - 1, qs + 2, qs + 2, "F")
    mod = qs / len(mat)
    pdf.set_fill_color(*NAVY)
    for r_i, row in enumerate(mat):
        for c_i, v in enumerate(row):
            if v:
                pdf.rect(qx + c_i * mod, qy + r_i * mod, mod + 0.02, mod + 0.02, "F")
    pdf.set_fill_color(*BLUE)
    pdf.rect(0, 34, pdf.w, 7, "F")
    pdf.set_xy(15, 35.4)
    font(7.2, True, (255, 255, 255))
    if recip:
        pdf.cell(90, 4.4, f"{L('issued_to')}: {recip} ({L('copy')} #{iss.get('copy_no')})")
    n_months = n_data
    per = f"{months[0]['month']} {L('to')} {months[-1]['month']}" if months else "-"
    pdf.set_xy(95, 35.4)
    font(7.2, False, (255, 255, 255))
    pdf.cell(100, 4.4, f"{L('method')} {p.get('methodology_version')} · {L('period')} {per} ({n_data} {L('months_with_data')})", align="R")
    pdf.set_y(43)

    # 1 Business identity (trường theo CIC)
    b = p["business"]
    section("1", "s1", gap=1)
    y = pdf.get_y()
    pdf.set_fill_color(*TINT)
    pdf.rect(15, y, W, 30, "F")
    na = L("na")
    cw = W / 4
    label(18, y + 2, "name", cw - 4, b.get("name") or na)
    label(18 + cw, y + 2, "tax", cw - 4, b.get("tax_code") or na, None if b.get("mst_verified") else L("gdt_pending"))
    label(18 + 2 * cw, y + 2, "industry", cw - 4, b.get("sector_label") or na)
    label(18 + 3 * cw, y + 2, "reg", cw - 4, b.get("registration_no") or na)
    label(18, y + 16, "owner", cw - 4, b.get("owner_masked") or na)
    label(18 + cw, y + 16, "cccd", cw - 4, b.get("id_masked") or na)
    label(18 + 2 * cw, y + 16, "address", cw - 4, b.get("address") or na)
    label(18 + 3 * cw, y + 16, "data_months", cw - 4, m["months_of_data"])
    pdf.set_y(y + 30)

    # 2 Assessment
    section("2", "s2")
    y = pdf.get_y()
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.3)
    pdf.rect(15, y, W, 41)
    g = p["grade"]
    gc = GRADE_COLORS.get(g, NAVY)
    pdf.set_draw_color(*gc)
    pdf.set_line_width(0.9)
    pdf.rect(19, y + 4, 17, 17)
    pdf.set_xy(19, y + 5.5)
    font(24, True, gc)
    pdf.cell(17, 13, g, align="C")
    pdf.set_xy(39, y + 4.5)
    font(9.5, True, NAVY)
    pdf.cell(24, 5, f"{L('grade')} {g}")
    pdf.set_xy(39, y + 10)
    font(7.4, True, INK)
    pdf.multi_cell(24, 3.4, p.get("grade_label", ""))
    for i, gg in enumerate("ABCDE"):
        pdf.set_fill_color(*(NAVY if gg == g else PALE))
        pdf.rect(19 + i * 9, y + 24, 8.6, 1.8, "F")
        pdf.set_xy(19 + i * 9, y + 26)
        font(6, gg == g, NAVY if gg == g else GREY)
        pdf.cell(8.6, 3, gg, align="C")
    caps = ev.get("caps_binding") if ev.get("caps_binding") is not None else (ev.get("caps_applied") or [])
    pdf.set_xy(19, y + 30)
    font(6.4, False, INK)
    pdf.multi_cell(46, 3, L("score_line").format(s=p["score"]) + (f" {L('capped')}: {caps[0]}" if caps else ""))
    # cột hạn mức
    x2 = 70
    pdf.set_xy(x2, y + 3)
    font(6.6, False, GREY)
    pdf.cell(60, 3.2, L("limit"))
    pdf.set_xy(x2, y + 6.2)
    font(5.8, False, GREY)
    pdf.cell(60, 3, f"{L2('limit')} ({L('limit_note')})")
    pdf.set_xy(x2, y + 9.6)
    font(15, True, NAVY)
    pdf.cell(62, 7, vnd(p["suggested_limit"]))
    pdf.set_xy(x2, y + 17)
    font(6.2, False, GREY)
    pdf.multi_cell(62, 3, L("limit_basis").format(n=lc["tenor"], d=num(lc["min_dscr"], lang, 2)))
    for i, (k, v) in enumerate(((L("bank_rev"), money(m["bank_verified_revenue_12m"], lang)),
                                (L("dscr_limit"), f"{num(lc['dscr'], lang, 2)}x" if lc.get("dscr") else "-"))):
        pdf.set_xy(x2, y + 26 + i * 6)
        font(6.7, False, INK)
        pdf.cell(40, 5, k)
        font(7.6, True, INK)
        pdf.cell(22, 5, v, align="R")
    # cột độ tin cậy
    x3 = 140
    lvl, ab = confidence(p)
    pdf.set_xy(x3, y + 3)
    font(6.6, False, GREY)
    pdf.cell(52, 3.2, L("confidence"))
    pdf.set_xy(x3, y + 6.2)
    font(5.8, False, GREY)
    pdf.cell(52, 3, L2("confidence"))
    pdf.set_xy(x3, y + 9.6)
    font(13, True, NAVY)
    pdf.cell(52, 7, LB["conf"][li][lvl])
    pdf.set_xy(x3, y + 17)
    font(6.4, False, INK)
    pdf.multi_cell(52, 3, L("conf_note").format(p=ab, e=p.get("evidence_score", ev.get("score"))))
    pdf.set_fill_color(*PALE)
    pdf.rect(x3, y + 24.5, 51, 1.8, "F")
    pdf.set_fill_color(*BLUE)
    pdf.rect(x3, y + 24.5, 51 * min(100, ab) / 100, 1.8, "F")
    pdf.set_xy(x3, y + 28)
    font(6, False, GREY)
    pdf.multi_cell(52, 2.9, (p.get("pd_band") or {}).get("label", ""))
    pdf.set_y(y + 41)

    # 3 Key metrics
    section("3", "s3")
    igc = p["integrity"]["checks"]
    n_pass = sum(1 for c in igc if c["result"] == "pass")
    n_fail = sum(1 for c in igc if c["result"] == "fail")
    n_na = sum(1 for c in igc if c["result"] not in ("pass", "fail"))
    km = [(L("m_bank"), money(m["avg_monthly_bank_inflow"], lang), L("src_bank")),
          (L("m_self"), money(m["self_reported_unmatched_12m"], lang), L("src_ledger")),
          (L("m_ncf"), money(m["avg_monthly_bank_net"], lang), L("src_bank")),
          (L("m_trend"), pct(m.get("trend_pct_per_month")), L("src_bank")),
          (L("m_top"), pct(m.get("top1_payer_pct"), 1), L("src_see24")),
          (L("m_warn"), f"{rc['warn_months']} / {n_data}", L("see22"))]
    half = (W - 6) / 2
    ws = [half - 44, 26, 18]
    y = pdf.get_y()
    for col in range(2):
        pdf.set_xy(15 + col * (half + 6), y)
        font(6.8, True, NAVY)
        pdf.set_fill_color(*TINT)
        for h, w, a in zip((L("metric"), L("value"), L("source")), ws, "LRL"):
            pdf.cell(w, 5, (" " if a == "L" else "") + h, align=a, fill=True)
        for i in range(3):
            k, v, s_ = km[col * 3 + i]
            pdf.set_xy(15 + col * (half + 6), y + 5 + i * 5.2)
            font(7, False, INK)
            pdf.cell(ws[0], 5.2, " " + k, border="B")
            font(7.2, True, INK)
            pdf.cell(ws[1], 5.2, v, border="B", align="R")
            font(6.4, False, GREY)
            pdf.cell(ws[2], 5.2, "  " + s_, border="B")
    pdf.set_y(y + 5 + 3 * 5.2)

    # 4 Top factors | 5 What would change the grade
    if pdf.get_y() > pdf.h - 45:
        pdf.add_page()
    pdf.ln(3)
    yh = pdf.get_y()
    for x, k, n_ in ((15, "s4", "4"), (15 + half + 6, "s5", "5")):
        pdf.set_xy(x, yh)
        font(9, True, BLUE)
        pdf.cell(half - 26, 5.5, f"{n_} {L(k)}")
        pdf.set_xy(x, yh + 6.6)
        font(6, False, GREY)
        pdf.cell(half, 5, sentence(L2(k)), align="R")
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.3)
    pdf.line(15, yh + 6.2, 195, yh + 6.2)
    yf = yh + 11
    rcs = [r for r in p.get("reason_codes") or [] if r["polarity"] == "positive"][:3] + \
          [r for r in p.get("reason_codes") or [] if r["polarity"] == "negative"][:3]
    for i, r in enumerate(rcs):
        pdf.set_xy(15, yf + i * 5)
        pos = r["polarity"] == "positive"
        font(8, True, BLUE if pos else AMBER)
        pdf.cell(5, 5, "+" if pos else "-")
        font(7, True, BLUE if pos else AMBER)
        pdf.cell(11, 5, r["code"])
        font(7, False, INK)
        pdf.cell(half - 16, 5, r["text"][:64], border="B")
    gch = p.get("grade_change") or {}
    yy = yf
    for key, col in (("up", BLUE), ("down", AMBER)):
        it = gch.get(key)
        txt = it["text"] if it else (L("no_up") if key == "up" else L("no_down"))
        x = 15 + half + 6
        pdf.set_xy(x + 3, yy + 1.5)
        font(7, False, INK)
        h0 = pdf.get_y()
        pdf.multi_cell(half - 4, 3.5, txt, new_x="LMARGIN", new_y="NEXT")
        h1 = pdf.get_y()
        pdf.set_fill_color(*col)
        pdf.rect(x, yy, 0.9, h1 - h0 + 3, "F")
        yy = h1 + 3
    pdf.set_y(max(yf + max(1, len(rcs)) * 5, yy))

    # 6 Evidence coverage
    section("6", "s6")
    srcm = ev.get("source_months") or {}
    rows, colors, bars = [], [], []
    for s_ in ev["sources"]:
        tier = s_["tier"]
        if s_["kind"] in ("bank", "bank_api"):
            st, vf, c = L("st_linked"), L("v_bank"), BLUE
        elif tier in ("A", "B+", "B", "B-"):
            st, vf, c = L("st_partial"), L("v_ext"), AMBER
        else:
            st, vf, c = L("st_self"), L("v_self"), AMBER
        rows.append((" " + s_["label"][:34], f"{srcm.get(s_['kind'], 0)} / {n_months}", "", st, vf))
        colors.append([None, None, None, c, None])
        bars.append(s_.get("revenue_share_pct", s_["amount_share_pct"]))
    cic = p.get("cic") or {}
    if cic.get("status") not in (None, "none"):
        rows.append((" " + L("cic_row"), L("cic_file"), "", L("st_owner_up") if cic.get("source") != "assisted" else L("st_partial"), L("v_cic")))
        colors.append([None, None, None, AMBER, None])
        bars.append(None)
    ws6 = [48, 16, 50, 24, 42]
    ytab = pdf.get_y()
    table([L("source"), L("months"), L("share"), L("status"), L("verif")], ws6, rows, aligns=["L", "L", "L", "L", "L"],
          fs=6.8, rh=4.8, colors=colors)
    y_after = pdf.get_y()
    for i, v in enumerate(bars):
        yb = ytab + 5.4 + i * 4.8 + 1.9
        if v is None:
            continue
        pdf.set_fill_color(*TINT)
        pdf.rect(15 + 64 + 1, yb, 38, 1.6, "F")
        pdf.set_fill_color(*BLUE)
        pdf.rect(15 + 64 + 1, yb, 38 * min(100, v) / 100, 1.6, "F")
        pdf.set_xy(15 + 64 + 40, yb - 1.5)
        font(5.8, False, GREY)
        pdf.cell(9, 4.6, f"{num(v, lang, 0)}%", align="R")
    pdf.set_y(y_after)

    # Document control + Planned signature
    pdf.ln(2)
    y = pdf.get_y()
    if y > pdf.h - 52:
        pdf.add_page()
        y = pdf.get_y()
    dc = [(L("dc_id"), f"{doc['id']} / {doc.get('version', '1.0')}"), (L("dc_cut"), _d(doc.get("data_cut_off"), lang)),
          (L("dc_sup"), doc.get("supersedes") or L("dc_first")), (L("dc_method"), doc.get("model_version", "")),
          (L("dc_cons"), iss.get("consent_id") or "-"), (L("dc_hash"), f"{doc['sha256'][:24]}...")]
    font(7.2, True, NAVY)
    pdf.set_xy(15, y)
    pdf.cell(100, 4.6, f"{L('dc')} · {L2('dc')}")
    for i, (k, v) in enumerate(dc):
        pdf.set_xy(15, y + 4.6 + i * 4.1)
        font(6.4, False, GREY)
        pdf.cell(38, 4.1, k, border="B")
        font(6.6, True, INK)
        pdf.cell(64, 4.1, v, border="B")
    sx, sw = 124, 71
    pdf.set_draw_color(*BLUE)
    pdf.set_line_width(0.3)
    pdf.set_dash_pattern(dash=1, gap=0.8)
    pdf.rect(sx, y + 2, sw, 27)
    pdf.set_dash_pattern()
    pdf.set_xy(sx + sw - 34, y)
    pdf.set_fill_color(255, 255, 255)
    font(6, True, BLUE)
    pdf.cell(33, 4, L("planned"), align="C", fill=True)
    pdf.set_xy(sx + 3, y + 6)
    font(7.2, True, NAVY)
    pdf.multi_cell(sw - 6, 3.5, L("sig_t"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(sx + 3)
    font(6.2, False, INK)
    pdf.multi_cell(sw - 6, 3, L("sig_b"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(sx + 3)
    font(5.8, False, GREY)
    pdf.multi_cell(sw - 6, 2.8, LB["sig_b"][lo], new_x="LMARGIN", new_y="NEXT")

    # ======================= PAGE 2: evidence and reconciliation =======================
    pdf.add_page()
    section("", "summary", gap=0)
    y = pdf.get_y()
    txt = analyst_summary(p, lang)
    font(7.8, False, INK)
    nl = len(pdf.multi_cell(W - 6, 4, txt, dry_run=True, output="LINES"))
    h = nl * 4 + 5
    pdf.set_fill_color(*TINT)
    pdf.rect(15, y, W, h, "F")
    pdf.set_xy(18, y + 2.5)
    pdf.multi_cell(W - 6, 4, txt, new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(y + h)

    # 2.1 bar chart drawn with rects
    section("2.1", "s21")
    y = pdf.get_y()
    ch = 34
    mx = max([max(r["bank_inflow"], r["other_verified"], r["self_reported"]) for r in months] + [1])
    gw = W / max(1, len(months))
    bw = (gw - 3) / 3
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.15)
    for frac in (0.5, 1.0):
        pdf.line(15, y + ch - ch * frac, 195, y + ch - ch * frac)
        pdf.set_xy(195 - 20, y + ch - ch * frac - 3)
        font(5, False, GREY)
        pdf.cell(20, 3, num(mx * frac / 1e6, lang, 0), align="R")
    for i, r in enumerate(months):
        x = 15 + i * gw + 1.5
        for j, (v, c) in enumerate(((r["bank_inflow"], NAVY), (r["other_verified"], MID), (r["self_reported"], PALE))):
            hh = ch * v / mx
            pdf.set_fill_color(*c)
            if hh > 0:
                pdf.rect(x + j * bw, y + ch - hh, bw - 0.3, hh, "F")
        pdf.set_xy(15 + i * gw, y + ch + 0.5)
        font(5.4, False, GREY)
        pdf.cell(gw, 3, r["month"] + ("*" if r["partial"] else ""), align="C")
    pdf.set_y(y + ch + 4.5)
    x = 15
    for k, c in (("lg_bank", NAVY), ("lg_ext", MID), ("lg_self", PALE)):
        pdf.set_fill_color(*c)
        pdf.rect(x, pdf.get_y() + 0.8, 2.6, 2.6, "F")
        pdf.set_xy(x + 3.5, pdf.get_y())
        font(6.2, False, INK)
        pdf.cell(34, 4, L(k))
        x += 38
    pdf.set_xy(130, pdf.get_y())
    font(6, False, GREY)
    pdf.cell(65, 4, f"{L('mvnd')} · * {L('partial')} {_d(pe.get('period_end'), lang)}", align="R")
    pdf.ln(4)

    # 2.2 reconciliation matrix
    section("2.2", "s22")
    k_ = lambda v: money(round(v / 1000), lang)  # noqa: E731
    rows, colors = [], []
    for r in months:
        ratio = f"{num(r['ledger_to_bank'], lang, 2)}x" if r["ledger_to_bank"] is not None else "-"
        stl = {"ok": L("ok"), "warn": L("warn"), "none": "-"}[r["status"]]
        rows.append((r["month"] + ("*" if r["partial"] else ""), k_(r["bank_inflow"]), k_(r["other_verified"]), k_(r["self_reported"]),
                     k_(r["excluded"]), k_(r["ledger_revenue"]), ratio, k_(r["matched_to_bank"]), stl))
        colors.append([None] * 8 + [BLUE if r["status"] == "ok" else AMBER if r["status"] == "warn" else GREY])
    tot = lambda key: sum(r[key] for r in months)  # noqa: E731
    tb = tot("bank_inflow")
    rows.append((L("total"), k_(tb), k_(tot("other_verified")), k_(tot("self_reported")), k_(tot("excluded")),
                 k_(tot("ledger_revenue")), f"{num(round(tot('ledger_revenue') / tb, 2), lang, 2)}x" if tb else "-",
                 k_(tot("matched_to_bank")), f"{rc['warn_months']} {L('warn')}"))
    colors.append(None)
    table([L("month"), L("c_bank"), L("c_ext"), L("c_self"), L("c_excl"), L("c_led"), L("c_ratio"), L("c_match"), L("status")],
          [17, 22, 20, 21, 17, 22, 18, 21, 22], rows, aligns=list("LRRRRRRRR"), fs=6.6, rh=4.4, bold_last=True, colors=colors)
    pdf.ln(1)
    para(L("rule").format(r=num(rc["ratio_warn"], lang, 2)), 6.2, GREY, 3.2)
    if rc.get("declared_tax_revenue_12m"):
        dt_ = rc["declared_tax_revenue_12m"]
        para(f"{L('decl')}: {vnd(dt_)}. " + L("decl_ratio").format(
            a=num(round(m["revenue_12m"] / dt_, 2), lang, 2), b=num(round(m["bank_verified_revenue_12m"] / dt_, 2), lang, 2)), 6.4, INK, 3.4)

    # 2.3 cash flow and obligations
    section("2.3", "s23")
    exp = m["expense_12m"]
    kv = [(L("cf_bank"), vnd(m["bank_verified_revenue_12m"])), (L("cf_debt"), vnd(lc["existing_debt_service"])),
          (L("cf_out"), vnd(exp)), (L("dscr_limit"), f"{num(lc['dscr'], lang, 2)}x" if lc.get("dscr") else "-"),
          (L("cf_net"), vnd(m["bank_verified_revenue_12m"] - exp)),
          (L("cf_buf"), num(m["cash_buffer_months"], lang, 2) if m.get("cash_buffer_months") is not None else "-"),
          (L("cf_net_m").format(n=n_data), vnd(m["avg_monthly_bank_net"])),
          (L("cf_self_m"), vnd(m.get("self_reported_matched_12m", 0)))]
    y = pdf.get_y()
    for i, (k, v) in enumerate(kv):
        pdf.set_xy(15 + (i % 2) * (half + 6), y + (i // 2) * 5.2)
        font(7.2, False, INK)
        pdf.cell(half - 40, 5.2, k, border="B")
        font(7.4, True, INK)
        pdf.cell(40, 5.2, v, border="B", align="R")
    pdf.set_y(y + 4 * 5.2)

    # 2.4 concentration (ẩn tên)
    section("2.4", "s24")
    ap = p.get("appendix", {})
    y = pdf.get_y()
    for col, (key, hd) in enumerate((("top_customers", L("cust")), ("top_suppliers", L("supp")))):
        pdf.set_xy(15 + col * (half + 6), y)
        font(6.8, True, NAVY)
        pdf.set_fill_color(*TINT)
        pdf.cell(half - 50, 5, " " + hd, fill=True)
        pdf.cell(32, 5, cur, fill=True, align="R")
        pdf.cell(18, 5, "%", fill=True, align="R")
        for i, r in enumerate(ap.get(key, [])[:5]):
            pdf.set_xy(15 + col * (half + 6), y + 5 + i * 4.6)
            font(7, False, INK)
            pdf.cell(half - 50, 4.6, f" {hd} {i + 1}", border="B")
            pdf.cell(32, 4.6, money(r["amount"], lang), border="B", align="R")
            pdf.cell(18, 4.6, num(r["share_pct"], lang, 1), border="B", align="R")
    pdf.set_y(y + 5 + 4.6 * 5 + 1)
    para(L("withheld"), 6.2, GREY, 3.2)

    # ======================= PAGE 3: integrity and risk =======================
    pdf.add_page()
    section("3.1", "s31", gap=0)
    res = {"pass": L("pass"), "fail": L("fail")}
    rows, colors = [], []
    for c in igc:
        r_ = res.get(c["result"], L("nap"))
        rows.append((c["id"], f"{c['name']}"[:58], r_ + (f" ({c['severity']})" if c.get("severity") else ""),
                     "-" if c.get("value") is None else str(c["value"])[:12], str(c.get("threshold") or "-")[:22]))
        colors.append([None, None, BLUE if c["result"] == "pass" else AMBER if c["result"] == "fail" else GREY, None, None])
    table(["ID", L("rule_c"), L("result"), L("value"), L("thr")], [14, 86, 30, 20, 30], rows, aligns=list("LLLRR"), fs=6.6, rh=4.4,
          colors=colors)
    if n_na:
        para(L("na_reason"), 6.2, GREY, 3.2)
        for c in igc:
            if c["result"] not in ("pass", "fail"):
                why = LB["na_why"][li].get(c["id"], c.get("detail") or L("nap"))
                why = why.split(": ", 1)[1] if why.lower().startswith(("n/a:", "không áp dụng:")) else why
                para(f"{c['id']}: {why}", 6.0, GREY, 3.0)

    section("3.2", "s32")
    if cic.get("status") in (None, "none", "pending"):
        para(L("cic_none"), 7.2)
    else:
        src = cic.get("source")
        para(L("cic_label") if src == "upload" else L("cic_manual") if src == "manual" else L("cic_assisted"), 7.4, AMBER, 4)
        yn = lambda v: "-" if v is None else L("yes") if v else L("no")  # noqa: E731
        kv = [(L("cic_date"), _d(cic.get("report_date"), lang)), (L("cic_group"), cic.get("debt_group") or "-"),
              (L("cic_lenders"), cic.get("lenders_count") if cic.get("lenders_count") is not None else "-"),
              (L("cic_out"), vnd(cic.get("total_outstanding"))), (L("cic_svc"), vnd(cic.get("monthly_debt_service"))),
              (L("cic_bad"), yn(cic.get("has_bad_debt_5y"))), (L("cic_bonus"), f"+{cic.get('bonus_points', 0)}"),
              (L("status"), LB["cic_st"][li].get(cic.get("status"), "-"))]
        y = pdf.get_y()
        for i, (k, v) in enumerate(kv):
            pdf.set_xy(15 + (i % 2) * (half + 6), y + (i // 2) * 5)
            font(7, False, GREY)
            pdf.cell(half - 40, 5, k, border="B")
            font(7.2, True, INK)
            pdf.cell(40, 5, str(v), border="B", align="R")
        pdf.set_y(y + 4 * 5)

    section("3.3", "s33")
    notes = list(ev.get("flag_details") or []) + [f"{sg['id']} ({sg['severity']}): {sg['text_bank']}" for sg in p["integrity"].get("signals", [])]
    if len(notes) <= 4:
        for n_ in notes or [L("no_flags")]:
            para("• " + n_, 7, INK, 3.7)
    else:  # nhiều ghi chú: hai cột để trang 3 không tràn sang trang mới
        y0, k = pdf.get_y(), (len(notes) + 1) // 2
        ys = []
        for col, chunk in enumerate((notes[:k], notes[k:])):
            pdf.set_y(y0)
            for n_ in chunk:
                para("• " + n_, 6.6, INK, 3.3, w=half, x=15 + col * (half + 6))
            ys.append(pdf.get_y())
        pdf.set_y(max(ys))

    section("3.4", "s34")
    table([L("pillar"), L("score"), L("weight")], [W - 50, 25, 25],
          [(x_["name"], f"{x_['score']}/{x_['max']}", f"{x_['weight_pct']}%") for x_ in p["pillars"] if x_["key"] != "evidence"]
          + [(L("total") + " F", f"{p['financial_score']}/100", "100%")], fs=6.8, rh=4.6, bold_last=True)
    pdf.ln(1)
    para(f"E = {ev['score']}/100 ({ev.get('level_label', '')}) · I = {num(p.get('integrity_I', 1), lang, 2)} · S = {p['score']}/100"
         + (f" ({L('cic_bonus')} CIC +{cic.get('bonus_points')})" if cic.get("bonus_points") else ""), 6.8, INK, 3.6)

    # ======================= PAGE 4: appendix =======================
    pdf.add_page()
    section("4.1", "s41", gap=0)
    for i, s_ in enumerate(METHOD[lang], 1):
        para(f"{i}. {s_.format(cap=vnd(LIMIT_CAP), n=lc['tenor'])}", 6.6, INK, 3.4)
    para(f"Rv ({L('median6')}) = {vnd(lc['rv_bank'])}; NCF ({L('median6')}) = {vnd(lc['ncf_bank'])}; L_rev = {vnd(lc['l_rev'])}; L_ann = {vnd(lc['l_ann'])}; "
         f"L_DSCR = {vnd(lc['l_dscr'])}; L_first = {vnd(lc['l_first'])}; H = {num(lc['haircut'], lang, 2)}; "
         f"{L('grade')} {g} x {num(lc['grade_factor'], lang, 2)}; I = {num(p.get('integrity_I', 1), lang, 2)}, "
         f"(0.6 + 0.4I) = {num(lc.get('integrity_multiplier', 1), lang, 2)}; "
         f"n = {lc['tenor']}, r = {num(lc['rate'], lang, 1)}%.", 6.6, NAVY, 3.4)

    section("4.2", "s42")
    reg = [(s_["label"], s_["tier"], num(s_.get("base_weight", s_["weight"]), lang, 2), num(s_["weight"], lang, 2), s_["tx_count"],
            pct(s_.get("revenue_share_pct", s_["amount_share_pct"]))) for s_ in ev["sources"]]
    if m.get("excluded_share_pct"):
        reg.append((L("c_excl_long"), "", "0", "0", "", pct(m["excluded_share_pct"])))
    reg.append((L("total") + f" ({L('window')})", "", "", "", sum(s_["tx_count"] for s_ in ev["sources"]),
                pct(sum(s_.get("revenue_share_pct", 0) for s_ in ev["sources"]) + (m.get("excluded_share_pct") or 0))))
    table([L("source"), L("tier"), L("w_base"), L("w_avg"), L("tx"), L("share")], [W - 100, 14, 18, 22, 18, 28], reg,
          fs=6.6, rh=4.4, bold_last=True)
    au = p.get("audit", {})
    para(f"{L('ledger_head')}: {au.get('ledger_hash_head', '')}", 6.2, GREY, 3.2)
    para(f"{L('tx_all')}: {au.get('ledger_tx_count', '-')} · {L('params')}: {p.get('params_hash', '')[:32]}...", 6.2, GREY, 3.2)
    if cic.get("file_sha256"):
        para(f"CIC {L('cic_file_hash')}: {cic['file_sha256']}", 6.2, GREY, 3.2)

    section("4.3", "s43")
    para(p["assurance"].get("scope", ""), 6.8, INK, 3.5)
    for x_ in p["assurance"].get("limitations") or []:
        para("• " + x_, 6.6, INK, 3.4)
    para(t(lang, "legal"), 6.4, GREY, 3.3)

    section("4.4", "s44")
    rp = p["assurance"].get("representation")
    para(L("rep_ok").format(v=rp["version"], at=_dt(rp["at"], lang)) if rp else L("rep_missing"), 6.8, INK, 3.5)
    for i in range(1, 5):
        para(f"{i}. {t('vi', f'rep.{i}')}", 6.4, INK, 3.3)
    if iss.get("consent_id"):
        para(L("consent_line").format(id=iss["consent_id"], at=_dt(iss.get("consent_at"), lang), v=iss.get("consent_version")), 6.6, NAVY, 3.4)
    if consent:
        para(L("bank_consent").format(id=consent.get("id"), sc=", ".join(SCOPE[lang].get(s, s) for s in consent.get("scopes", [])),
                                      exp=_d(consent.get("expires_at"), lang)), 6.6, NAVY, 3.4)

    section("4.5", "s45")
    isr = doc.get("issuer") or {}
    y = pdf.get_y()
    for i, (k, v) in enumerate(((L("iss_name"), isr.get("legal_name", "")), (L("iss_tax"), isr.get("tax_code", "")),
                                (L("iss_addr"), isr.get("address", "")), (L("iss_contact"), isr.get("contact", "")))):
        pdf.set_xy(15, y + i * 4.6)
        font(6.6, False, GREY)
        pdf.cell(38, 4.6, k, border="B")
        font(6.8, True, INK)
        pdf.cell(80, 4.6, v, border="B")
    pdf.set_y(y + 4 * 4.6 + 1.5)
    para(L("verify_how"), 6.6, INK, 3.4, w=W)
    pdf.set_x(15)
    font(7.4, True, BLUE)
    pdf.cell(W, 4.6, verify_url, link=verify_url, new_x="LMARGIN", new_y="NEXT")
    font(6.4, False, GREY)
    pdf.cell(W, 3.6, f"SHA-256 (content): {doc['sha256']}", new_x="LMARGIN", new_y="NEXT")
    vf = p.get("verification") or {}
    if vf.get("previous_versions"):
        para(f"{L('history')}: " + ", ".join(f"{v['id']} ({_d(v['issued_at'], lang)}, {v.get('grade')})" for v in vf["previous_versions"][:5]),
             6.2, GREY, 3.2)

    bad = sorted({f for s_ in seen for f in FORBIDDEN if f in s_})
    if bad:
        raise ExportBlocked([f"forbidden text in PDF: {b_!r}" for b_ in bad])
    return bytes(pdf.output())

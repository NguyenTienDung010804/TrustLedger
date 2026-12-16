"""Xuất PDF hộ chiếu tín dụng (vi/en) bằng fpdf2 thuần Python + phông Be Vietnam Pro (OFL) nhúng sẵn.
Import fpdf/segno trễ (trong hàm) để không làm chậm khởi động lạnh của các API khác."""
from pathlib import Path
from ..i18n import t, money, num, norm_lang

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
NAVY = (16, 42, 84)
TEAL = (13, 148, 136)
GREY = (100, 110, 125)
LIGHT = (241, 245, 249)
LINE = (215, 222, 230)
TIER_COLORS = {"A": (5, 120, 85), "B": (37, 99, 235), "C": (217, 119, 6), "D": (220, 38, 38)}
GRADE_COLORS = {"A": (5, 120, 85), "B": (37, 99, 235), "C": (217, 119, 6), "D": (234, 88, 12), "E": (185, 28, 28)}

L = {
    "vi": {
        "title": "HỘ CHIẾU TÍN DỤNG", "subtitle": "Credit Passport", "doc_id": "Mã tài liệu", "issued": "Ngày phát hành",
        "valid": "Hiệu lực đến", "lang": "Ngôn ngữ", "lang_v": "Tiếng Việt",
        "s_business": "1. Thông tin hộ kinh doanh", "name": "Tên hộ kinh doanh", "tax": "Mã số thuế (MST)",
        "reg": "Số GCN đăng ký HKD", "industry": "Ngành nghề (TT 40/2021)", "owner": "Chủ hộ", "address": "Địa chỉ",
        "na": "Chưa cung cấp",
        "s_result": "2. Kết quả đánh giá", "grade": "Hạng", "overall": "Điểm tổng hợp S", "fin": "Điểm tài chính F",
        "evi": "Điểm bằng chứng E", "limit": "Hạn mức gợi ý", "dscr": "DSCR dự kiến tại hạn mức", "caps": "Giới hạn đã áp dụng",
        "none": "Không có", "formula_s": "S = (0,65 × F + 0,35 × E) × (0,6 + 0,4 × I)",
        "s_metrics": "3. Chỉ số chính (12 tháng)", "rev": "Tổng doanh thu", "rev_w": "Doanh thu sau chiết khấu bằng chứng",
        "med_rev": "Trung vị doanh thu tháng", "exp": "Tổng chi phí", "net": "Dòng tiền thuần", "margin": "Biên lợi nhuận",
        "growth": "Tăng trưởng 3 tháng", "cv": "Độ biến động doanh thu (CV)", "months": "Số tháng có dữ liệu",
        "last": "Ngày dữ liệu gần nhất", "avg_net": "Dòng tiền thuần TB tháng", "anom": "Tỷ lệ giao dịch bất thường",
        "dd": "Sụt giảm lũy kế lớn nhất", "buffer": "Số ngày dự phòng tiền mặt",
        "s_evidence": "4. Cơ cấu bằng chứng", "coverage": "Doanh thu có chứng từ bên ngoài (A/B)", "recon": "Tỷ lệ đối chiếu chéo",
        "s_flags": "5. Cảnh báo", "no_flags": "Không phát hiện cảnh báo trọng yếu.",
        "s_consent": "6. Sự đồng ý chia sẻ dữ liệu", "consent_bank": "Ngân hàng", "consent_scope": "Phạm vi",
        "consent_exp": "Hết hạn", "consent_id": "Mã đồng ý", "revocable": "Chủ hộ có thể thu hồi bất cứ lúc nào.",
        "consent_self": "Tài liệu do chủ hộ tự xuất; việc chia sẻ với tổ chức tín dụng cần sự đồng ý riêng, có thể thu hồi.",
        "s_verify": "7. Xác minh tài liệu", "verify_txt": "Quét mã QR hoặc truy cập địa chỉ dưới đây để kiểm tra tính toàn vẹn và hiệu lực.",
        "sha": "SHA-256 (JSON chuẩn hóa)",
        "s_pillars": "Phụ lục A0. Chi tiết các trụ cột chấm điểm", "pillar": "Trụ cột", "score": "Điểm", "weight": "Tỷ trọng",
        "reason": "Diễn giải", "s_reasons": "Lý do chính",
        "s_monthly": "Phụ lục A1. Thu chi theo tháng và theo hạng bằng chứng", "month": "Tháng", "income": "Thu",
        "expense": "Chi", "netc": "Thuần",
        "s_sources": "Phụ lục A2. Nguồn dữ liệu", "source": "Nguồn", "tier": "Hạng", "w": "Trọng số", "count": "Số GD",
        "share": "Tỷ trọng", "rationale": "Cơ sở đánh giá",
        "s_method": "Phụ lục A3. Phương pháp", "s_top": "Phụ lục A4. Khách hàng và nhà cung cấp lớn (mức độ tập trung)",
        "cust": "Khách hàng", "supp": "Nhà cung cấp", "amount": "Số tiền",
        "s_audit": "Phụ lục A5. Nhật ký kiểm toán", "ledger_head": "Mã băm đầu chuỗi sổ cái", "tx_count": "Số giao dịch",
        "edits": "Số lần sửa danh mục", "imports": "Lần nhập dữ liệu gần nhất",
        "s_legal": "Phụ lục A6. Tuyên bố pháp lý", "page": "Trang", "version": "Phiên bản phương pháp",
        "limit_calc": "Tính hạn mức", "vnd": "đ", "total": "Tổng",
        "s_scope": "1b. Kỳ dữ liệu, phạm vi và mức độ đảm bảo", "period": "Kỳ dữ liệu", "cutoff": "Ngày chốt dữ liệu ngoài",
        "fresh": "Độ mới (ngày)", "stale": "Dữ liệu cũ (> 45 ngày)", "complete": "Độ đầy đủ", "gaps": "Tháng trống",
        "onb": "Ngày lô khởi tạo", "status": "Trạng thái", "integrity_i": "Hệ số toàn vẹn I",
        "s_recon": "5b. Đối chiếu theo tháng", "ledger": "Doanh thu sổ", "bankc": "Tiền về NH", "matched": "Đã khớp",
        "unmatched": "Chưa khớp", "taxd": "Tờ khai/tháng", "var": "Chênh lệch", "st": "TT",
        "s_integrity": "5c. Các phép kiểm tra toàn vẹn đã chạy", "rule": "Quy tắc", "result": "Kết quả", "value": "Giá trị",
        "thr": "Ngưỡng", "res_pass": "Đạt", "res_fail": "Không đạt", "res_na": "Không áp dụng",
        "s_rc": "5d. Mã lý do, dải PD tham khảo và cấu thành hạn mức", "neg": "Yếu tố làm giảm điểm", "pos": "Yếu tố tích cực",
        "pts": "điểm", "pd": "Dải PD 12 tháng (tham khảo)",
        "s_rep": "5e. Cam kết của chủ hộ", "rep_ok": "Chủ hộ đã xác nhận cam kết phiên bản {v} lúc {at}.",
        "rep_missing": "CHƯA có cam kết của chủ hộ: hộ chiếu ở trạng thái nháp, không thể chia sẻ.",
        "s_cic": "5h. Báo cáo tín dụng CIC", "cic_badge": "CÓ CIC XÁC THỰC", "cic_status": "Trạng thái",
        "cic_date": "Ngày báo cáo", "cic_group": "Nhóm nợ", "cic_score": "Điểm CIC", "cic_out": "Tổng dư nợ",
        "cic_svc": "Trả nợ hằng tháng", "cic_lenders": "Số tổ chức tín dụng", "cic_bad": "Nợ xấu 5 năm", "cic_card": "Thẻ quá hạn",
        "cic_bonus": "Điểm cộng", "cic_src": "Nguồn", "yes": "Có", "no": "Không",
        "cic_st": {"none": "Chưa có", "pending": "Đang tra cứu", "verified": "Đã xác thực", "self_reported": "Chủ hộ tự nhập", "stale": "Quá hạn (> 90 ngày)"},
        "cic_srcs": {"upload": "PDF CIC do chủ hộ tải lên", "manual": "Nhập tay", "assisted": "Tra cứu hỗ trợ có đồng ý"},
        "s_limits": "5f. Giới hạn của tài liệu", "s_gov": "5g. Mô hình và quản trị", "params": "Mã băm tham số",
        "prev": "Phiên bản trước", "superseded": "Đã được thay thế bởi",
        "method": [
            "Hạng bằng chứng (ISA/VSA 500, ISA 505): A kết nối trực tiếp ngân hàng (1,00), hóa đơn điện tử đã tra cứu GDT (0,95); B+ tờ khai thuế được chấp nhận (0,85); B sao kê tải lên (0,80), POS (0,75); B- sao kê có cảnh báo toàn vẹn (0,60); C+ hóa đơn XML chưa xác minh (0,70); C bảng tính (0,50); D ảnh (0,30), nhập tay (0,20); D- ghi muộn > 30 ngày chưa khớp (tối đa 0,15). Khớp nguồn khác: tối thiểu 0,90; khớp ba bên hóa đơn + tiền về: +0,10.",
            "E = round(100·(0,35R + 0,25·min(1,C/0,8) + 0,20X + 0,10T)/0,90); C tính dòng C/D đã khớp bằng 0,5 nguồn ngoài; độ phủ sao kê < 40% thì E tối đa 50. Phạt bất thường đã chuyển sang bộ kiểm tra toàn vẹn.",
            "F = 30% khả năng trả nợ (DSCR tại khoản vay tham chiếu, biên lợi nhuận) + 20% ổn định (CV, xu hướng, sụt giảm) + 15% lịch sử và đa dạng hóa + 15% thuế và tuân thủ + 20% hành vi (ghi sổ đúng hạn, khai báo nợ, nhóm nợ, số dư đệm).",
            "S = (0,65F + 0,35E) × (0,6 + 0,4I); I = 1 trừ tổng phạt (cảnh báo 0,05, cao 0,15), nghiêm trọng thì I = 0. Hạng: A ≥ 80, B 65-79, C 50-64, D 35-49, E < 35 hoặc dưới 3 tháng dữ liệu.",
            "Hạn mức = min(3·Rv, 30% doanh thu xác minh 12 tháng, L_DSCR, 15% doanh thu xác minh 12 tháng cho khoản vay đầu) × H(E) × hệ số hạng × (0,6 + 0,4I), làm tròn xuống triệu, tối đa PASSPORT_LIMIT_CAP. L_DSCR: khoản trả hằng tháng ≤ min(NCF/1,25; 50% NCF) trừ nợ hiện có.",
        ],
    },
    "en": {
        "title": "CREDIT PASSPORT", "subtitle": "Hộ chiếu tín dụng", "doc_id": "Document ID", "issued": "Issued",
        "valid": "Valid until", "lang": "Language", "lang_v": "English",
        "s_business": "1. Business identity", "name": "Business name", "tax": "Tax code (MST)",
        "reg": "Household business registration no.", "industry": "Industry (Circular 40/2021)", "owner": "Owner",
        "address": "Address", "na": "Not provided",
        "s_result": "2. Assessment result", "grade": "Grade", "overall": "Overall score S", "fin": "Financial score F",
        "evi": "Evidence score E", "limit": "Suggested limit", "dscr": "Projected DSCR at limit", "caps": "Caps applied",
        "none": "None", "formula_s": "S = (0.65 × F + 0.35 × E) × (0.6 + 0.4 × I)",
        "s_metrics": "3. Key metrics (12 months)", "rev": "Total revenue", "rev_w": "Evidence-weighted revenue",
        "med_rev": "Median monthly revenue", "exp": "Total expenses", "net": "Net cash flow", "margin": "Margin",
        "growth": "3-month growth", "cv": "Revenue volatility (CV)", "months": "Months with data",
        "last": "Latest data date", "avg_net": "Average monthly net", "anom": "Anomalous transactions",
        "dd": "Maximum cumulative drawdown", "buffer": "Cash buffer (days)",
        "s_evidence": "4. Evidence mix", "coverage": "Revenue backed by external documents (A/B)", "recon": "Cross-reconciliation rate",
        "s_flags": "5. Flags", "no_flags": "No material flags detected.",
        "s_consent": "6. Data-sharing consent", "consent_bank": "Bank", "consent_scope": "Scope",
        "consent_exp": "Expires", "consent_id": "Consent ID", "revocable": "The owner may revoke consent at any time.",
        "consent_self": "Exported by the business owner; sharing with a lender requires separate, revocable consent.",
        "s_verify": "7. Verification", "verify_txt": "Scan the QR code or open the address below to check integrity and validity.",
        "sha": "SHA-256 (canonical JSON)",
        "s_pillars": "Appendix A0. Scoring pillars", "pillar": "Pillar", "score": "Score", "weight": "Weight",
        "reason": "Explanation", "s_reasons": "Key reasons",
        "s_monthly": "Appendix A1. Monthly income/expense by evidence tier", "month": "Month", "income": "Income",
        "expense": "Expense", "netc": "Net",
        "s_sources": "Appendix A2. Data sources", "source": "Source", "tier": "Tier", "w": "Weight", "count": "Tx",
        "share": "Share", "rationale": "Rationale",
        "s_method": "Appendix A3. Methodology", "s_top": "Appendix A4. Top customers and suppliers (concentration)",
        "cust": "Customer", "supp": "Supplier", "amount": "Amount",
        "s_audit": "Appendix A5. Audit trail", "ledger_head": "Ledger hash-chain head", "tx_count": "Transactions",
        "edits": "Category edits", "imports": "Recent imports",
        "s_legal": "Appendix A6. Legal statement", "page": "Page", "version": "Methodology version",
        "limit_calc": "Limit calculation", "vnd": "VND", "total": "Total",
        "s_scope": "1b. Period, scope and assurance", "period": "Data period", "cutoff": "External data cut-off",
        "fresh": "Freshness (days)", "stale": "Stale (> 45 days)", "complete": "Completeness", "gaps": "Gap months",
        "onb": "Onboarding batch date", "status": "Status", "integrity_i": "Integrity multiplier I",
        "s_recon": "5b. Monthly reconciliation", "ledger": "Ledger rev.", "bankc": "Bank credits", "matched": "Matched",
        "unmatched": "Unmatched", "taxd": "Tax/month", "var": "Variance", "st": "St",
        "s_integrity": "5c. Integrity checks run", "rule": "Rule", "result": "Result", "value": "Value",
        "thr": "Threshold", "res_pass": "Pass", "res_fail": "Fail", "res_na": "n/a",
        "s_rc": "5d. Reason codes, indicative PD band and limit build-up", "neg": "Factors lowering the score",
        "pos": "Positive factors", "pts": "pts", "pd": "12-month PD band (indicative)",
        "s_rep": "5e. Owner representation", "rep_ok": "The owner confirmed representation version {v} at {at}.",
        "rep_missing": "Owner representation MISSING: the passport is a draft and cannot be shared.",
        "s_cic": "5h. CIC credit report", "cic_badge": "CIC-BACKED", "cic_status": "Status",
        "cic_date": "Report date", "cic_group": "Debt group", "cic_score": "CIC score", "cic_out": "Total outstanding",
        "cic_svc": "Monthly debt service", "cic_lenders": "Lenders", "cic_bad": "Bad debt in 5 years", "cic_card": "Card overdue",
        "cic_bonus": "Bonus points", "cic_src": "Source", "yes": "Yes", "no": "No",
        "cic_st": {"none": "None", "pending": "Check in progress", "verified": "Verified", "self_reported": "Self-reported", "stale": "Stale (> 90 days)"},
        "cic_srcs": {"upload": "CIC PDF uploaded by the owner", "manual": "Entered manually", "assisted": "Assisted check with consent"},
        "s_limits": "5f. Limitations", "s_gov": "5g. Model and governance", "params": "Parameter hash",
        "prev": "Previous versions", "superseded": "Superseded by",
        "method": [
            "Evidence tiers (ISA/VSA 500, ISA 505): A direct bank connection (1.00), e-invoice verified with GDT (0.95); B+ accepted tax filing (0.85); B uploaded statement (0.80), POS (0.75); B- statement with integrity warning (0.60); C+ unverified e-invoice XML (0.70); C spreadsheet (0.50); D photo (0.30), manual (0.20); D- entry > 30 days late and unmatched (max 0.15). Matched to another source: at least 0.90; three-way match invoice + bank inflow: +0.10.",
            "E = round(100·(0.35R + 0.25·min(1,C/0.8) + 0.20X + 0.10T)/0.90); C counts matched C/D rows as 0.5 external; bank coverage below 40% caps E at 50. Anomaly penalties moved to the integrity engine.",
            "F = 30% capacity (DSCR at a reference loan, margin) + 20% stability (CV, trend, drawdown) + 15% history and diversification + 15% tax and compliance + 20% conduct (timely entries, debt declaration, debt group, cash buffer).",
            "S = (0.65F + 0.35E) × (0.6 + 0.4I); I = 1 minus penalties (warn 0.05, high 0.15), critical sets I = 0. Grades: A ≥ 80, B 65-79, C 50-64, D 35-49, E < 35 or under 3 months of data.",
            "Limit = min(3·Rv, 30% of 12-month verified revenue, L_DSCR, 15% of 12-month verified revenue for a first loan) × H(E) × grade factor × (0.6 + 0.4I), floored to 1m, capped at PASSPORT_LIMIT_CAP. L_DSCR: monthly payment ≤ min(NCF/1.25, 50% of NCF) minus existing debt service.",
        ],
    },
}

SCOPE = {"vi": {"passport": "hộ chiếu tín dụng", "monthly": "thu chi theo tháng", "health": "sức khỏe tài chính", "stress": "thử sức chịu tải khoản vay"},
         "en": {"passport": "credit passport", "monthly": "monthly cash flow", "health": "financial health", "stress": "loan stress test"}}


def _d(iso, lang):
    if not iso:
        return "-"
    y, m, d = iso[:10].split("-")
    return f"{d}/{m}/{y}" if lang == "vi" else f"{y}-{m}-{d}"


def render(p: dict, lang: str = "vi", consent: dict | None = None) -> bytes:
    from fpdf import FPDF
    import segno

    lang = norm_lang(lang)
    l = L[lang]
    doc = p["document"]
    cur = l["vnd"]

    def vnd(v):
        return f"{money(v, lang)} {cur}" if v is not None else "-"

    class PDF(FPDF):
        def footer(self):
            self.set_y(-12)
            self.set_font("bv", "", 7)
            self.set_text_color(*GREY)
            self.cell(0, 4, f"TrustLedger · {doc['id']} · SHA-256 {doc['sha256'][:16]}…{doc['sha256'][-8:]}", align="L")
            self.set_x(self.l_margin)
            self.cell(0, 4, f"{l['page']} {self.page_no()}/{{nb}}", align="R")

    pdf = PDF(format="A4", unit="mm")
    pdf.set_title(f"TrustLedger {l['title']} {doc['id']}")
    pdf.set_author("TrustLedger")
    pdf.set_subject(l["title"])
    pdf.set_creator("TrustLedger")
    pdf.set_lang("vi-VN" if lang == "vi" else "en-US")
    pdf.add_font("bv", "", str(FONTS / "BeVietnamPro-Regular.ttf"))
    pdf.add_font("bv", "B", str(FONTS / "BeVietnamPro-Bold.ttf"))
    pdf.set_margins(15, 14, 15)
    pdf.set_auto_page_break(True, 16)
    pdf.alias_nb_pages()
    pdf.add_page()
    W = pdf.w - 30

    def section(title):
        if pdf.get_y() > pdf.h - 40:
            pdf.add_page()
        pdf.ln(2.5)
        pdf.set_font("bv", "B", 10)
        pdf.set_text_color(*NAVY)
        pdf.cell(0, 6, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(*TEAL)
        pdf.set_line_width(0.4)
        pdf.line(15, pdf.get_y(), 15 + W, pdf.get_y())
        pdf.ln(1.5)
        pdf.set_text_color(20, 20, 20)

    def kv_grid(items, cols=2, lw=None):
        lw = lw or (W / cols) * 0.52
        vw = W / cols - lw
        pdf.set_draw_color(*LINE)
        pdf.set_line_width(0.15)
        for i in range(0, len(items), cols):
            y = pdf.get_y()
            for j, (k, v) in enumerate(items[i:i + cols]):
                pdf.set_xy(15 + j * (W / cols), y)
                pdf.set_fill_color(*LIGHT)
                pdf.set_font("bv", "", 7.5)
                pdf.set_text_color(*GREY)
                pdf.cell(lw, 6, " " + k, border="B", fill=True)
                pdf.set_font("bv", "B", 8)
                pdf.set_text_color(20, 20, 20)
                pdf.cell(vw, 6, str(v) + " ", border="B", align="R")
            pdf.set_xy(15, y + 6)

    def table(headers, widths, rows, aligns=None, font=7.2, head_fill=NAVY):
        aligns = aligns or ["L"] + ["R"] * (len(headers) - 1)
        pdf.set_font("bv", "B", font)
        pdf.set_fill_color(*head_fill)
        pdf.set_text_color(255, 255, 255)
        for h, w, a in zip(headers, widths, aligns):
            pdf.cell(w, 6, h, border=0, align=a if a != "L" else "L", fill=True)
        pdf.ln()
        pdf.set_font("bv", "", font)
        pdf.set_text_color(20, 20, 20)
        pdf.set_draw_color(*LINE)
        for n, r in enumerate(rows):
            if pdf.get_y() > pdf.h - 22:
                pdf.add_page()
            pdf.set_fill_color(*(LIGHT if n % 2 else (255, 255, 255)))
            for v, w, a in zip(r, widths, aligns):
                pdf.cell(w, 5.4, str(v), border="B", align=a, fill=True)
            pdf.ln()

    # ---------- Header ----------
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, pdf.w, 30, "F")
    pdf.set_fill_color(*TEAL)
    pdf.rect(0, 30, pdf.w, 1.2, "F")
    pdf.set_xy(15, 7)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("bv", "B", 16)
    pdf.cell(60, 8, "TrustLedger")
    pdf.set_font("bv", "B", 13)
    pdf.set_xy(15, 16)
    pdf.cell(100, 7, l["title"])
    pdf.set_font("bv", "", 8)
    pdf.set_xy(15, 22.5)
    pdf.cell(100, 4, l["subtitle"])
    pdf.set_font("bv", "", 7.5)
    meta = [(l["doc_id"], doc["id"]), (l["issued"], _d(doc["issued_at"], lang)), (l["valid"], _d(doc["valid_until"], lang)),
            (l["lang"], l["lang_v"])]
    for i, (k, v) in enumerate(meta):
        pdf.set_xy(120, 7 + i * 5)
        pdf.set_font("bv", "", 7.5)
        pdf.cell(32, 5, k)
        pdf.set_font("bv", "B", 8)
        pdf.cell(43, 5, v, align="R")
    cicb = p.get("cic") or {}
    if cicb.get("badge"):
        pdf.set_fill_color(*TEAL)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("bv", "B", 7.5)
        pdf.set_xy(15 + 62, 8)
        pdf.cell(36, 6, l["cic_badge"], align="C", fill=True)
    pdf.set_y(35)
    pdf.set_text_color(20, 20, 20)

    # ---------- 1. Business ----------
    b = p["business"]
    section(l["s_business"])
    kv_grid([(l["name"], b["name"]), (l["tax"], b.get("tax_code") or l["na"]),
             (l["reg"], b.get("registration_no") or l["na"]), (l["owner"], b.get("owner_masked") or l["na"]),
             (l["address"], b.get("address") or l["na"]), (l["months"], p["metrics"]["months_of_data"])], cols=2, lw=36)
    pdf.set_font("bv", "", 7.5)
    pdf.set_text_color(*GREY)
    pdf.multi_cell(W, 4.5, f"{l['industry']}: {b.get('industry', '')} ({b.get('sector_label', '')}). {b.get('mst_note', '')}",
                   new_x="LMARGIN", new_y="NEXT")

    # ---------- 1b. Period, scope, assurance ----------
    pe = p.get("period") or {}
    if pe:
        section(l["s_scope"])
        kv_grid([(l["period"], f"{_d(pe.get('period_start'), lang)} - {_d(pe.get('period_end'), lang)}"),
                 (l["cutoff"], _d(pe.get("data_cut_off"), lang)),
                 (l["fresh"], f"{pe.get('freshness_days') if pe.get('freshness_days') is not None else '-'}" + (f" ({l['stale']})" if pe.get("stale") else "")),
                 (l["complete"], f"{num(pe.get('completeness_pct', 0), lang, 0)}%"),
                 (l["gaps"], ", ".join(pe.get("gap_months") or []) or l["none"]), (l["onb"], _d(pe.get("onboarding_batch_date"), lang)),
                 (l["status"], p.get("status_label", "")), (l["integrity_i"], num(p.get("integrity_I", 1), lang, 2))], lw=34)
        pdf.set_font("bv", "", 7)
        pdf.set_text_color(60, 60, 60)
        pdf.multi_cell(W, 3.8, p.get("assurance", {}).get("scope", ""), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(20, 20, 20)

    # ---------- 2. Result ----------
    section(l["s_result"])
    ev = p["evidence"]
    y0 = pdf.get_y()
    g = p["grade"]
    pdf.set_fill_color(*GRADE_COLORS.get(g, NAVY))
    pdf.rect(15, y0, 30, 30, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("bv", "B", 30)
    pdf.set_xy(15, y0 + 3)
    pdf.cell(30, 16, g, align="C")
    pdf.set_font("bv", "", 7.5)
    pdf.set_xy(15, y0 + 20)
    pdf.cell(30, 5, l["grade"], align="C")
    x1 = 50
    boxes = [(l["overall"], f"{p['score']}/100"), (l["fin"], f"{p['financial_score']}/100"),
             (l["evi"], f"{ev['score']}/100 · {ev['level_label']}")]
    bw = (15 + W - x1) / 3
    for i, (k, v) in enumerate(boxes):
        x = x1 + i * bw
        pdf.set_fill_color(*LIGHT)
        pdf.rect(x, y0, bw - 2, 13, "F")
        pdf.set_xy(x + 2, y0 + 1.5)
        pdf.set_text_color(*GREY)
        pdf.set_font("bv", "", 7)
        pdf.cell(bw - 6, 4, k)
        pdf.set_xy(x + 2, y0 + 6)
        pdf.set_text_color(*NAVY)
        pdf.set_font("bv", "B", 11)
        pdf.cell(bw - 6, 6, v)
    lc = p["limit_calc"]
    pdf.set_fill_color(230, 247, 244)
    pdf.rect(x1, y0 + 15, 2 * bw - 2, 15, "F")
    pdf.set_xy(x1 + 2, y0 + 16.5)
    pdf.set_text_color(*GREY)
    pdf.set_font("bv", "", 7)
    pdf.cell(80, 4, l["limit"])
    pdf.set_xy(x1 + 2, y0 + 21.5)
    pdf.set_text_color(*TEAL)
    pdf.set_font("bv", "B", 14)
    pdf.cell(2 * bw - 6, 7, vnd(p["suggested_limit"]))
    x = x1 + 2 * bw
    pdf.set_fill_color(*LIGHT)
    pdf.rect(x, y0 + 15, bw - 2, 15, "F")
    pdf.set_xy(x + 2, y0 + 16.5)
    pdf.set_text_color(*GREY)
    pdf.set_font("bv", "", 7)
    pdf.cell(bw - 6, 4, l["dscr"])
    pdf.set_xy(x + 2, y0 + 21.5)
    d = lc.get("dscr")
    pdf.set_text_color(*((185, 28, 28) if d is not None and d < 1.25 else NAVY))
    pdf.set_font("bv", "B", 12)
    pdf.cell(bw - 6, 7, num(d, lang, 2) if d is not None else "-")
    pdf.set_y(y0 + 32)
    pdf.set_text_color(*GREY)
    pdf.set_font("bv", "", 7)
    rate = num(lc["rate"], lang, 1)
    yr = "năm" if lang == "vi" else "yr"
    pdf.multi_cell(W, 3.8, f"{l['formula_s']}" + (f" + CIC {(p.get('cic') or {}).get('bonus_points')}" if (p.get('cic') or {}).get('bonus_points') else "") + f", I = {num(p.get('integrity_I', 1), lang, 2)}. {l['limit_calc']}: 3·Rv = {vnd(lc['l_rev'])}; "
                   f"L_ann = {vnd(lc.get('l_ann'))}; L_DSCR = {vnd(lc['l_dscr'])} (NCF {vnd(lc['ncf'])}, Pmax {vnd(lc['pmax'])}, "
                   f"n = {lc['tenor']}, r = {rate}%/{yr}); L_first = {vnd(lc.get('l_first'))}; H = {num(lc['haircut'], lang, 2)}; "
                   f"{l['grade']} {g} × {num(lc['grade_factor'], lang, 2)}; I × {num(lc.get('integrity_multiplier', 1), lang, 2)}."
                   + (f" {p['simplified_appraisal_label']}." if p.get("simplified_appraisal_label") else ""),
                   new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(20, 20, 20)
    pdf.set_font("bv", "B", 7.5)
    pdf.cell(0, 5, l["caps"] + ":", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("bv", "", 7.5)
    for c in (ev.get("caps_applied") or [l["none"]]):
        pdf.multi_cell(W, 4.2, "• " + c, new_x="LMARGIN", new_y="NEXT")

    # ---------- 3. Metrics ----------
    m = p["metrics"]
    section(l["s_metrics"])
    pct = lambda v: f"{num(v, lang, 1)}%" if v is not None else "-"
    kv_grid([(l["rev"], vnd(m["revenue_12m"])), (l["rev_w"], vnd(m.get("revenue_12m_weighted"))),
             (l["med_rev"], vnd(m.get("median_monthly_revenue"))), (l["exp"], vnd(m["expense_12m"])),
             (l["net"], vnd(m["net_12m"])), (l["avg_net"], vnd(m["avg_monthly_net"])),
             (l["margin"], pct(m["margin_pct"])), (l["growth"], pct(m["growth_3m_pct"])),
             (l["cv"], pct(m["revenue_cv_pct"])), (l["anom"], pct(m["anomaly_pct"])),
             (l["dd"], vnd(m["max_monthly_drawdown"])), (l["buffer"], m["cash_buffer_days"] if m["cash_buffer_days"] is not None else "-"),
             (l["months"], m["months_of_data"]), (l["last"], _d(m.get("last_data_date"), lang))])

    # ---------- 4. Evidence mix ----------
    section(l["s_evidence"])
    y = pdf.get_y()
    x = 15
    mix = ev.get("tier_mix_grouped") or ev["tier_mix"]
    total = sum(mix.values()) or 1
    for k in "ABCD":
        w = W * mix.get(k, 0) / total
        if w <= 0:
            continue
        pdf.set_fill_color(*TIER_COLORS[k])
        pdf.rect(x, y, w, 7, "F")
        if w > 14:
            pdf.set_xy(x, y + 1)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font("bv", "B", 7)
            pdf.cell(w, 5, f"{k} {num(mix[k], lang, 0)}%", align="C")
        x += w
    pdf.set_y(y + 8.5)
    pdf.set_font("bv", "", 6.8)
    for i, k in enumerate("ABCD"):
        x, y = 15 + (i % 2) * W / 2, pdf.get_y()
        pdf.set_fill_color(*TIER_COLORS[k])
        pdf.rect(x, y + 1, 3, 3, "F")
        pdf.set_xy(x + 4, y)
        pdf.set_text_color(60, 60, 60)
        pdf.cell(W / 2 - 4, 5, f"{k} · {t(lang, 'tier.' + k)} ({num(mix.get(k, 0), lang, 1)}%)")
        if i % 2:
            pdf.ln(5)
    pdf.ln(1)
    rec = ev.get("reconciled_ratio")
    kv_grid([(l["coverage"], pct(ev["coverage_pct"])), (l["recon"], pct(rec * 100) if rec is not None else "-")])

    # ---------- 5. Flags ----------
    section(l["s_flags"])
    pdf.set_font("bv", "", 7.5)
    flag_lines = ev.get("flag_details") or []
    for fl in flag_lines or [l["no_flags"]]:
        pdf.multi_cell(W, 4.2, "• " + fl, new_x="LMARGIN", new_y="NEXT")

    # ---------- 5b. Reconciliation ----------
    asr = p.get("assurance") or {}
    rm = (asr.get("reconciliation") or {}).get("months") or []
    if rm:
        section(l["s_recon"])
        table([l["month"], l["ledger"], l["bankc"], l["matched"], l["unmatched"], l["taxd"], l["var"], l["st"]],
              [16, 27, 27, 17, 27, 25, 18, W - 157],
              [(r["month"], money(r["ledger_revenue"], lang), money(r["bank_credits"], lang), f"{num(r['matched_pct'], lang, 0)}%",
                money(r["unmatched_amount"], lang), money(r["tax_declared"], lang) if r.get("tax_declared") else "-",
                f"{num(r['variance_pct'], lang, 0)}%", {"green": "OK", "amber": "!", "red": "!!"}[r["status"]]) for r in rm], font=6.6)

    # ---------- 5c. Integrity checks ----------
    ig = p.get("integrity") or {}
    if ig.get("checks"):
        section(l["s_integrity"])
        res = {"pass": l["res_pass"], "fail": l["res_fail"], "n/a": l["res_na"]}
        table(["ID", l["rule"], l["result"], l["value"], l["thr"]], [12, W - 88, 30, 20, 26],
              [(c["id"], f"{c['code']}: {c['name']}"[:60], res[c["result"]] + (f" ({c['severity']})" if c.get("severity") else ""),
                "-" if c.get("value") is None else str(c["value"])[:10], str(c.get("threshold") or "-")[:16]) for c in ig["checks"]],
              aligns=["L", "L", "L", "R", "R"], font=6.4)
        pdf.set_font("bv", "", 6.8)
        for sg in ig.get("signals", []):
            pdf.multi_cell(W, 3.7, f"• {sg['id']} [{sg['severity']}]: {sg['text_bank']}", new_x="LMARGIN", new_y="NEXT")

    # ---------- 5d. Reason codes + PD band ----------
    rcs = p.get("reason_codes") or []
    if rcs:
        section(l["s_rc"])
        pdf.set_font("bv", "B", 7.2)
        pdf.cell(0, 4.5, l["neg"] + ":", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("bv", "", 7.2)
        for r in rcs:
            if r["polarity"] == "negative":
                pdf.multi_cell(W, 3.9, f"• {r['code']} {r['text']} (-{num(r['points'], lang, 1)} {l['pts']})", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("bv", "B", 7.2)
        pdf.cell(0, 4.5, l["pos"] + ":", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("bv", "", 7.2)
        for r in rcs:
            if r["polarity"] == "positive":
                pdf.multi_cell(W, 3.9, f"• {r['code']} {r['text']}", new_x="LMARGIN", new_y="NEXT")
        pdb = p.get("pd_band") or {}
        if pdb:
            pdf.ln(1)
            pdf.set_font("bv", "B", 7.2)
            pdf.cell(0, 4.5, f"{l['pd']}: {l['grade']} {pdb.get('grade')} = {pdb.get('band')}", new_x="LMARGIN", new_y="NEXT")
            table([l["grade"], "S", l["w"], "PD"], [20, 30, 30, W - 80],
                  [(r["grade"], r["s_range"], num(r["grade_factor"], lang, 2), r["band"]) for r in pdb.get("table", [])], font=6.6)
            pdf.set_font("bv", "B", 6.8)
            pdf.set_text_color(185, 28, 28)
            pdf.multi_cell(W, 3.7, pdb.get("label", ""), new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(20, 20, 20)

    # ---------- 5e. Representation ----------
    if "assurance" in p:
        section(l["s_rep"])
        pdf.set_font("bv", "", 7.2)
        rp = asr.get("representation")
        pdf.multi_cell(W, 3.9, l["rep_ok"].format(v=rp["version"], at=rp["at"]) if rp else l["rep_missing"], new_x="LMARGIN", new_y="NEXT")
        for i in range(1, 5):
            pdf.multi_cell(W, 3.7, f"{i}. {t(lang, f'rep.{i}')}", new_x="LMARGIN", new_y="NEXT")

        # ---------- 5f. Limitations (fixed box) ----------
        section(l["s_limits"])
        y = pdf.get_y()
        pdf.set_fill_color(254, 243, 199)
        lims = asr.get("limitations") or []
        pdf.rect(15, y, W, 4.2 * len(lims) + 2, "F")
        pdf.set_xy(15, y + 1)
        pdf.set_font("bv", "", 7.2)
        for x_ in lims:
            pdf.set_x(17)
            pdf.multi_cell(W - 4, 4.2, "• " + x_, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

        # ---------- 5g. Governance ----------
        gv = p.get("governance") or {}
        section(l["s_gov"])
        kv_grid([(l["version"], gv.get("model_version", "")), (l["params"], (gv.get("params_hash") or "")[:24] + "…")], lw=30)
        pdf.set_font("bv", "", 6.8)
        pdf.set_text_color(60, 60, 60)
        for x_ in (gv.get("validation"), gv.get("no_retroactive"), f"Changelog: {gv.get('changelog', '')}"):
            pdf.multi_cell(W, 3.7, "• " + str(x_), new_x="LMARGIN", new_y="NEXT")
        vf = p.get("verification") or {}
        if vf.get("superseded_by"):
            pdf.multi_cell(W, 3.7, f"• {l['superseded']}: {vf['superseded_by']}", new_x="LMARGIN", new_y="NEXT")
        if vf.get("previous_versions"):
            pdf.multi_cell(W, 3.7, f"• {l['prev']}: " + ", ".join(f"{v['id']} ({v.get('grade')})" for v in vf["previous_versions"]),
                           new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(20, 20, 20)

    # ---------- 5h. CIC ----------
    if cicb:
        section(l["s_cic"])
        yn = lambda v: "-" if v is None else l["yes"] if v else l["no"]  # noqa: E731
        kv_grid([(l["cic_status"], l["cic_st"].get(cicb.get("status"), cicb.get("status") or "-")),
                 (l["cic_src"], l["cic_srcs"].get(cicb.get("source"), "-")),
                 (l["cic_date"], _d(cicb.get("report_date"), lang) if cicb.get("report_date") else "-"),
                 (l["cic_group"], cicb.get("debt_group") or "-"), (l["cic_score"], cicb.get("cic_score") or "-"),
                 (l["cic_out"], vnd(cicb.get("total_outstanding"))), (l["cic_svc"], vnd(cicb.get("monthly_debt_service"))),
                 (l["cic_lenders"], cicb.get("lenders_count") if cicb.get("lenders_count") is not None else "-"),
                 (l["cic_bad"], yn(cicb.get("has_bad_debt_5y"))), (l["cic_card"], yn(cicb.get("card_overdue"))),
                 (l["cic_bonus"], f"+{cicb.get('bonus_points', 0)}")], lw=34)
        pdf.set_font("bv", "", 7)
        pdf.set_text_color(60, 60, 60)
        pdf.multi_cell(W, 3.8, cicb.get("note", ""), new_x="LMARGIN", new_y="NEXT")
        pdf.set_text_color(20, 20, 20)

    # ---------- 6. Consent ----------
    section(l["s_consent"])
    pdf.set_font("bv", "", 7.5)
    if consent:
        sc = ", ".join(SCOPE[lang].get(s, s) for s in consent.get("scopes", []))
        kv_grid([(l["consent_bank"], consent.get("bank_name", "")), (l["consent_id"], f"#{consent.get('id')}"),
                 (l["consent_scope"], sc), (l["consent_exp"], _d(consent.get("expires_at"), lang))], lw=24)
        pdf.multi_cell(W, 4.2, l["revocable"], new_x="LMARGIN", new_y="NEXT")
    else:
        pdf.multi_cell(W, 4.2, l["consent_self"], new_x="LMARGIN", new_y="NEXT")

    # ---------- 7. Verification ----------
    if pdf.get_y() > pdf.h - 60:
        pdf.add_page()
    section(l["s_verify"])
    y = pdf.get_y()
    qr = segno.make(doc["verify_url"], error="m")
    mat = list(qr.matrix)
    size = 30
    mod = size / (len(mat) + 8)
    pdf.set_fill_color(255, 255, 255)
    pdf.rect(15, y, size, size, "F")
    pdf.set_fill_color(0, 0, 0)
    for r_i, row in enumerate(mat):
        for c_i, v in enumerate(row):
            if v:
                pdf.rect(15 + (c_i + 4) * mod, y + (r_i + 4) * mod, mod + 0.01, mod + 0.01, "F")
    pdf.set_xy(50, y + 1)
    pdf.set_font("bv", "", 7.5)
    pdf.set_text_color(60, 60, 60)
    pdf.multi_cell(W - 35, 4.2, l["verify_txt"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(50)
    pdf.set_text_color(*TEAL)
    pdf.set_font("bv", "B", 8)
    pdf.cell(W - 35, 5, doc["verify_url"], link=doc["verify_url"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(50)
    pdf.set_text_color(*GREY)
    pdf.set_font("bv", "", 7)
    pdf.cell(W - 35, 4.5, l["sha"] + ":", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(50)
    pdf.set_text_color(20, 20, 20)
    pdf.set_font("bv", "B", 7)
    pdf.cell(W - 35, 4.5, doc["sha256"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(50)
    pdf.set_font("bv", "", 7)
    pdf.set_text_color(*GREY)
    pdf.cell(W - 35, 4.5, f"{l['version']}: {p.get('methodology_version', '')}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(max(pdf.get_y(), y + size) + 2)
    pdf.set_font("bv", "", 6.5)
    pdf.set_text_color(*GREY)
    pdf.multi_cell(W, 3.4, t(lang, "legal"), new_x="LMARGIN", new_y="NEXT")

    # ---------- Appendix ----------
    if pdf.get_y() > pdf.h * 0.45:
        pdf.add_page()
    else:
        pdf.ln(4)
    section(l["s_pillars"])
    table([l["pillar"], l["score"], l["weight"]], [W - 50, 25, 25],
          [(x_["name"], f"{x_['score']}/{x_['max']}", f"{x_['weight_pct']}%") for x_ in p["pillars"]])
    pdf.ln(1.5)
    pdf.set_font("bv", "B", 7.5)
    pdf.set_text_color(*NAVY)
    pdf.cell(0, 5, l["s_reasons"], new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("bv", "", 7.2)
    pdf.set_text_color(20, 20, 20)
    for r in p["reasons"]:
        pdf.multi_cell(W, 3.9, "• " + r, new_x="LMARGIN", new_y="NEXT")

    section(l["s_monthly"])
    tm = {x_["month"]: x_ for x_ in p.get("appendix", {}).get("tier_monthly", [])}
    rows = []
    for mo in p["monthly"]:
        tr = tm.get(mo["month"], {})
        rows.append((mo["month"], money(mo["income"], lang), *(money(tr.get(k, 0), lang) for k in "ABCD"),
                     money(mo["expense"], lang), money(mo["net"], lang)))
    rows.append((l["total"], money(sum(x_["income"] for x_ in p["monthly"]), lang),
                 *(money(sum(tm.get(x_["month"], {}).get(k, 0) for x_ in p["monthly"]), lang) for k in "ABCD"),
                 money(sum(x_["expense"] for x_ in p["monthly"]), lang), money(sum(x_["net"] for x_ in p["monthly"]), lang)))
    table([l["month"], l["income"], f"{l['income']} A", f"{l['income']} B", f"{l['income']} C", f"{l['income']} D",
           l["expense"], l["netc"]], [18, 24, 21, 23, 21, 21, 26, W - 154], rows, font=6.8)

    section(l["s_sources"])
    table([l["source"], l["tier"], l["w"], l["count"], l["share"]], [W - 70, 14, 18, 18, 20],
          [(s["label"], s["tier"], num(s["weight"], lang, 2), s["tx_count"], f"{num(s['amount_share_pct'], lang, 1)}%") for s in ev["sources"]])
    pdf.ln(1)
    pdf.set_font("bv", "", 6.8)
    pdf.set_text_color(60, 60, 60)
    for s in ev["sources"]:
        pdf.multi_cell(W, 3.7, f"• {s['label']} ({s['tier']}): {s['rationale']}", new_x="LMARGIN", new_y="NEXT")
    for n in ev.get("notes", []):
        pdf.multi_cell(W, 3.7, "• " + n, new_x="LMARGIN", new_y="NEXT")

    section(l["s_method"])
    pdf.set_font("bv", "", 6.8)
    pdf.set_text_color(40, 40, 40)
    for i, s in enumerate(l["method"], 1):
        pdf.multi_cell(W, 3.7, f"{i}. {s}", new_x="LMARGIN", new_y="NEXT")
    c_ = ev.get("components", {})
    pdf.ln(1)
    pdf.set_font("bv", "B", 7)
    pdf.multi_cell(W, 3.9, f"R = {num(c_.get('R', 0), lang, 3)} · C = {num(c_.get('C', 0), lang, 3)} · X = {num(c_.get('X', 0), lang, 3)}"
                   f" · T = {num(c_.get('T', 0), lang, 3)} · P = {c_.get('P', 0)} = E = {ev['score']}", new_x="LMARGIN", new_y="NEXT")

    ap = p.get("appendix", {})
    section(l["s_top"])
    half = (W - 4) / 2
    y = pdf.get_y()
    for col, (key, hd) in enumerate((("top_customers", l["cust"]), ("top_suppliers", l["supp"]))):
        pdf.set_xy(15 + col * (half + 4), y)
        pdf.set_font("bv", "B", 6.8)
        pdf.set_fill_color(*NAVY)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(half - 40, 5.5, hd, fill=True)
        pdf.cell(26, 5.5, l["amount"], fill=True, align="R")
        pdf.cell(14, 5.5, "%", fill=True, align="R")
        pdf.set_font("bv", "", 6.6)
        pdf.set_text_color(20, 20, 20)
        for i, r in enumerate(ap.get(key, [])):
            pdf.set_xy(15 + col * (half + 4), y + 5.5 + i * 4.8)
            pdf.cell(half - 40, 4.8, str(r["name"])[:38], border="B")
            pdf.cell(26, 4.8, money(r["amount"], lang), border="B", align="R")
            pdf.cell(14, 4.8, num(r["share_pct"], lang, 1), border="B", align="R")
    pdf.set_y(y + 5.5 + 4.8 * max(len(ap.get("top_customers", [])), len(ap.get("top_suppliers", []))) + 2)

    au = p.get("audit", {})
    section(l["s_audit"])
    kv_grid([(l["tx_count"], au.get("ledger_tx_count", "-")), (l["edits"], au.get("category_edits", 0))], lw=40)
    pdf.set_font("bv", "", 6.8)
    pdf.set_text_color(60, 60, 60)
    pdf.multi_cell(W, 3.8, f"{l['ledger_head']}: {au.get('ledger_hash_head', '')}", new_x="LMARGIN", new_y="NEXT")
    if au.get("imports"):
        pdf.cell(0, 4.5, l["imports"] + ":", new_x="LMARGIN", new_y="NEXT")
        for im in au["imports"]:
            pdf.multi_cell(W, 3.6, f"• {im['at']}, {im['detail']}", new_x="LMARGIN", new_y="NEXT")

    section(l["s_legal"])
    pdf.set_font("bv", "", 7.2)
    pdf.set_text_color(30, 30, 30)
    pdf.multi_cell(W, 4, t(lang, "legal"), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())

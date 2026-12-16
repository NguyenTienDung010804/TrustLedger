"""i18n đơn giản dạng từ điển cho hộ chiếu tín dụng (vi/en)."""

LANGS = ("vi", "en")

T = {
    "vi": {
        # trụ cột tài chính
        "p.scale": "Quy mô doanh thu", "p.stability": "Ổn định dòng tiền", "p.margin": "Biên lợi nhuận",
        "p.transparency": "Minh bạch dữ liệu", "p.growth": "Xu hướng tăng trưởng", "p.evidence": "Chất lượng bằng chứng",
        "r.scale": "Doanh thu 12 tháng đạt {rev} đ.",
        "r.scale_w": "Doanh thu 12 tháng sau chiết khấu theo độ tin cậy bằng chứng đạt {rev} đ.",
        "r.no_capacity": "Dòng tiền thuần hằng tháng (trung vị 6 tháng, doanh thu đã chiết khấu) không dương: chưa đủ khả năng trả nợ, hạn mức 0.",
        "r.stability": "Doanh thu các tháng biến động {cv}% so với mức trung bình.",
        "r.stability_ok": " Khá ổn định.", "r.stability_bad": " Cần cải thiện độ đều.",
        "r.margin": "Lợi nhuận ròng chiếm {m}% doanh thu (không tính tiền vay).",
        "r.transparency": "{bank}% giao dịch có nguồn sao kê ngân hàng; {anom}% giao dịch bất thường.",
        "r.growth_up": "Doanh thu 3 tháng gần nhất tăng {g}% so với 3 tháng trước đó.",
        "r.growth_down": "Doanh thu 3 tháng gần nhất giảm {g}% so với 3 tháng trước đó.",
        "r.growth_na": "Chưa đủ dữ liệu để đánh giá tăng trưởng.",
        "r.evidence": "Điểm bằng chứng {e}/100 (mức {lvl}); {cov}% doanh thu có chứng từ bên ngoài, {rec}% đã đối chiếu chéo.",
        "insufficient_data": "Chưa đủ dữ liệu (cần ≥3 tháng)",
        "insufficient_evidence": "Chưa đủ bằng chứng",
        # mức bằng chứng
        "lvl.high": "Cao", "lvl.medium": "Khá", "lvl.low": "Thấp", "lvl.insufficient": "Không đủ",
        # nguồn
        "src.bank": "Sao kê ngân hàng (tải lên)", "src.file": "Tệp CSV/Excel/XML do hộ tự lập",
        "src.photo": "Ảnh chứng từ đọc bằng AI", "src.manual": "Nhập tay", "src.bank_api": "Kết nối trực tiếp ngân hàng",
        "src.e_invoice_verified": "Hóa đơn điện tử đã xác minh với cơ quan thuế", "src.e_invoice": "Hóa đơn điện tử XML (chưa xác minh)",
        "src.tax_filing": "Tờ khai thuế có xác nhận của cơ quan thuế", "src.pos_platform": "Dữ liệu nền tảng bán hàng/POS",
        "src.other": "Nguồn khác",
        "tier.A": "Nguồn độc lập, đã xác minh", "tier.B": "Chứng từ bên ngoài do chủ hộ cung cấp",
        "tier.C": "Sổ sách do hộ kinh doanh tự lập", "tier.D": "Tự khai báo / ảnh chụp",
        "rat.A": "Dữ liệu lấy trực tiếp từ ngân hàng hoặc hóa đơn điện tử đã đối chiếu với cơ quan thuế; độ tin cậy cao nhất theo VSA 500.",
        "rat.B": "Sao kê ngân hàng hoặc dữ liệu nền tảng bán hàng do bên thứ ba phát hành, được chủ hộ tải lên.",
        "rat.C": "Bảng tính hoặc tệp do hộ kinh doanh tự lập; cần đối chiếu với nguồn bên ngoài.",
        "rat.D": "Nhập tay hoặc đọc từ ảnh bằng AI; độ tin cậy thấp, chỉ dùng tham khảo.",
        "rat.matched": " {pct}% số tiền đã khớp với nguồn khác (Đã khớp với nguồn khác).",
        # ghi chú / cờ
        "note.coverage": "Doanh thu có chứng từ bên ngoài (hạng A/B): {pct}%. Đạt 80% sẽ được điểm tối đa ở tiêu chí này.",
        "note.reconciled": "Đối chiếu chéo: {pct}% doanh thu từ tệp/ảnh đã khớp với sao kê ngân hàng (±1%, ±3 ngày).",
        "note.no_matchable": "Không có doanh thu từ tệp/ảnh cần đối chiếu; tiêu chí đối chiếu lấy mức trung tính 50%.",
        "note.discount": "Doanh thu chưa xác minh được tính theo hệ số 0,5 + 0,5 × trọng số bằng chứng khi chấm điểm và tính hạn mức.",
        "note.backdate_na": "Chưa kiểm tra nhập lùi ngày vì hệ thống chưa lưu thời điểm nhập từng giao dịch.",
        "flag.unexplained_gap": "Doanh thu sổ sách vượt 1,3 lần doanh thu sao kê ở {n} tháng (chênh lệch chưa giải thích).",
        "flag.round_numbers": "Khoản thu số tròn chiếm {pct}% tổng thu (>30%).",
        "flag.window_dressing": "Dấu hiệu làm đẹp số liệu: thu tăng đột biến cuối tháng rồi chi ra trong 3 ngày.",
        "flag.duplicates": "Phát hiện {n} giao dịch có thể bị trùng.",
        "cap.insufficient_evidence": "Điểm bằng chứng < 40: hạng tối đa D, hạn mức 0.",
        "cap.evidence_low": "Điểm bằng chứng 40–59: hạng tối đa C.",
        "cap.evidence_medium": "Điểm bằng chứng 60–79: hạng tối đa B.",
        "cap.few_months": "Dữ liệu dưới 3 tháng: hạng tối đa C.",
        "cap.no_external": "Không có dữ liệu hạng A/B: hạng tối đa C.",
        "cap.no_data": "Chưa đủ dữ liệu: hạng E, hạn mức 0.",
        "dscr_warn": "DSCR dự kiến tại hạn mức gợi ý thấp hơn 1,25.",
        "industry.1": "Phân phối, cung cấp hàng hóa", "industry.2": "Dịch vụ, xây dựng không bao thầu nguyên vật liệu",
        "industry.3": "Sản xuất, vận tải, dịch vụ có gắn với hàng hóa, xây dựng có bao thầu nguyên vật liệu",
        "industry.4": "Hoạt động kinh doanh khác",
        "legal": ("Tài liệu này do TrustLedger tạo tự động từ dữ liệu do hộ kinh doanh cung cấp và/hoặc kết nối, theo sự đồng ý có thể thu hồi "
                  "của chủ hộ. Tính toàn vẹn của tài liệu có thể kiểm tra bằng mã băm SHA-256 và mã QR tại trang xác minh của TrustLedger. "
                  "Tài liệu chưa được ký bằng chữ ký số của tổ chức cung cấp dịch vụ chứng thực chữ ký số được cấp phép theo Luật Giao dịch "
                  "điện tử 2023, do đó không thay thế chứng từ gốc, báo cáo tài chính hay hồ sơ thuế. Điểm và hạn mức gợi ý chỉ mang tính "
                  "tham khảo, không phải cam kết cấp tín dụng; tổ chức tín dụng tự thẩm định theo quy định của Ngân hàng Nhà nước."),
    },
    "en": {
        "p.scale": "Revenue scale", "p.stability": "Cash-flow stability", "p.margin": "Profit margin",
        "p.transparency": "Data transparency", "p.growth": "Growth trend", "p.evidence": "Evidence quality",
        "r.scale": "12-month revenue of {rev} VND.",
        "r.scale_w": "12-month revenue after evidence-reliability discount: {rev} VND.",
        "r.no_capacity": "Monthly net cash flow (6-month median, discounted revenue) is not positive: no repayment capacity, limit 0.",
        "r.stability": "Monthly revenue varies {cv}% around the average.",
        "r.stability_ok": " Fairly stable.", "r.stability_bad": " Consistency should improve.",
        "r.margin": "Net profit is {m}% of revenue (excluding loan proceeds).",
        "r.transparency": "{bank}% of transactions come from bank statements; {anom}% flagged as anomalies.",
        "r.growth_up": "Revenue in the last 3 months rose {g}% versus the previous 3 months.",
        "r.growth_down": "Revenue in the last 3 months fell {g}% versus the previous 3 months.",
        "r.growth_na": "Not enough data to assess growth.",
        "r.evidence": "Evidence score {e}/100 ({lvl}); {cov}% of revenue backed by external documents, {rec}% cross-reconciled.",
        "insufficient_data": "Insufficient data (at least 3 months required)",
        "insufficient_evidence": "Insufficient evidence",
        "lvl.high": "High", "lvl.medium": "Moderate", "lvl.low": "Low", "lvl.insufficient": "Insufficient",
        "src.bank": "Bank statement (uploaded)", "src.file": "Owner-prepared CSV/Excel/XML file",
        "src.photo": "AI-read receipt photo", "src.manual": "Manual entry", "src.bank_api": "Direct bank connection",
        "src.e_invoice_verified": "E-invoice verified with tax authority", "src.e_invoice": "E-invoice XML (unverified)",
        "src.tax_filing": "Tax return with authority receipt", "src.pos_platform": "Sales platform / POS data",
        "src.other": "Other source",
        "tier.A": "Independent, verified source", "tier.B": "External document supplied by owner",
        "tier.C": "Entity-prepared records", "tier.D": "Self-declared or photo-based",
        "rat.A": "Obtained directly from the bank or e-invoices verified against the tax authority; highest reliability under ISA/VSA 500.",
        "rat.B": "Bank statements or sales-platform data issued by a third party and uploaded by the owner.",
        "rat.C": "Spreadsheets or files prepared by the business; require corroboration from external sources.",
        "rat.D": "Manually entered or AI-read from photos; low reliability, for reference only.",
        "rat.matched": " {pct}% of the amount is corroborated by another source.",
        "note.coverage": "Revenue backed by external documents (tier A/B): {pct}%. Reaching 80% earns full marks on this criterion.",
        "note.reconciled": "Cross-reconciliation: {pct}% of file/photo revenue matched bank-statement entries (±1%, ±3 days).",
        "note.no_matchable": "No file/photo revenue to reconcile; the reconciliation criterion uses a neutral 50%.",
        "note.discount": "Unverified revenue is counted at 0.5 + 0.5 × evidence weight for scoring and limit sizing.",
        "note.backdate_na": "Backdating check not performed: per-transaction entry timestamps are not yet recorded.",
        "flag.unexplained_gap": "Ledger revenue exceeds 1.3× bank-statement revenue in {n} month(s) (unexplained gap).",
        "flag.round_numbers": "Round-number deposits make up {pct}% of inflows (>30%).",
        "flag.window_dressing": "Possible window dressing: month-end inflow spike followed by an outflow within 3 days.",
        "flag.duplicates": "{n} possibly duplicated transactions detected.",
        "cap.insufficient_evidence": "Evidence score < 40: grade capped at D, limit 0.",
        "cap.evidence_low": "Evidence score 40–59: grade capped at C.",
        "cap.evidence_medium": "Evidence score 60–79: grade capped at B.",
        "cap.few_months": "Less than 3 months of data: grade capped at C.",
        "cap.no_external": "No tier A/B data: grade capped at C.",
        "cap.no_data": "Insufficient data: grade E, limit 0.",
        "dscr_warn": "Projected DSCR at the suggested limit is below 1.25.",
        "industry.1": "Distribution and supply of goods", "industry.2": "Services, construction excluding materials",
        "industry.3": "Manufacturing, transport, goods-related services, construction including materials",
        "industry.4": "Other business activities",
        "legal": ("This document was generated automatically by TrustLedger from data provided and/or connected by the business owner under "
                  "revocable consent. Its integrity can be checked via the SHA-256 hash and QR code on TrustLedger's verification page. It is "
                  "not signed with a digital signature from a licensed certification authority under Vietnam's Law on Electronic Transactions "
                  "2023, and therefore does not replace original vouchers, financial statements or tax records. The score and suggested limit "
                  "are indicative only and are not a credit commitment; the lending institution performs its own appraisal under State Bank "
                  "of Vietnam regulations."),
    },
}


def norm_lang(lang: str | None) -> str:
    return lang if lang in LANGS else "vi"


def t(lang: str, key: str, **kw) -> str:
    s = T[norm_lang(lang)].get(key) or T["vi"].get(key) or key
    return s.format(**kw) if kw else s


def money(v, lang="vi") -> str:
    s = f"{round(v):,}"
    return s.replace(",", ".") if norm_lang(lang) == "vi" else s


def num(v, lang="vi", d=1) -> str:
    s = f"{v:.{d}f}"
    return s.replace(".", ",") if norm_lang(lang) == "vi" else s

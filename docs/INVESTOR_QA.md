# TrustLedger: Investor and bank due-diligence Q&A

Tài liệu trả lời 25 câu hỏi khó nhất mà nhà đầu tư và bộ phận thẩm định rủi ro của ngân hàng thường đặt ra, kèm bằng chứng có thể kiểm tra trong sản phẩm. Số liệu thị trường đánh dấu **[verify]**, quy định pháp luật đánh dấu **[legal verify]**: cần đối chiếu nguồn chính thức trước khi đưa vào pitch deck hoặc hồ sơ gửi ngân hàng. Phương pháp chi tiết: `docs/METHODOLOGY.md`.

## A. Market and timing

### 1. Market size and SAM
Việt Nam có khoảng 5 triệu hộ kinh doanh đăng ký, chưa kể khu vực phi chính thức [verify GSO]. Thị trường có thể phục vụ (SAM) nên tính từ dưới lên:
- HKD doanh thu từ 1 tỷ/năm (bắt buộc hóa đơn điện tử từ máy tính tiền): khoảng 100 đến 300 nghìn hộ [verify].
- HKD doanh thu 200 triệu đến 1 tỷ: khoảng 1 đến 1,5 triệu hộ [verify].
Bằng chứng trong sản phẩm: ngưỡng `EINV_THRESHOLD` cấu hình được, chỉ số `einvoice_share_pct` trên hộ chiếu.

### 2. Why now
- Bỏ thuế khoán từ 1/1/2026 (Nghị quyết 68, Nghị quyết 198): HKD chuyển sang kê khai doanh thu thực tế [legal verify].
- Nghị định 68/2026 đặt ngưỡng không chịu thuế 500 triệu/năm; có dự thảo nâng lên 1 tỷ, nên ngưỡng để cấu hình (`REVENUE_EXEMPT`) [legal verify].
- Hóa đơn điện tử từ máy tính tiền theo Nghị định 70/2025 [legal verify].
Kết quả: lần đầu tiên có một dòng dữ liệu doanh thu máy đọc được, do bên thứ ba (cơ quan thuế, ngân hàng) xác nhận.

### 3. Why HKD and not SMEs
Khoảng 5 triệu HKD so với khoảng 940 nghìn doanh nghiệp [verify]; HKD thiếu hồ sơ tín dụng (thin-file) và bị ngân hàng phục vụ kém nhất. Lộ trình mở rộng: khi HKD chuyển lên doanh nghiệp (mục tiêu 2 triệu doanh nghiệp năm 2030 theo NQ 68) [legal verify].

## B. Trust: why a bank can rely on it

### 4. Why would a bank trust self-reported books?
Không nên tin sổ tự khai, và hộ chiếu không phải là sổ. Hộ chiếu là sổ **có trọng số bằng chứng**:
- Thứ bậc bằng chứng theo ISA/VSA 500 và ISA 505: A (kết nối trực tiếp, hóa đơn đã tra GDT) > B+ (tờ khai thuế) > B (sao kê) > B- (sao kê có cảnh báo) > C+ (hóa đơn XML) > C (bảng tính) > D (ảnh, nhập tay) > D- (ghi muộn chưa khớp).
- Doanh thu chưa xác minh bị chiết khấu `0,5 + 0,5·w`, dòng bị loại tính 0.
- Đối chiếu sổ với sao kê (±1%, ±3 ngày), đối chiếu ba bên hóa đơn + tiền về.
- Giới hạn hạng: dưới 30% doanh thu hạng A/B thì tối đa C; hạng A cần ≥ 70%.
- Bộ kiểm tra toàn vẹn 22 quy tắc và hệ số I nhân vào điểm.
- Tài liệu băm SHA-256, chuỗi phiên bản, nhật ký chỉ ghi thêm có chuỗi băm, trang xác minh công khai.

### 5. How does the platform detect fraud?
22 quy tắc (IG01 đến IG22), mỗi quy tắc có ngưỡng, mức độ và tác động (chi tiết trong METHODOLOGY mục 5): vòng tiền, dòng tiền hai chiều, chuyển nội bộ, làm đẹp số liệu trước khi phát hành, dồn doanh thu cuối tháng, chia nhỏ sát ngưỡng 10 triệu và 400 triệu, trùng tệp và trùng giao dịch, ghi lùi ngày, sửa hàng loạt, Benford, số tròn, tập trung bên trả, biên lợi nhuận lệch ngành, lệch tờ khai thuế, nợ ẩn, sai tên chủ tài khoản, tiền vào ra nhanh, đổi hành vi đột ngột, số dư sao kê, hủy hóa đơn, tạo lại hộ chiếu nhiều lần. Ngân hàng thấy **toàn bộ** danh sách kiểm tra (đạt, không đạt, không áp dụng), không chỉ những gì bị cảnh báo; ngoại lệ không bao giờ bị ẩn.

### 6. Red-team result on the seeded fraud profile
Hồ sơ "Shop Thời Trang Hoa Mai" được dựng để lừa hệ thống: doanh thu 30 ngày tăng gấp khoảng 3,2 lần, 4 cặp vòng tiền 80 triệu với cùng một người, khoảng 25% doanh thu ghi lùi 45 đến 90 ngày, 70% số tròn trên tệp/ảnh, và khoản trả góp 8,5 triệu/tháng không khai báo. Kết quả thực tế khi chạy:
- IG16 nợ ẩn: critical; IG01 vòng tiền (30% doanh thu): high; IG04 tăng đột biến (3,26 lần): high; IG09 ghi muộn (25%): high; IG02, IG12, IG14: warn; IG08: info.
- I = 0, hạng D, hạn mức 0, trạng thái "blocked"; tạo quyền chia sẻ trả 409 `passport_blocked`.
- Hồ sơ trung thực (quán cà phê) cùng bộ quy tắc: I = 1, không cảnh báo, hạng B.
Gợi ý cho chủ hộ gian lận chỉ là "khai báo khoản vay", không có cách nào nâng điểm mà không cung cấp bằng chứng thật.

### 7. What if the owner forges bank statements?
- Sao kê tải lên chỉ đạt B (0,80); có cảnh báo toàn vẹn thì B- (0,60).
- Kế hoạch kiểm tra: siêu dữ liệu PDF (Producer không thuộc danh sách ngân hàng), số dư đầu kỳ + giao dịch phải bằng số dư cuối kỳ (±1.000đ), trùng mã băm tệp giữa các hộ (critical). Hiện IG17, IG20 hiển thị "n/a: dữ liệu chưa thu thập" để ngân hàng biết chưa được kiểm tra.
- Hạng A chỉ dành cho dữ liệu kéo trực tiếp (Circular 64/2024 open API) [legal verify].
- Ngân hàng vẫn tự xác nhận với ngân hàng phát hành khi giải ngân.

### 8. What about hidden debts at other banks?
- Chủ hộ tự khai báo nợ theo nhóm 1 đến 5 (Thông tư 11/2021) [legal verify]; nhóm 3 trở lên là điều kiện loại trực tiếp.
- Khoản chi định kỳ giống trả nợ mà không khai báo là critical (IG16), chặn hộ chiếu.
- Hộ chiếu ghi rõ: TrustLedger không tra CIC, ngân hàng phải tra CIC.

### 9. What does the owner sign?
Cam kết của chủ hộ (kiểu thư giải trình ISA 580), bắt buộc trước khi chia sẻ: đã khai đủ tài khoản kinh doanh, không có khoản vay chưa khai, đã liệt kê bên liên quan, dữ liệu trung thực và hiểu rằng khai gian có thể bị truy cứu theo Điều 174 BLHS 2015 [legal verify]. Lưu thời điểm, IP, phiên bản văn bản.

## C. Model risk

### 10. Where is the default-rate proof?
Chưa có, và chúng tôi nói thẳng điều đó. Dải PD trên hộ chiếu luôn kèm nhãn "Chỉ mang tính tham khảo. Chưa hiệu chỉnh do chưa có dữ liệu vỡ nợ" và `calibrated=false`. Kế hoạch:
1. Pilot chế độ bóng (shadow mode): ngân hàng cho vay theo quy trình của mình, ghi lại hạng TrustLedger.
2. API phản hồi kết quả khoản vay (đã trả, quá hạn, vỡ nợ).
3. Sau 6 đến 12 tháng đo AUROC, mục tiêu ≥ 0,70; kiểm tra hiệu chỉnh (binomial), PSI.

### 11. Model governance
Theo tinh thần SR 11-7: phiên bản mô hình và `params_hash` in trên mỗi hộ chiếu, thay đổi trọng số không áp dụng hồi tố, nhật ký thay đổi, giám sát PSI (0,10 cảnh báo, 0,25 hành động), phân tích độ nhạy ±20%, thẩm định độc lập. Hộ chiếu là đầu vào cho hệ thống xếp hạng nội bộ (XHTD) của ngân hàng, không thay thế.

### 12. Explainability
Mã lý do kiểu ECOA/Reg B: tối đa 4 yếu tố làm giảm điểm (R01 đến R14) và 3 yếu tố tích cực (P01 đến P05), mỗi yếu tố có số điểm bị mất. Không có câu trả lời kiểu "thuật toán quyết định".

### 13. Seasonality and cash-heavy businesses
Dùng trung vị 6 tháng và CV có trọng số; doanh thu tiền mặt không bị loại mà bị chiết khấu; cửa hàng nông sản mùa vụ (CV khoảng 0,45) vẫn được hạng C và có hạn mức nhỏ thay vì bị từ chối. Gợi ý nhận tiền qua VietQR để chuyển tiền mặt thành bằng chứng hạng B.

### 14. Fairness
Không thu thập giới tính, dân tộc, tôn giáo; không dùng vùng miền làm biến thay thế. Khi có kết quả sẽ chạy kiểm tra tỷ lệ bốn phần năm (0,8).

## D. Legal and data

### 15. Isn't this a credit information company under Decree 58/2021?
Lập luận (cần ý kiến pháp lý chính thức) [legal opinion needed]: TrustLedger chỉ thu dữ liệu do chính chủ thể cung cấp, chia sẻ theo đồng ý cụ thể và thu hồi được, không nhận dữ liệu trả nợ từ tổ chức tín dụng, nên là công cụ di chuyển dữ liệu theo ủy quyền của chủ thể, không phải công ty thông tin tín dụng. Ngôn ngữ pháp lý: "hộ chiếu bằng chứng tài chính", "không phải xếp hạng tín dụng, không phải báo cáo CIC". Phương án dự phòng: tham gia cơ chế thử nghiệm theo Nghị định 94/2025 [verify].

### 16. Personal data protection
Nghị định 13/2023 và Luật Bảo vệ dữ liệu cá nhân (hiệu lực 2026) [legal verify]: đồng ý theo từng ngân hàng, từng phạm vi, tối đa 180 ngày, thu hồi một chạm; nhật ký truy cập chủ hộ xem được; DPIA; lưu trữ tại Việt Nam; dữ liệu tài chính là dữ liệu nhạy cảm.

### 17. Open banking dependency
Circular 64/2024 chuẩn hóa open API ngân hàng, thời hạn tuân thủ dự kiến khoảng năm 2027 [verify]. Trước đó: tải sao kê có kiểm tra toàn vẹn; sau đó: kết nối trực tiếp (hạng A).

### 18. Liability if the score is wrong
Hộ chiếu nêu bằng chứng và phương pháp; quyết định cho vay thuộc ngân hàng. Điều khoản giới hạn trách nhiệm, quy trình khiếu nại của chủ hộ (SLA 15 ngày), bảo hiểm trách nhiệm nghề nghiệp.

### 19. Auditability
Mọi hộ chiếu tái lập được từ: giao dịch (chuỗi băm sổ cái), phiên bản mô hình, `params_hash`, thời điểm. Nhật ký kiểm toán chỉ ghi thêm, mỗi bản ghi chứa băm của bản ghi trước. Mỗi lần tạo lại hộ chiếu đều lưu `prev_id` và ngân hàng thấy mọi phiên bản trước.

### 20. Security and assurance roadmap
ISO 27001; pentest trước pilot; SOC 1 / ISAE 3402 Type II cho kiểm soát nền tảng; ISAE 3000 (đảm bảo có giới hạn) cho phương pháp chấm điểm. Đến khi có báo cáo, hộ chiếu ghi rõ "không thực hiện dịch vụ đảm bảo".

## E. Business

### 21. Competition: MISA, KiotViet, Sapo
Họ đã có dữ liệu bán hàng và có hợp tác cho vay nhúng. TrustLedger đứng trung lập: nhập dữ liệu từ họ, thêm lớp trọng số bằng chứng, chống gian lận và đồng ý chia sẻ đa ngân hàng. Hợp tác thay vì cạnh tranh.

### 22. Competition: CIC, Trusting Social, banks' own apps
CIC chỉ có người đã từng vay; Trusting Social dùng dữ liệu viễn thông cá nhân, không phải dòng tiền kinh doanh; app ngân hàng chỉ thấy tài khoản của chính ngân hàng đó. TrustLedger là bộ hồ sơ đa nguồn chủ hộ mang theo sang mọi ngân hàng.

### 23. Unit economics [assumptions]
Phí mỗi lượt ngân hàng truy cập 50 đến 150 nghìn đồng, hoặc phí thành công 0,3 đến 0,5% giải ngân. CAC qua kênh POS, nhà phân phối: 50 đến 100 nghìn đồng. Doanh thu mỗi HKD hoạt động khoảng 500 nghìn đồng/năm, biên gộp trên 80%. Giá trị cho ngân hàng: chi phí thẩm định một hồ sơ vi mô 1,5 đến 3 triệu đồng, rút ngắn từ 5 đến 10 ngày xuống dưới 1 ngày.

### 24. Will owners keep books?
Luật thuế mới buộc HKD ghi chép. Sản phẩm giảm công sức (nhập ảnh, nhập tệp, sắp tới tự kéo sao kê) và dùng bảng gợi ý tăng điểm làm vòng lặp thói quen: hộ chiếu nằm đầu màn hình chính, mỗi gợi ý có "+N điểm", mức công sức và tiến độ. Chỉ số theo dõi: giữ chân 30 ngày trên 40%.

### 25. Go-to-market
B2B2C: ngân hàng số và ngân hàng tích cực cho vay HKD (VPBank, MB, TPBank; nhóm quốc doanh BIDV, VCB, VietinBank), nhà phân phối FMCG muốn cấp tín dụng cho đại lý, đại lý thuế. Bắt đầu bằng pilot chế độ bóng với 1 đến 2 ngân hàng, hạn mức thí điểm tối đa 500 triệu.

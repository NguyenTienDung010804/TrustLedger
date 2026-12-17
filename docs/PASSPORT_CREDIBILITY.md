# Làm cho Hộ chiếu tín dụng TrustLedger được ngân hàng chấp nhận

Tài liệu đề xuất, chờ duyệt. Chưa sửa code ứng dụng. Các số hiệu văn bản pháp luật và giá dịch vụ đánh dấu [cần kiểm tra] phải đối chiếu lại trên vbpl.vn, thuvienphapluat.vn hoặc báo giá nhà cung cấp trước khi dùng.

## 1. Tóm tắt 5 dòng: điều gì khiến ngân hàng chấp nhận

1. Ngân hàng không tin một file PDF vì nó đẹp. Họ tin vì: dữ liệu lấy thẳng từ nguồn (API ngân hàng, hóa đơn điện tử của Tổng cục Thuế), nhà phát hành có danh tính pháp lý và chịu trách nhiệm, mô hình chấm điểm có kiểm chứng.
2. PDF hiện tại chỉ có hash và QR tự làm, không có chữ ký số. Theo Luật Giao dịch điện tử 20/2023/QH15 và Nghị định 23/2025/NĐ-CP, nó chỉ là tài liệu khách hàng tự nộp. Cần ký số bằng chứng thư tổ chức của CA được cấp phép (VNPT, Viettel, FPT...) kèm dấu thời gian.
3. Bản hiện tại có lỗi số liệu tự mâu thuẫn (tổng doanh thu trang 1 khác phụ lục 59,3 triệu, bảng đối soát ghi "OK" ngược với cảnh báo). Một lỗi cộng sổ như vậy đủ để cán bộ tín dụng bỏ cả hồ sơ. Đây là việc phải sửa đầu tiên.
4. Thực tế chỉ có thể đạt mức "bằng chứng bổ trợ được chấp nhận và công cụ sàng lọc", không thay thế báo cáo CIC hay thẩm định của ngân hàng. Con đường là: pilot với 1 ngân hàng, đưa vào danh mục chứng từ chứng minh thu nhập hộ kinh doanh, rồi xin vào sandbox NHNN (Nghị định 94/2025/NĐ-CP).
5. Phải giữ vị thế "khách hàng tự tạo hồ sơ về chính mình và tự chia sẻ" để không bị coi là cung ứng dịch vụ thông tin tín dụng không phép (Nghị định 58/2021/NĐ-CP, vốn tối thiểu 30 tỷ đồng).

## 2. Những lỗi của bản hiện tại (xếp theo mức độ)

Rà soát file mẫu TL-2026-6689A258CB770965 (5 trang, Corner Brew Coffee) dưới góc nhìn cán bộ tín dụng và kiểm toán viên.

### Nghiêm trọng: ngân hàng sẽ loại hồ sơ

| # | Lỗi | Ví dụ cụ thể |
|---|---|---|
| 1 | Số liệu chính không khớp nhau | Doanh thu 1.448.957.000 (trang 1) với 1.389.635.000 (A1). Dòng tiền ròng 824,6 triệu với 765,2 triệu. Biên 56,9% với 55,1%. Hạn mức dùng NCF 55.811.100, một con số thứ ba. Tỷ trọng nhà cung cấp cộng ra khoảng 104%. Số giao dịch 949 (A5) với 882 (A2). Tỷ lệ bằng chứng hạng B: 79,0%, 74,5%, 73,2% ở ba chỗ. |
| 2 | Bảng đối soát ghi "OK" trái với cảnh báo | Mục 5 nói sổ ghi cao hơn ngân hàng 1,3 lần trong 10 tháng, nhưng 5b tháng nào cũng "OK" (đếm lại được 9 tháng). Tháng 1 "khớp 67%" = 75,58 triệu trong khi tiền vào ngân hàng chỉ 73,4 triệu: khớp không thể vượt tiền vào. |
| 3 | Có thể đếm trùng doanh thu | Doanh thu sổ = Thu B + C + D đúng từng tháng. Nếu ảnh hóa đơn và bảng tính ghi lại các khoản đã chuyển vào ngân hàng thì doanh thu bị thổi phồng. Ngân hàng chỉ cho vay trên tiền vào tài khoản (khoảng 1.017 triệu/năm), nhưng báo cáo không trình bày góc nhìn này. |
| 4 | Cột "Thuế/tháng" là hằng số 116.868.429 | Thực chất là doanh thu năm chia 12. IG15 "Chênh lệch thuế" vẫn đạt 1,03 dù chênh sổ và ngân hàng tới 1,6 lần. Trông như lỗi hoặc số bịa. |
| 5 | Ba cặp phát biểu tự mâu thuẫn | R01 "DSCR thấp" cạnh P01 "Khả năng trả nợ tốt" và DSCR 3,45. "Giao dịch bất thường 5,9%" cạnh 23/23 kiểm tra đạt. "Đối soát chéo 8,9%" cạnh "Khớp 64 đến 90%". |
| 6 | Nói quá về CIC | Nhãn "CIC-BACKED" và "Đã xác minh" cho một file PDF CIC do chủ hộ tự tải lên. Ngân hàng sẽ coi đây là dấu hiệu có thể giả mạo. Viện dẫn Thông tư 11/2021 sai chỗ (thông tin tín dụng thuộc Thông tư 15/2023/TT-NHNN [cần kiểm tra]). |
| 7 | Không xác định được người vay | Tên bị che, không có số đăng ký hộ kinh doanh, địa chỉ, CCCD. MST 0312345678 trông như số giả và "chưa tra cứu Tổng cục Thuế". |
| 8 | Lộ chữ demo và nội bộ | "Green Bank (Demo)", "[legal verify]", đường dẫn "docs/METHODOLOGY.md#14-...", hằng số "PASSPORT_LIMIT_CAP", trạng thái "Ready to share". |
| 9 | Không có nhà phát hành | Không tên pháp nhân, MST, địa chỉ, logo, người ký, chữ ký số. Link xác minh nằm trên vercel.app, dễ giả. Hash tính trên JSON chứ không phải file PDF, nên ngân hàng không kiểm tra được file đang cầm có bị sửa không. |

### Cao: làm giảm niềm tin

10. Hạng B nhưng điểm 89/100 (theo bảng thì 89 là A). Lý do giới hạn nằm ở chữ nhỏ. Trọng số trụ cột cộng ra 135%. Điểm cộng CIC +5 không giải thích.
11. Ghi "Hạng B = PD 1 đến 3%" rồi lại ghi đỏ "Không phải xác suất vỡ nợ". Nên gọi là hạng xếp thứ tự rủi ro, chưa hiệu chỉnh.
12. Kỳ dữ liệu 17/12/2025 đến 17/12/2026 là 13 tháng lịch, bảng bắt đầu từ 01/2026; tháng 12/2026 chỉ có 17 ngày nhưng tính như tháng đủ. "Độ mới 0 ngày", "Đầy đủ 100%" không thuyết phục.
13. Nhiều kiểm tra "n/a" mà ngân hàng cần có kết quả: Benford (949 giao dịch), khớp số dư sao kê IG20 (kiểm tra chống sửa sao kê quan trọng nhất), trùng file IG07. Ngưỡng bị cắt chữ.
14. Danh sách khách hàng của quán cà phê là 7 cá nhân có tên đầy đủ, cộng đúng 100% doanh thu. Trông như dữ liệu giả, và in tên đầy đủ người thứ ba trong khi che tên chủ hộ là bất nhất về dữ liệu cá nhân.
15. Văn bản pháp lý lặp hai lần, bị ngắt trang. Chưa ghi số hiệu Luật 20/2023/QH15. Viện dẫn Bộ luật Hình sự cần luật sư xem.
16. Cam kết của chủ hộ không có bằng chứng ký (OTP, chữ ký điện tử, thiết bị, IP), không có bản tiếng Việt gốc.
17. Phân ngành theo Thông tư 40/2021 dài dòng, và thuế khoán hộ kinh doanh bỏ từ 2026 nên có thể đã lỗi thời [cần kiểm tra].

### Trung bình: trình bày

18. Công thức (S = 0,65×F..., L_ann, Pmax) nằm ngay trang quyết định.
19. Đánh số lộn xộn: 1, 1b, 5b đến 5h, A0 đến A6.
20. Màu không theo nhận diện: navy, teal, xanh sáng, xanh lá, cam, đỏ, nền vàng.
21. Không logo, không watermark, không yếu tố chống giả.
22. Trộn ngôn ngữ trong bản tiếng Anh.
23. Footer cắt hash, không có số trang x/y; trang 5 trống khoảng 60%.
24. Nhãn bị cắt ("St"), ký hiệu không định nghĩa ("I", "H = 0,80"), "sụt giảm 0 VND" kèm "đệm tiền mặt 15 ngày".
25. Không có tóm tắt bằng lời cho cán bộ tín dụng.
26. Viện dẫn chuẩn kiểm toán ISA/VSA 500/505 trong khi tự nói không phải kiểm toán; nên ghi "tham khảo".

## 3. Lộ trình đề xuất

### Tầng 1: làm ngay trong code (miễn phí, 2 đến 3 tuần)

**1.1 Kiểm tra cộng sổ tự động trước khi xuất PDF**
- Lý do: lỗi số 1 đến 5 ở trên. Một lỗi là mất hồ sơ.
- Cách làm: mọi con số hiển thị lấy từ một nguồn duy nhất (một object tổng hợp), thêm hàm `assert_footing()` kiểm tra tổng doanh thu = tổng bảng tháng, tỷ trọng cộng 100%, khớp ≤ tiền vào, số giao dịch khớp giữa các phụ lục, trạng thái tháng theo đúng quy tắc cảnh báo. Lỗi thì chặn xuất PDF. Bỏ cột Thuế/tháng giả.
- Chi phí: 3 đến 4 ngày dev.

**1.2 Trình bày doanh thu theo thứ bậc bằng chứng**
- Lý do: ngân hàng cho vay trên tiền vào tài khoản, không trên sổ tự ghi.
- Cách làm: ba dòng "Doanh thu qua ngân hàng (đã đối soát)", "Doanh thu có hóa đơn điện tử", "Doanh thu tự kê khai (chưa đối chứng)". Hạn mức gợi ý chỉ tính trên dòng đầu (hoặc dòng đầu cộng phần có hóa đơn GDT). Loại trùng khi một khoản xuất hiện ở cả ảnh hóa đơn và sao kê.
- Chi phí: 2 đến 3 ngày.

**1.3 Mã lý do (reason codes) và "Điều gì làm đổi hạng"**
- Lý do: Experian, D&B, Prism CashScore đều có 3 đến 4 yếu tố mã hóa; cán bộ chép thẳng vào tờ trình. S&P có mục triển vọng với điều kiện nâng/hạ hạng.
- Cách làm: từ điển mã cố định có phiên bản (VI/EN/ZH), tối đa 3 tích cực và 3 tiêu cực, không cho phép mâu thuẫn (cùng chỉ số không vừa + vừa -). Hộp 2 dòng: "Lên B nếu...", "Xuống D nếu...".
- Chi phí: 2 ngày.
- Nguồn: Experian Intelliscore sample, D&B BIR Snapshot, Equifax Prism attributes (mục 6).

**1.4 Bỏ mọi nói quá, sửa nhãn CIC và PD**
- Cách làm: "CIC-BACKED/Verified" thành "Báo cáo CIC do chủ hộ cung cấp, chưa đối chiếu trực tiếp với CIC". Bỏ dải PD, ghi "Hạng xếp thứ tự rủi ro, chưa hiệu chỉnh xác suất vỡ nợ (giai đoạn thí điểm)". Nếu có giới hạn hạng (89 điểm nhưng B) thì ghi rõ lý do ngay cạnh hạng. Trọng số cộng đúng 100%.
- Chi phí: 1 ngày.

**1.5 Dọn chữ demo, nội bộ; khối danh tính chuẩn CIC**
- Lý do: ngân hàng nhập liệu theo trường CIC (Quyết định 573/QĐ-NHNN ngày 29/03/2024 về hệ thống chỉ tiêu thông tin tín dụng).
- Cách làm: trường tên hộ, số đăng ký HKD, MST (trạng thái tra cứu), mã ngành VSIC, chủ hộ, CCCD che 6 số giữa, địa chỉ, năm hoạt động. Không in tên đầy đủ khách hàng cá nhân (chỉ "Khách hàng 1, 2..." hoặc che). Chặn xuất nếu còn chuỗi "Demo", "[", "docs/", hằng số in hoa.
- Chi phí: 1 đến 2 ngày.

**1.6 Khối kiểm soát tài liệu và nhà phát hành**
- Cách làm: mã báo cáo, phiên bản, ngày phát hành, ngày chốt dữ liệu, hiệu lực đến (phát hành + 90 ngày), thay thế bản nào, phiên bản phương pháp, trang x/y ở mọi trang. Khối nhà phát hành: tên pháp nhân, MST, địa chỉ, liên hệ, ô chữ ký số.
- Chi phí: 1 ngày.

**1.7 Hash trên chính file PDF và trang /verify thật**
- Lý do: hiện hash JSON, ngân hàng không kiểm tra được PDF.
- Cách làm: QR dạng `/verify/{id}`, không chứa dữ liệu cá nhân. Trang hiển thị: trạng thái (còn hiệu lực, hết hạn, thu hồi, đã thay thế), hạng, ngày phát hành, bên nhận bản sao; ô kéo thả PDF để tính SHA-256 trong trình duyệt và so khớp. Ghi log mỗi lượt xác minh để chủ hộ thấy ngân hàng nào đã kiểm tra. Dùng tên miền riêng (ví dụ verify.trustledger.vn) thay vercel.app.
- Chi phí: 3 đến 4 ngày dev, tên miền .vn khoảng 750.000 đ/năm [cần kiểm tra].

**1.8 Bản sao theo từng bên nhận, watermark**
- Cách làm: "Cấp cho: [Ngân hàng] ngày ... mã ...", mỗi ngân hàng một file và hash riêng, có thể thu hồi riêng. Footer microtext lặp hash. Ghi rõ: "Bản sao chỉ có giá trị khi xác minh tại /verify".
- Chi phí: 2 ngày.

**1.9 Bằng chứng đồng ý (consent receipt)**
- Lý do: dữ liệu tài chính là dữ liệu cá nhân nhạy cảm theo Nghị định 13/2023/NĐ-CP và Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 (hiệu lực 01/01/2026 [cần kiểm tra]). Ngân hàng không dùng được bằng chứng thu thập không có đồng ý hợp lệ.
- Cách làm: màn hình đồng ý theo từng mục đích, xác nhận OTP, lưu hash + thời gian + IP; in mã đồng ý trên PDF. Cam kết của chủ hộ bằng tiếng Việt là bản gốc.
- Chi phí: 3 ngày.

**1.10 Trang phương pháp công khai và nhúng dữ liệu máy đọc**
- Cách làm: `/methodology/v1.x` có changelog, bảng trọng số, định nghĩa hạng A đến E, 23 kiểm tra, giới hạn. Công thức chuyển khỏi trang 1. Nhúng `passport.json` vào PDF (fpdf2 hỗ trợ đính kèm file), hướng tới PDF/A-3 sau.
- Lý do: Thông tư 13/2018/TT-NHNN buộc ngân hàng tự thẩm định mô hình xếp hạng; họ không dùng hộp đen.
- Chi phí: 3 đến 5 ngày.

**1.11 Thiết kế lại PDF 4 trang** (xem mục 4 và file mockup)
- Chi phí: 6 đến 8 ngày dev trong fpdf2.

### Tầng 2: 1 đến 3 tháng (chi phí thấp)

**2.1 Chữ ký số tổ chức từ CA được cấp phép tại Việt Nam, chuẩn PAdES**
- Lý do: Luật 20/2023/QH15 và Nghị định 23/2025/NĐ-CP (hiệu lực 10/04/2025, thay NĐ 130/2018 và NĐ 48/2024): chữ ký số công cộng có giá trị pháp lý, ngân hàng kiểm tra được qua Root CA quốc gia. Tự ký không có giá trị. Ký bằng chứng thư gắn MST TrustLedger nghĩa là TrustLedger chịu trách nhiệm pháp lý về file.
- Cách làm: mua chứng thư tổ chức ký từ xa (VNPT SmartCA hoặc Viettel MySign có API SignHash). Dùng thư viện pyHanko chế độ "interrupted signing": pyHanko tính digest, CA ký hash, pyHanko nhúng chữ ký. Đơn vị phát hành phải là pháp nhân (TrustLedger JSC hoặc tương đương).
- Chi phí: gói tích hợp ký từ xa khoảng 350.000 đ đến vài chục triệu đồng/năm tùy hạn mức [cần báo giá]; 2 đến 4 tuần giấy tờ, 1 tuần tích hợp.
- Nguồn: Nghị định 23/2025 (thuvienphapluat), tài liệu tích hợp VNPT SmartCA, hướng dẫn API Viettel MySign.

**2.2 Dấu thời gian RFC 3161 và PAdES-B-LTA**
- Lý do: chứng minh thời điểm phát hành và không bị sửa, kiểm tra được cả sau khi chứng thư hết hạn (khoản vay 3 đến 5 năm).
- Cách làm: pyHanko `use_pades_lta=True, embed_validation_info=True`, TSA của nhà cung cấp được cấp phép theo QCVN 138:2025/BKHCN (Thông tư 51/2025/TT-BKHCN).
- Chi phí: 2 đến 3 ngày dev, phí TSA theo báo giá VNPT/Viettel.

**2.3 Chữ ký thứ hai cho nhà đầu tư nước ngoài (tùy chọn)**
- Lý do: chưa xác nhận được CA Việt Nam nào nằm trong danh sách AATL của Adobe, nên mở ở nước ngoài Adobe có thể báo "validity unknown".
- Cách làm: ký thêm bằng chứng thư AATL (GlobalSign, DigiCert, SSL.com). pyHanko hỗ trợ ký nối tiếp.
- Chi phí: khoảng 300 đến 600 USD/năm [cần báo giá].

**2.4 Đối chiếu hóa đơn điện tử với Tổng cục Thuế**
- Lý do: hóa đơn có mã cơ quan thuế tra cứu được (Nghị định 123/2020/NĐ-CP, sửa đổi bởi Nghị định 70/2025/NĐ-CP). Đây là dữ liệu "tại nguồn" đầu tiên có thể có.
- Cách làm: lưu mã tra cứu từng hóa đơn trong phụ lục, hiển thị "X% doanh thu khớp hóa đơn GDT". Sau đó kết nối qua nhà cung cấp hóa đơn (MISA, Viettel, VNPT) có API đọc. Gắn nhãn nguồn cho mọi dữ liệu: "Xác minh qua API", "Khớp GDT", "Người dùng tải lên".
- Chi phí: 2 đến 4 tuần.

**2.5 Ý kiến pháp lý về Nghị định 58/2021/NĐ-CP**
- Lý do: tránh rủi ro bị coi là cung ứng dịch vụ thông tin tín dụng không phép (vốn 30 tỷ, giấy chứng nhận NHNN).
- Cách làm: thuê công ty luật fintech xác nhận mô hình "khách hàng tự tạo và tự chia sẻ dữ liệu của mình". Không thu thập lịch sử trả nợ từ bên cho vay, không bán dữ liệu bên thứ ba.
- Chi phí: khoảng 30 đến 80 triệu đồng [cần báo giá].

**2.6 Pilot với 1 ngân hàng hoặc tổ chức tín dụng nhỏ**
- Lý do: quyết định chấp nhận nằm ở chính sách tín dụng nội bộ của từng ngân hàng (Thông tư 39/2016/TT-NHNN cho ngân hàng tự chọn tài liệu chứng minh). Đây là cửa duy nhất để vào danh mục chứng từ.
- Cách làm: MOU không ràng buộc với TPBank, VPBank hoặc MB (nhanh về số hóa), hoặc quỹ tín dụng nhân dân/công ty tài chính tiêu dùng. 100 đến 300 khoản vay hộ kinh doanh, passport là bằng chứng bổ trợ. Xin ngay từ ngân hàng mẫu báo cáo CIC thật và mẫu tờ trình tín dụng để khớp thứ tự trường.
- Chi phí: chủ yếu thời gian, phí pháp lý 2.000 đến 5.000 USD; 3 đến 9 tháng do ngân hàng quyết nhịp.

**2.7 Báo cáo thủ tục thỏa thuận trước (AUP, ISRS 4400)**
- Lý do: một công ty kiểm toán độc lập xác nhận quy trình làm đúng như mô tả (truy số liệu về sao kê, chạy lại 23 kiểm tra) mà không phải kiểm toán, khớp với dòng "không phải kiểm toán".
- Chi phí: 3.000 đến 10.000 USD với công ty kiểm toán nội địa (thành viên VACPA), 4 đến 8 tuần.

**2.8 Hội đồng cố vấn mô hình**
- Cách làm: 2 đến 3 người có tên tuổi (cựu trưởng phòng rủi ro tín dụng, kế toán CPA/ACCA, luật sư dữ liệu) ký duyệt từng phiên bản phương pháp; tên in trên trang phương pháp.
- Chi phí: 0,25 đến 1% cổ phần hoặc 200 đến 500 USD/tháng mỗi người.

### Tầng 3: dài hạn (6 đến 18 tháng)

**3.1 Kiểm chứng mô hình bằng dữ liệu khoản vay thật**
- Lý do: Plaid, Prism, MYbank đều chứng minh điểm số bằng tỷ lệ vỡ nợ theo hạng, Gini/KS. Bộ phận rủi ro mô hình của ngân hàng hỏi số này đầu tiên.
- Cách làm: thu kết quả 200 đến 500 khoản vay từ pilot, công bố bảng kiểm chứng hằng quý (cỡ mẫu, tỷ lệ trễ hạn theo hạng, PSI theo tháng). Sau đó thuê thẩm định mô hình độc lập.
- Chi phí: thẩm định độc lập 8.000 đến 30.000 USD, 2 đến 3 tháng, chỉ sau khi có dữ liệu.

**3.2 Sandbox NHNN (Nghị định 94/2025/NĐ-CP)**
- Lý do: chấm điểm tín dụng là một trong ba loại giải pháp được thử nghiệm (cùng Open API và P2P). "Đang trong sandbox NHNN" là tín hiệu mạnh nhất với ngân hàng Việt Nam. Lưu ý Nghị định 382/2026/NĐ-CP sửa đổi từ 06/10/2026, cần đọc trước khi nộp.
- Cách làm: nộp cùng ngân hàng đối tác.
- Chi phí: 3 đến 9 tháng.

**3.3 Kết nối Open API ngân hàng (Thông tư 64/2024/TT-NHNN, hiệu lực 01/03/2025)**
- Lý do: ngân hàng tin dữ liệu kéo qua API của chính họ hơn PDF sao kê khách tải lên (giống Plaid Assets được Fannie Mae chấp nhận).
- Cách làm: đăng ký bên thứ ba với 1 đến 2 ngân hàng, cung cấp API `/api/report/{id}` có xác thực để ngân hàng tự kéo JSON gốc.
- Chi phí: 3 đến 6 tháng mỗi ngân hàng, cần chuẩn an toàn thông tin.

**3.4 ISO/IEC 27001, sau đó SOC 2**
- Lý do: ngân hàng phải quản lý rủi ro bên cung cấp dịch vụ; chứng chỉ rút ngắn bảng hỏi an ninh.
- Chi phí: ISO 27001 khoảng 10.000 đến 25.000 USD, 4 đến 9 tháng. SOC 2 Type I cho nhà đầu tư Mỹ sau đó.

**3.5 Đảm bảo hợp lý hạn chế ISAE 3000 và bảo hiểm trách nhiệm nghề nghiệp**
- Chi phí: ISAE 3000 khoảng 20.000 đến 50.000 USD; bảo hiểm 2.000 đến 8.000 USD/năm [cần báo giá].

**3.6 Hợp tác PCB/CIC hoặc quỹ bảo lãnh tín dụng**
- Lý do: bảo lãnh chuyển rủi ro khỏi ngân hàng, thuyết phục hơn mọi định dạng báo cáo (Nghị định 34/2018/NĐ-CP sửa bởi NĐ 45/2024/NĐ-CP). Lưu ý quỹ phục vụ doanh nghiệp nhỏ và vừa; hộ kinh doanh có thể phải chuyển đổi lên doanh nghiệp.

**3.7 Chứng chỉ khả kiểm W3C (Verifiable Credential 2.0) và log chỉ ghi thêm**
- Cho đối tác nước ngoài và hệ thống tự động: hạn hiệu lực, danh sách thu hồi, chia sẻ chọn lọc (chỉ hạng và hạn mức). Ngân hàng Việt Nam chưa dùng, ưu tiên thấp. Khoảng 1 tuần.

## 4. Bố cục PDF mới (A4 dọc, 4 trang)

Mockup trang 1 và 2: `docs/passport-mockup.html`, ảnh `docs/passport-mockup.png`.

Nguyên tắc chung: một họ phông (Be Vietnam Pro hoặc Noto Sans, Noto Sans SC cho bản tiếng Trung), chữ thân 9pt, bảng 8pt, số căn phải. Màu: navy #0F1E4A và xanh #2563EB, nền xanh nhạt; chỉ huy hiệu hạng dùng thang màu, và hạng luôn kèm chữ để in đen trắng vẫn đọc được. Mọi trang có đầu trang (mã báo cáo, phiên bản, ngày, trang x/y) và chân trang (hash rút gọn, link xác minh). Bản tiếng Việt là bản gốc; bản EN/ZH cùng mã báo cáo.

**Trang 1: Tóm tắt quyết định**
1. Dải đầu: logo, "HỘ CHIẾU TÍN DỤNG / CREDIT PASSPORT", mã, phiên bản, QR.
2. Khối danh tính theo trường CIC.
3. Hộp kết luận: hạng + nhãn chữ, điểm trên thang 5 bậc, hạn mức gợi ý và căn cứ (DSCR), độ tin cậy dữ liệu, hiệu lực đến.
4. Bảng 6 chỉ số chính, tách doanh thu ngân hàng và doanh thu tự kê.
5. 3 yếu tố tích cực, 3 tiêu cực (mã lý do).
6. "Điều gì làm đổi hạng".
7. Dải độ phủ nguồn: sao kê, hóa đơn GDT, POS, biên lai, CIC (số tháng, trạng thái, trọng số).
8. Khối kiểm soát tài liệu. Chân trang: một dòng miễn trừ trỏ tới mục 4.3.

**Trang 2: Bằng chứng tài chính và đối soát**
2.1 Doanh thu 12 tháng theo 3 nguồn (bảng + biểu đồ cột nhỏ). 2.2 Ma trận đối soát ngân hàng, hóa đơn, POS với chênh lệch và trạng thái theo đúng quy tắc. 2.3 Dòng tiền và nghĩa vụ nợ, DSCR. 2.4 Tập trung khách hàng/nhà cung cấp (top 5, không in tên cá nhân).

**Trang 3: Kiểm tra toàn vẹn và rủi ro**
3.1 Bảng 23 kiểm tra (mã, tên, Đạt/Cảnh báo/Lỗi, tham chiếu bằng chứng), chỉ diễn giải mục cảnh báo/lỗi; mục "không áp dụng" phải ghi lý do. 3.2 Đối chiếu CIC (nguồn tải lên, ngày, nhóm nợ, số tổ chức cho vay). 3.3 Bất thường và ghi chú.

**Trang 4: Phương pháp, phạm vi và xác nhận**
4.1 Bảng trọng số và định nghĩa hạng, link phương pháp. 4.2 Sổ đăng ký bằng chứng: tên file, hash từng file, ngày tải. 4.3 Phạm vi và giới hạn (đầy đủ một lần). 4.4 Xác nhận và đồng ý của chủ hộ (OTP, thời gian, mã đồng ý). 4.5 Khối nhà phát hành, chữ ký số, hướng dẫn xác minh, lịch sử phiên bản.

## 5. Những điều KHÔNG nên hứa với ngân hàng

- Không nói passport thay thế báo cáo CIC, thẩm định tín dụng hay phân loại nợ của ngân hàng. Theo Thông tư 13/2018/TT-NHNN ngân hàng tự chịu trách nhiệm xếp hạng.
- Không gọi hạng là xác suất vỡ nợ (PD) cho tới khi có dữ liệu khoản vay thật để hiệu chỉnh.
- Không ghi "CIC-backed", "đã xác minh CIC" khi chỉ là file chủ hộ tải lên. Không nói TrustLedger truy cập CIC.
- Không nói "đã kiểm toán", "được NHNN công nhận", "được ngân hàng X chấp nhận" khi chưa có văn bản.
- Không hứa ngân hàng sẽ giải ngân hay hạn mức gợi ý là hạn mức được duyệt.
- Không khẳng định hash/QR chứng minh dữ liệu là thật: chúng chỉ chứng minh file không bị sửa sau khi phát hành.
- Không bán hay cung cấp điểm của người khác cho ngân hàng (rủi ro Nghị định 58/2021).
- Không gửi dữ liệu chi tiết ra nước ngoài (nhà đầu tư Trung Quốc, quốc tế) khi chưa có đánh giá chuyển dữ liệu ra nước ngoài; chỉ dùng bản tổng hợp hoặc ẩn danh.
- Không bỏ dòng "Không phải báo cáo kiểm toán, không phải báo cáo CIC". Giữ nó, nhưng chuyển xuống chân trang và trang 4.

## 6. Nguồn

Pháp luật Việt Nam
- Nghị định 23/2025/NĐ-CP (tiếng Anh): https://thuvienphapluat.vn/van-ban/thue-phi-le-phi/decree-23-2025-nd-cp-digital-signatures-and-trust-services-649650.aspx
- Nghị định 23/2025/NĐ-CP toàn văn: https://caselaw.vn/van-ban-phap-luat/411540-nghi-dinh-so-23-2025-nd-cp-ngay-21-02-2025-cua-chinh-phu-quy-dinh-ve-chu-ky-dien-tu-va-dich-vu-tin-cay
- Quy định mới về chữ ký điện tử (Cổng Hà Tĩnh): https://hatinh.gov.vn/vi/bai-viet/quy-định-mới-về-chữ-ky-điện-tử-va-dịch-vụ-tin-cậy
- VCCI, điều kiện kinh doanh dịch vụ tin cậy: https://vcci.com.vn/en/news/dieu-kien-kinh-doanh-dich-vu-tin-cay
- Thông tư 51/2025/TT-BKHCN, QCVN 138:2025: https://vbpl.moj.gov.vn/TW/Lists/vbpq/Attachments/186167/1.%20Thongtu%2051.docx
- Nghị định 58/2021/NĐ-CP: https://luatvietnam.vn/tai-chinh/nghi-dinh-58-2021-nd-cp-ve-hoat-dong-cung-ung-dich-vu-thong-tin-tin-dung-203481-d1.html
- Vốn tối thiểu 30 tỷ: https://vietnamfinance.vn/muon-cung-ung-dich-vu-thong-tin-tin-dung-phai-co-von-dieu-le-toi-thieu-30-ty-dong-d66349.html
- VBHN 35/2024/VBHN-NHNN: https://vbpl.vn/TW/Lists/vbpq/Attachments/171304/VBHN%2035.2024.VBHN.NHNN.doc
- Thông tư 64/2024/TT-NHNN: https://thuvienphapluat.vn/van-ban/Tien-te-Ngan-hang/Circular-64-2024-TT-NHNN-implementation-of-open-application-programming-interface-in-banking-sector-649174.aspx
- NHNN về Open API: https://sbv.gov.vn/en/w/open-api-tr%E1%BB%A5c-k%E1%BA%BFt-n%E1%BB%91i-m%E1%BB%9Bi-c%E1%BB%A7a-h%E1%BB%87-sinh-th%C3%A1i-t%C3%A0i-ch%C3%ADnh-s%E1%BB%91-vi%E1%BB%87t-nam
- Tạp chí Ngân hàng, an toàn Open API: https://tapchinganhang.gov.vn/bao-dam-an-toan-trong-viec-ket-noi-va-xu-ly-du-lieu-cua-khach-hang-khi-trien-khai-open-api-15537.html
- Tra cứu hóa đơn điện tử GDT: https://hoadondientu.gdt.gov.vn
- Nghị định 94/2025/NĐ-CP (sandbox): https://luatvietnam.vn/tai-chinh/nghi-dinh-942025nd-cp-co-che-thu-nghiem-co-kiem-soat-trong-linh-vuc-ngan-hang-399142-d1.html
- VCCI về sandbox: https://vcci.com.vn/en/news/chinh-phu-ban-hanh-co-che-thu-nghiem-fintech-co-kiem-soat
- PLO, ba loại giải pháp: https://plo.vn/ap-dung-co-che-thu-nghiem-fintech-co-kiem-soat-trong-nganh-ngan-hang-post858223.html
- VBHN có nhắc Nghị định 382/2026: https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/11/119-vbhn-nhnn.signed.pdf
- Thông tư 13/2018/TT-NHNN: https://vbpl.moj.gov.vn/TW/Lists/vbpq/Attachments/129006/TT%2013-2018-TT-NHNN.docx
- PwC Việt Nam về Thông tư 13: https://pwc.com/vn/en/media/media-articles/181122_tbnh_nghoangnam_cir13_en.pdf
- Thông tư 22/2023/TT-NHNN: https://thuvienphapluat.vn/van-ban/Tien-te-Ngan-hang/Circular-22-2023-TT-NHNN-Amendments-to-Circular-41-2016-TT-NHNN-595414.aspx?tab=1
- Quyết định 573/QĐ-NHNN: https://caselaw.vn/van-ban-phap-luat/585095-quyet-dinh-so-573-qd-nhnn-ngay-29-03-2024-ve-he-thong-chi-tieu-thong-tin-tin-dung
- Thông tư 03/2013/TT-NHNN: https://luatvietnam.vn/tai-chinh/thong-tu-03-2013-tt-nhnn-ngan-hang-nha-nuoc-viet-nam-76552-d1.html
- IFC, hệ thống thông tin tín dụng Việt Nam: https://ifc.org/content/dam/ifc/doc/2020/apec-2020-session1-credit-information-system-vn.pdf
- Nghị định 34/2018/NĐ-CP: https://www.vcci.com.vn/legal-document/nghi-dinh-342018nd-cp-ve-thanh-lap-to-chuc-va-hoat-dong-cua-quy-bao-lanh-tin-dung-cho-doanh-nghiep-nho-va-vua-do-chinh-phu-ban-hanh
- Đề xuất mới về quỹ bảo lãnh: https://vcci.com.vn/tin-tuc/bo-tai-chinh-de-xuat-quy-dinh-moi-ve-quy-bao-lanh-tin-dung-cho-doanh-nghiep-nho-va-vua

Kỹ thuật chữ ký số
- VNPT SmartCA tích hợp: https://doitac-smartca.vnpt.vn/help/document/TL_tich_hop_ban_hang_SmartCA_v1.0.pdf
- VNPT ký số từ xa: https://accgroup.vn/vnpt-chu-ky-so-tu-xa
- Viettel MySign API: https://viettel-ca.vn/ho-tro/viettelca/huong-dan-su-dung/h-ng-d-n-t-ch-h-p-api-k--ng-b-d-ch-v-mysign
- Thị phần chữ ký số: https://vietnamnet.vn/en/vnpt-viettel-and-intrust-ca-dominate-vietnam-s-digital-signature-market-2359522.html
- pyHanko: https://pyhanko.readthedocs.io/en/0.17.2/api-docs/pyhanko.sign.signers.pdf_signer.html
- pyHanko ký từ xa: https://github.com/MatthiasValvekens/pyHanko/discussions/377
- Adobe trust services: https://helpx.adobe.com/vn_vi/acrobat/kb/trust-services.html
- W3C Bitstring Status List: https://www.w3.org/TR/vc-status-list/

Tiền lệ quốc tế
- Plaid Assets và Fannie Mae D1C: https://plaid.com/blog/assets-d1c/
- HousingWire: https://www.housingwire.com/articles/43142-plaids-new-asset-verification-program-receives-day-1-certainty-approval-from-fannie-mae
- Fannie Mae DU validation FAQ: https://singlefamily.fanniemae.com/applications-technology/du-validation-service-resource-center/frequently-asked-questions
- Prism CashScore attributes: https://assets.equifax.com/marketing/US/assets/prism-cashscore-attributes.pdf
- Plaid LendScore: https://plaid.com/blog/how-we-built-lendscore/
- Sahamati, Account Aggregator: https://sahamati.org.in/wp-content/uploads/2026/01/Credit-Reimagined-H1-FY26-Abridged-1.pdf
- SIDBI GST Sahay: https://www.sidbi.in/gst-sahay
- IFC về MYbank: https://www.ifc.org/content/dam/ifc/doc/mgrt-pub/202008-d2e-mybank.pdf
- OJK POJK 29/2024: https://ojk.go.id/id/regulasi/Pages/POJK-29-2024-Pemeringkat-Kredit-Alternatif-PKA.aspx
- Makarim về POJK 29: https://www.makarim.com/news/ojk-issues-long-awaited-regulation-on-alternative-credit-scoring
- KPMG, AUP cho dữ liệu khoản vay: https://assets.kpmg.com/content/dam/kpmg/uk/pdf/2023/06/global-portfolio-agreed-upon-portfolio.pdf

Mẫu trình bày
- D&B BIR Snapshot: https://www.dnb.com/content/dam/english/dnb-solutions/DNB_2019_BIR-Snapshot-Report.pdf
- D&B risk assessment: https://docs.dnb.com/credit/en-GB/viewing_a_report/risk_assessment
- Experian Intelliscore sample: https://www.experian.com/content/dam/marketing/na/assets/bis/business-information/brochures/ip-blended-sample-ipv2.pdf
- S&P credit reports guide: https://insight.spglobal.com/story/credit-reports-guide-2022/page/2

Chưa kiểm chứng trong đợt này: Codat/Validis, Baihang, bố cục Experian chi tiết, danh sách AATL, giá các gói CA, nội dung sửa đổi của Nghị định 382/2026, khả năng hộ kinh doanh được bảo lãnh tín dụng.

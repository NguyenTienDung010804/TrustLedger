# TrustLedger v2 — hợp đồng API (base http://localhost:8000/api/v1, JSON, Bearer JWT)
Vai trò: hkd | bank. Tài khoản demo (mật khẩu Demo1234): cafe@demo.vn, nongsan@demo.vn, thoitrang@demo.vn (hkd); canbo@nganhangxanh.vn (bank "Ngân hàng Xanh Demo"), canbo@nganhangsao.vn (bank "Ngân hàng Sao Demo"). Seed 12 tháng giao dịch; cafe đã consent cho Ngân hàng Xanh.

POST /auth/login {email,password} -> {access_token, user:{id,email,role,name,business_id?,bank_id?}}
POST /auth/register {email,password,name,business_name,tax_code,industry_group(1-4),agree:true} -> như login
GET  /auth/me -> user
GET  /banks -> [{id,name}]
# HKD
GET  /dashboard -> {income,expense,net,revenue_12m,threshold_pct,monthly:[{month:"2026-01",income,expense,loan_in}],recent:[tx]}   (income = doanh thu, KHÔNG gồm tiền vay 'Vốn vay'; loan_in tách riêng)
GET  /transactions?q=&category=&page=1 -> {items:[tx],total}; tx={id,date,amount,direction:"in"|"out",description,counterparty,category,category_by,is_anomaly,source_kind}
PATCH /transactions/{id} {category}
GET  /categories -> [string]
POST /ingest/file (multipart file: .csv/.xlsx/.xml) -> {added,duplicates}
POST /ingest/photo (multipart image) -> {draft:[{date,amount,direction,description}]}   (Claude vision; 503 {detail} nếu chưa có ANTHROPIC_API_KEY)
POST /ingest/photo/confirm {items:[...]} -> {added}
GET  /forecast?days=30|90&opening_balance= -> {points:[{date,actual?,forecast?,low?,high?}],shortfall_date?,message,balance_estimated:bool,avg_daily_net,confidence:"80%"}
     (actual = số dư lùi từ số dư hôm nay; opening_balance = số dư hiện tại, được lưu lại; thiếu thì balance_estimated=true)
GET  /health -> {score,grade:"A".."E",pillars:[{key,name,score,max,reason}]}   (không token: {status:"ok"|"degraded",db})
GET  /trust -> {score,tiers:[{tier,label,count,pct}],anomalies:[tx]}
GET  /books/s1a -> {kind:"S1A",rows:[{date,description,amount}],total}  
GET  /books/s2a?year=YYYY&quarter=1..4 -> {kind:"S2A",year,quarter,industry,rate,vat_rate,pit_rate,legal_basis,revenue_exempt,year_revenue,rows:[{month,revenue,vat,pit}],total_revenue,total_tax,note?}
     (kỳ theo năm/quý dương lịch; doanh thu năm <= revenue_exempt thì vat=pit=0, note="Doanh thu dưới ngưỡng chịu thuế")
GET  /passport?lang=vi|en -> {business:{name,tax_code,industry,industry_group},lang,score(S),financial_score(F),grade,revenue_12m,avg_monthly_net,
       reasons:[string],suggested_limit, evidence, metrics, pillars, monthly, limit_calc, appendix, audit, document, methodology_version}
     evidence: {score:0-100,grade:'A'..'E',level:"high"|"medium"|"low"|"insufficient",level_label,coverage_pct,
                sources:[{kind,label,tier:'A'|'B'|'C'|'D',tier_label,weight:0-1 (hiệu lực, sau khớp chéo),base_weight,tx_count,amount_share_pct,rationale}],
                notes:[string],components:{R,C,X,T,P},tier_mix:{A,B,C,D} (% số tiền),external_coverage(0-1),reconciled_ratio(0-1|null),
                flags:[key],flag_details:[string],caps_applied:[string],cap_keys:[key]}
     metrics: {months_of_data,revenue_12m,revenue_12m_weighted,expense_12m,net_12m,avg_monthly_revenue,median_monthly_revenue,avg_monthly_net,
               margin_pct,revenue_cv_pct,growth_3m_pct,anomaly_pct,cash_buffer_days|null,max_monthly_drawdown|null,dscr_at_limit|null,last_data_date}
     pillars: [{key,name,score,max,weight_pct,reason}]  (5 trụ tài chính max 20, weight_pct 14; trụ "evidence" max 100, weight_pct 30)
     monthly: [{month:'YYYY-MM',income,expense,net}] (12 tháng)
     limit_calc: {rv,ncf,existing_debt_service,pmax,l_rev,l_dscr,haircut,grade_factor,dscr,min_dscr,tenor,rate,cap,limit}
     document: {id:"TL-YYYY-XXXXXXXX",issued_at,valid_until(+30 ngày),sha256(hex, JSON chuẩn hóa sort_keys, không gồm document/consent),verify_url}
       Nội dung không đổi -> dùng lại tài liệu còn hạn (cùng id). verify_url = {PUBLIC_BASE_URL hoặc base của request}/verify/{id}.
     Mọi văn bản (label, reasons, rationale, notes, tên trụ) theo ?lang (mặc định vi; giá trị khác -> 422).
GET  /passport/pdf?lang=vi|en -> application/pdf (attachment). Ghi audit "passport.pdf" (+ "passport.issue" khi phát hành tài liệu mới).
     PHƯƠNG PHÁP (TL-EVID-1.0, ISA/VSA 500 A31): hạng/trọng số theo source_kind: bank_api/e_invoice_verified A 1.0; tax_filing A 0.9;
       bank (sao kê tải lên) B 0.8; pos_platform B 0.75; e_invoice C 0.7; file C 0.5; photo D 0.3; manual D 0.2; khớp chéo -> max(w,0.9).
       E = round(100·(0.35R + 0.25·min(1,C/0.8) + 0.20X + 0.10T)/0.90) − P; F = 5 trụ tài chính trên sổ có doanh thu × (0.5+0.5w);
       S = 0.7F + 0.3E; hạng A≥80 B≥65 C≥50 D≥35 E; giới hạn: E<40 tối đa D & hạn mức 0, E<60 tối đa C, E<80 tối đa B, <3 tháng/không có A-B tối đa C.
       Hạn mức = floor_1M(min(2·Rv, L_DSCR)·H·hệ số hạng) ≤ PASSPORT_LIMIT_CAP (1 tỷ); DSCR tối thiểu 1.25; n=PASSPORT_TENOR_MONTHS(12), r=PASSPORT_RATE_PCT(12).
POST /passport/stress {loan_amount(0<x<=5e10),months(1-360),rate_pct(0-50)} -> {scenarios:[{name,dscr,ok}],monthly_payment,existing_debt_service}
     DSCR = (doanh thu TB tháng × hệ số − chi phí hoạt động TB, trừ 'Trả nợ vay') / (khoản trả mới + 'Trả nợ vay' TB hiện có)
GET  /consents -> [{id,bank_id,bank_name,scopes,purpose,created_at,expires_at,revoked_at,active}]   (thời gian ISO UTC có 'Z')
POST /consents {bank_id,scopes:["passport"|"monthly"|"health"|"stress"] (>=1),purpose(<=300),days(1-180)}
     Phạm vi: passport=hộ chiếu tín dụng, monthly=thu chi theo tháng, health=sức khỏe tài chính, stress=ngân hàng được thử khoản vay.
     Mỗi ngân hàng chỉ 1 quyền hiệu lực: tạo mới sẽ thu hồi quyền cũ.
GET  /audit -> [{at,action,label,actor_name,is_bank,detail}]  (50 mục mới nhất: ai đã xem/làm gì với dữ liệu của bạn)
POST /consents/{id}/revoke
POST /ai/chat {messages:[{role:"user"|"assistant",content(<=2000)}] (1-20, cuối là user)} -> {reply}   (503 thiếu key; 429 nếu >30 lượt AI/giờ)
     /ingest/photo: jpeg/png/webp/gif, <=5 MB (413/415). /ingest/file: <=2 MB, <=5000 dòng. /auth/login: 429 sau 10 lần sai/15 phút.
# BANK
GET  /bank/profiles -> [{business_id,name,industry,score|null,grade|null,scopes,expires_at}]  (score/grade null nếu không có scope passport)
GET  /bank/profiles/{business_id}?lang=vi|en -> {consent, passport?, monthly?, health?}   (chỉ các khóa có trong scopes; 403 nếu không có consent; passport cùng cấu trúc /passport, có document)
GET  /bank/profiles/{business_id}/pdf?lang=vi|en -> application/pdf (cần scope passport, 403 nếu thiếu; PDF có thông tin consent). Audit "bank.passport_pdf".
POST /bank/profiles/{business_id}/stress {loan_amount,months,rate_pct}   (403 "Doanh nghiệp không chia sẻ phạm vi này" nếu thiếu scope stress)
# PUBLIC (không cần đăng nhập)
GET  /verify/{doc_id} -> {valid,id,business_name_masked,issued_at,valid_until,sha256,grade,revoked}
     valid = mã băm khớp payload đã lưu && chưa thu hồi && còn hạn. Mã không tồn tại -> 200 {valid:false,id, các trường khác null, revoked:false}.
     Giới hạn 30 yêu cầu/phút/IP (429). Frontend: trang /verify/:id.
Lỗi: mọi lỗi trả {detail} tiếng Việt; 422 kiểm tra dữ liệu: {detail:"Dữ liệu không hợp lệ: <trường>",errors}

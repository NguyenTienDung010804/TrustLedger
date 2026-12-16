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
GET  /passport -> {business:{name,tax_code,industry},score,grade,revenue_12m,avg_monthly_net,reasons:[string],suggested_limit}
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
GET  /bank/profiles/{business_id} -> {consent, passport?, monthly?, health?}   (chỉ các khóa có trong scopes; 403 nếu không có consent)
POST /bank/profiles/{business_id}/stress {loan_amount,months,rate_pct}   (403 "Doanh nghiệp không chia sẻ phạm vi này" nếu thiếu scope stress)
Lỗi: mọi lỗi trả {detail} tiếng Việt; 422 kiểm tra dữ liệu: {detail:"Dữ liệu không hợp lệ: <trường>",errors}

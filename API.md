# TrustLedger v2 — hợp đồng API (base http://localhost:8000/api/v1, JSON, Bearer JWT)
Vai trò: hkd | bank. Tài khoản demo (mật khẩu Demo1234): cafe@demo.vn, nongsan@demo.vn, thoitrang@demo.vn (hkd); canbo@nganhangxanh.vn (bank "Ngân hàng Xanh Demo"), canbo@nganhangsao.vn (bank "Ngân hàng Sao Demo"). Seed 12 tháng giao dịch; cafe đã consent cho Ngân hàng Xanh.

POST /auth/login {email,password} -> {access_token, user:{id,email,role,name,business_id?,bank_id?}}
POST /auth/register {email,password,name,business_name,tax_code,industry_group(1-4),agree:true} -> như login
GET  /auth/me -> user
GET  /banks -> [{id,name}]
# HKD
GET  /dashboard -> {income,expense,net,revenue_12m,threshold_pct,monthly:[{month:"2026-01",income,expense}],recent:[tx]}
GET  /transactions?q=&category=&page=1 -> {items:[tx],total}; tx={id,date,amount,direction:"in"|"out",description,counterparty,category,category_by,is_anomaly,source_kind}
PATCH /transactions/{id} {category}
GET  /categories -> [string]
POST /ingest/file (multipart file: .csv/.xlsx/.xml) -> {added,duplicates}
POST /ingest/photo (multipart image) -> {draft:[{date,amount,direction,description}]}   (Claude vision; 503 {detail} nếu chưa có ANTHROPIC_API_KEY)
POST /ingest/photo/confirm {items:[...]} -> {added}
GET  /forecast?days=30|90 -> {points:[{date,actual?,forecast?,low?,high?}],shortfall_date?:string,message}
GET  /health -> {score,grade:"A".."E",pillars:[{key,name,score,max,reason}]}
GET  /trust -> {score,tiers:[{tier,label,count,pct}],anomalies:[tx]}
GET  /books/s1a -> {kind:"S1A",rows:[{date,description,amount}],total}  ; /books/s2a -> {kind:"S2A",rate,rows:[{month,revenue,vat,pit}],total_revenue,total_tax}
GET  /passport -> {business:{name,tax_code,industry},score,grade,revenue_12m,avg_monthly_net,reasons:[string],suggested_limit}
POST /passport/stress {loan_amount,months,rate_pct} -> {scenarios:[{name,dscr,ok}]}
GET  /consents -> [{id,bank_id,bank_name,scopes,purpose,expires_at,revoked_at,active}]
POST /consents {bank_id,scopes:[string],purpose,days(<=180)}
POST /consents/{id}/revoke
POST /ai/chat {messages:[{role,content}]} -> {reply}   (503 nếu thiếu key)
# BANK
GET  /bank/profiles -> [{business_id,name,industry,score,grade,expires_at}]  (chỉ consent còn hạn của bank mình)
GET  /bank/profiles/{business_id} -> {passport, monthly, health, consent}   (403 nếu không có consent)
POST /bank/profiles/{business_id}/stress {loan_amount,months,rate_pct}

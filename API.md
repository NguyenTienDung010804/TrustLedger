# TrustLedger v2: hợp đồng API (base http://localhost:8000/api/v1, JSON, Bearer JWT)
Vai trò: hkd | bank. Tài khoản demo (mật khẩu Demo1234): cafe@demo.trustledger.app (Corner Brew Coffee, tốt, hạng B), produce@demo.trustledger.app (Green Valley Produce, C, 10 tháng), fashion@demo.trustledger.app (Urban Thread Boutique, HỒ SƠ GIAN LẬN, bị chặn), grocery@demo.trustledger.app (Sunrise Mini Mart, 4 tháng, đang xây dựng lịch sử) (hkd); banker@greenbank.demo (bank "Green Bank (Demo)"), banker@starbank.demo (bank "Star Bank (Demo)"). Seed 12 tháng giao dịch, dữ liệu demo bằng tiếng Anh; cafe đã consent cho Green Bank (Demo). Khóa danh mục giao dịch (category) giữ nguyên tiếng Việt, giao diện dịch nhãn. Seed idempotent; tự xóa tài khoản demo cũ @demo.vn và 2 cán bộ ngân hàng demo cũ, đổi tên ngân hàng demo cũ tại chỗ.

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
     document: {id:"TL-YYYY-XXXXXXXXXXXXXXXX (16 hex)",issued_at,valid_until(+30 ngày),sha256(hex, JSON chuẩn hóa sort_keys, không gồm document/consent),verify_url}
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
POST /consents (409 {detail:{code:"passport_blocked",status,reasons,message}} nếu có scope passport mà hộ chiếu bị chặn hoặc chưa có cam kết của chủ hộ) {bank_id,scopes:["passport"|"monthly"|"health"|"stress"] (>=1),purpose(<=300),days(1-180)}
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
GET  /verify/{doc_id} -> {valid,id,business_name_masked,issued_at,valid_until,sha256,grade,revoked,expired,model_version}
     valid = mã băm khớp payload đã lưu && chưa thu hồi && còn hạn. Mã không tồn tại -> 200 {valid:false,id, các trường khác null, revoked:false}.
     Giới hạn 30 yêu cầu/phút/IP (429, đếm trong CSDL nên dùng chung mọi instance). Frontend: trang /verify/:id.
Lỗi: mọi lỗi trả {detail} tiếng Việt; 422 kiểm tra dữ liệu: {detail:"Dữ liệu không hợp lệ: <trường>",errors}

# TL-SCORE-3.0 (thay thế mô tả TL-EVID-1.0 ở trên khi có khác biệt). Chi tiết: docs/METHODOLOGY.md
GET  /passport?lang= -> như trên, thêm các khóa:
     score(S), score_raw, financial_score(F), evidence_score(E), integrity_I(0-1), grade, grade_label,
     status:"ok"|"draft"|"building"|"under_review"|"blocked", status_label, status_reasons:[key], shareable:bool,
     reason_codes:[{code:"R01".."R14"|"P01".."P06",polarity:"negative"|"positive",points,text}] (tối đa 4 âm + 3 dương),
     suggested_limit, simplified_appraisal:bool, simplified_appraisal_label|null,
     pillars:[{key:"capacity"|"stability"|"history"|"tax"|"conduct"|"evidence",name,score(0-100),max:100,weight_pct(30/20/15/15/20; evidence 35 = tỷ trọng trong S),reason,
               signals:[{key,score|null,value,weight,label}]}],
     integrity:{status:"clear"|"review"|"alert",I,label,high_count,critical,excluded_count,excluded_amount,
                signals:[{id:"IG01".."IG23",code,severity:"info"|"warn"|"high"|"critical",value,threshold,evidence_ids,text_owner,text_bank}],
                flags:[{id,severity,text}],
                checks:[{id,code,name,result:"pass"|"fail"|"n/a",passed:bool|null,severity|null,value,threshold,detail}] (luôn đủ 23 quy tắc)},
     pd_band:{grade,band,indicative_pd_pct,calibrated:false,label,note,table:[{grade,s_range,grade_factor,band}]},
     assurance:{scope,completeness_pct,period_from,period_to,cutoff,freshness_days,stale,gap_months,onboarding_batch_date,
                reconciliation:{external_confirmed_pct,matched_pct,months:[{month,ledger_revenue,bank_credits,matched_pct,unmatched_amount,tax_declared|null,variance_pct,status:"green"|"amber"|"red"}]},
                model_version,params_hash,limitations:[string],representation:{at,version}|null},
     period:{period_start,period_end,data_cut_off,freshness_days,stale,completeness_pct,gap_months,onboarding_batch_date},
     business: thêm mst_verified:false, mst_note, sector, sector_label, owner_masked,
     limit_calc:{rv,ncf,existing_debt_service,pmax,l_rev(3·Rv),l_ann(30% DT xác minh 12T),l_dscr,l_first(15%),binding,haircut,grade_factor,integrity_multiplier,dscr,min_dscr,tenor,rate,cap(500tr),limit,verified_revenue_12m},
     governance:{model_version,params_hash,changelog,validation,no_retroactive}, model_version:"TL-SCORE-3.0", params_hash,
     evidence: tier ∈ A|B+|B|B-|C+|C|D|D-; tier_mix (8 khóa), tier_mix_grouped{A,B,C,D}, ab_share, unmatched_count; components.P luôn 0,
     metrics: thêm verified_revenue_12m, excluded_revenue, trend_pct_per_month, cash_buffer_months, dscr_reference, top1_payer_pct,
              repeat_payer_pct, late_entry_pct, einvoice_share_pct, ab_share_pct, integrity_I, existing_debt_service,
     document: thêm model_version, params_hash, prev_id; verification:{superseded_by|null, previous_versions:[{id,issued_at,sha256,grade,revoked}]},
     suggestions:[...] (CHỈ góc nhìn chủ hộ; không có trong /bank/profiles, không nằm trong sha256).
     Mục suggestion: {id ("S01".."S17", S11 có hậu tố "-IGxx"),rule,kind,action:"upload_bank"|"upload_einvoice"|"upload_cic"|"consistency"|"reduce_cash"|"other",
                      priority(1..),effort(1-3),est_points,impact_points(=est_points),est_limit_delta,title,body,detail(=body),
                      progress:{current,target,unit:"months"|"pct",text}|null}  (tối đa 6; sắp theo est_points/effort; S15 cam kết luôn đầu nếu thiếu)
GET  /passport/suggestions?lang= -> {score,grade,items:[suggestion]}
GET  /passport/summary?lang= -> {grade,grade_label,score,financial_score,evidence_score,integrity_I,integrity_status,integrity_label,status,status_label,
       status_reasons,shareable,suggested_limit,simplified_appraisal,pd_band,reason_codes(3 âm),positive_codes(3),suggestions(3),suggestions_total,
       delta_vs_last_month:{as_of,score,grade_prev,limit}|null,months_of_data,model_version}   (không phát hành tài liệu, dùng cho màn hình chính)
GET  /representation?lang= -> {version:"REP-1.0",title,items:[4 câu cam kết],accepted:bool,accepted_at|null}
POST /representation {version,accept_all:true} -> {accepted,version,accepted_at}   (lưu IP, thời điểm, phiên bản; audit "representation.accept")
GET  /debts -> [{id,lender,monthly_payment,outstanding,debt_group(1-5),declared_at,none}]
POST /debts {lender,monthly_payment,outstanding,debt_group(1-5)} hoặc {none:true} (khai báo không có khoản vay) -> debt
DELETE /debts/{id}
     Nhóm nợ 3-5 (Thông tư 11/2021) hoặc tín hiệu critical (vd IG16 nợ ẩn) => grade D, hạn mức 0, status "blocked", chia sẻ trả 409.
     Thiếu cam kết của chủ hộ => status "draft" (hoặc "building" nếu < 6 tháng), shareable=false, chia sẻ trả 409.
Mô hình dữ liệu mới: Transaction.created_at/import_batch_id/edited_count; DebtDeclaration; Representation; Business.owner_name/sector/
     declared_revenue_12m/tax_filing_date; PassportDocument.model_version/params_hash/prev_id; AuditLog.prev_hash (chuỗi băm, chỉ ghi thêm).
     Cấu hình qua env: PASSPORT_LIMIT_CAP (500000000), EINV_THRESHOLD (1000000000), PASSPORT_RATE_PCT, PASSPORT_TENOR_MONTHS.

## Báo cáo CIC (hộ chiếu có CIC xác thực)

Chủ hộ tự tra cứu báo cáo CIC (ứng dụng CIC Credit Connect / cic.gov.vn) rồi tải PDF lên hoặc nhập số liệu. Hệ thống KHÔNG BAO GIỜ nhận tài khoản/mật khẩu CIC.
Báo cáo chỉ được tính khi ngày báo cáo <= 90 ngày. Env: DEMO_MODE (mặc định true) bật endpoint mô phỏng.

Kiểu CicReport (dùng trong reports/requests/report/request):
  {id, source:"upload"|"manual"|"assisted", report_date:"YYYY-MM-DD"|null, cic_score:int|null, score_band:"good"|"fair"|"weak"|null,
   debt_group:1-5|null (null = bản nháp/yêu cầu chưa xong, chưa được tính), total_outstanding:int|null, lenders_count:int|null,
   monthly_debt_service:int|null, has_bad_debt_5y:bool, card_overdue:bool, file_sha256:str|null, parsed_ok:bool, verified:bool,
   request_status:"pending"|"processing"|"done"|null, consent_version:str|null, consent_at:iso|null, created_at:iso}

Khối cic (trong /passport, /passport/summary, /bank/profiles/{id}.passport khi đồng ý có scope passport, GET /cic):
  cic:{status:"none"|"pending"|"verified"|"self_reported"|"stale", source:"upload"|"manual"|"assisted"|null, verified:bool,
       report_date:"YYYY-MM-DD"|null, age_days:int|null, debt_group:1-5|null, cic_score:int|null, score_band:str|null,
       total_outstanding:int|null, monthly_debt_service:int|null, lenders_count:int|null, has_bad_debt_5y:bool|null,
       card_overdue:bool|null, bonus_points:0-5, badge:bool (verified + nhóm 1 + không nợ xấu + không bị loại trực tiếp),
       request_status:"pending"|"processing"|"done"|null, note:str (theo lang),
       verified_signals:["debt_declared","debt_group"]|[]}   (verified_signals chỉ có trong payload hộ chiếu)
  Payload hộ chiếu thêm: metrics.cic_debt_service, limit_calc.cic_debt_service; cap key "cic_group2"; status_reasons có thể gồm
  "cic_verified" | "cic_self_reported" | "cic_bad_debt_5y"; integrity IG23 (CIC_UNDECLARED_DEBT, threshold "none_declared"|"group_understated"|"outstanding_understated");
  suggestion S16 (kind "attach_cic", action "upload_cic") và S17 (kind "refresh_cic", action "upload_cic").
  /bank/profiles (danh sách): mỗi dòng có scope passport thêm cic_badge:bool, cic_status.

GET    /cic?lang= -> {cic, reports:[CicReport] (upload/manual + assisted đã done), requests:[CicReport] (assisted),
                      consent_version:"CIC-CONSENT-1.0", consent_text, privacy_note, max_age_days:90, demo_mode:bool}
POST   /cic/upload?lang= (multipart, file=PDF <= 5 MB, phải bắt đầu bằng %PDF, sai -> 422, quá lớn -> 413)
       -> {report:CicReport, parsed_ok:bool, verified:bool, missing:[field], needs_confirmation:bool, prefill:{field:value},
           ...toàn bộ khối GET /cic}
       parsed_ok=false: lưu bản nháp (debt_group null, không tính điểm); chủ hộ xác nhận qua POST /cic/manual với report_id.
       Cùng tệp (cùng sha256) tải lại sẽ cập nhật bản ghi cũ.
POST   /cic/manual?lang= {report_id?:int, report_date:"YYYY-MM-DD" (không ở tương lai, <= 5 năm), cic_score?:150-850, debt_group:1-5,
                          total_outstanding?:int, monthly_debt_service?:int, lenders_count?:0-50, has_bad_debt_5y?:bool, card_overdue?:bool}
       -> {report:CicReport (verified=false), ...khối GET /cic}   (report_id của yêu cầu assisted -> 422; của doanh nghiệp khác -> 404)
POST   /cic/request?lang= {consent:true, consent_version:"CIC-CONSENT-1.0"} -> {request:CicReport(request_status:"pending"), ...khối GET /cic}
       consent=false hoặc sai phiên bản -> 422; đã có yêu cầu pending/processing -> 409. Lưu consent_text, consent_at; audit "cic.request".
POST   /cic/request/{id}/simulate?lang= (chỉ khi DEMO_MODE, nếu không -> 404) pending -> processing -> done (số liệu suy ra từ khai báo nợ, verified=true)
       -> {request:CicReport, ...khối GET /cic}
DELETE /cic/{id}?lang= -> {deleted:id, ...khối GET /cic}   (xóa báo cáo hoặc hủy yêu cầu; audit "cic.delete")
Seed demo: cafe nhóm 1 (dư nợ 50tr, trả 5tr/tháng, điểm 652, verified, 20 ngày); produce chưa có; fashion nhóm 2, thẻ quá hạn (38tr, 548, 35 ngày).

## Agent (cần token hộ kinh doanh)
```
GET  /agents/status -> {ai:{enabled, providers[], model, free_model}, worker:{secret_configured, mode: cron|inline}}
POST /agents/cashflow/run {lang: vi|en} -> job {id, status, finished_at, error, result}
     result: {reconciliation, receivables{count, amount, aging, items}, forecast{end_balance, min_balance, min_date, shortfall_date},
              alert|null, missing_months[], actions[{code, to, text}], summary{text, source: llm|template}}
GET  /agents/cashflow -> {last: job|null, pending: job|null}
GET  /agents/tax?year=&period=year|Q1..Q4|M1..M12&lang= -> {rate, threshold, year_revenue, exempt, rows[{month, revenue, vat, pit,
     evidence_count, evidence_ids, evidence_link}], totals, flags[], deadlines[], draft{...}, disclaimer}
POST /agents/tax/ask {question, lang} -> {answer, citations[{id, source}], source: llm|template, disclaimer}
GET|POST /agents/worker  header X-Worker-Secret hoặc Authorization: Bearer <CRON_SECRET> (Vercel Cron) -> {processed: [job ids]}   (403 nếu chưa đặt khóa nào, 401 nếu sai)
```
Biến môi trường: `GROQ_API_KEY`, `GROQ_MODEL`, `CEREBRAS_API_KEY`, `CEREBRAS_MODEL`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `CLOUDFLARE_MODEL`, `LLM_TIMEOUT_S`, `WORKER_SECRET`, `REVENUE_EXEMPT`. Không có khóa LLM nào: mọi agent dùng mẫu cố định. Lượt chạy agent và câu hỏi tính vào giới hạn AI 30 lượt/giờ.

## Bảo mật và kiểm toán

GET  /audit/verify  (đã đăng nhập) -> {ok, checked, first_broken_id}   Kiểm tra chuỗi băm của nhật ký kiểm toán.
GET  /health  (không đăng nhập) -> {status: ok|degraded}

Giới hạn tần suất (429, có header Retry-After): đăng nhập 60 lần/15 phút/IP và 10 lần sai/15 phút cho mỗi cặp IP + email; đăng ký 5 lần/giờ/IP; xác minh 30 lần/phút/IP.
Ngôn ngữ thông báo lỗi: ?lang=en, header X-Lang: en, hoặc Accept-Language bắt đầu bằng en. Mặc định tiếng Việt.
Báo cáo CIC tải lên luôn có verified=false (tự khai); trường looks_like_cic cho biết tệp có dấu hiệu báo cáo CIC hay không.
POST /cic/request/{id}/simulate chỉ dùng được với DEMO_MODE bật và tài khoản demo (@demo.trustledger.app); trường hợp khác trả 404.

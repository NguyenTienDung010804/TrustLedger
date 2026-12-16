# TrustLedger: final pricing spec (A) and free agent architecture (B)

These sources were not checked online. Items marked [OK] come from own knowledge (mid 2026) and need checking before launch. No files were edited.

---

## A. Pricing spec (ready for a bilingual VI/EN pricing page)

### A1. Page header

- VI: "Sổ sách miễn phí mãi mãi. Chỉ trả tiền cho công cụ giúp bạn thu tiền, nộp thuế và vay vốn."
- EN: "Bookkeeping free forever. Pay only for tools that help you collect cash, file tax and get a loan."
- Billing toggle: Tháng / Năm. Yearly is selected by default and labelled "Tiết kiệm 2 tháng / Save 2 months".
- Fairness banner: "Chúng tôi không bao giờ thu phí dựa trên điểm tín dụng hay hạn mức vay của bạn. / We never charge based on your score or your loan limit."

### A2. Owner plans

| Plan (VI / EN) | Monthly | Yearly | Rationale |
|---|---|---|---|
| Miễn phí / Free | 0 | 0 | This plan brings in users. More data makes the passport stronger, and stronger passports bring bank revenue (the model Wave and Credit Karma use [OK]). |
| Chuyên nghiệp / Pro (Phổ biến nhất) | 99,000 | 990,000 (about 82.5k per month) | Below KiotViet's entry tier of about 150k (https://www.kiotviet.vn/bang-gia-phan-mem-kiotviet/ [OK]), so an owner can add it next to their POS without a new budget decision. 99k is the strongest charm price, and 990k sits under the 1M mental threshold. |
| Doanh nghiệp / Business | 249,000 | 2,490,000 | Matches the top of what household businesses spend on POS. It is partly a decoy that makes Pro look like the obvious pick, and it serves owners with several branches or VAT-heavy households. |

Yearly pricing equals "2 months free", about 17% off. That matches KiotViet, Sapo (https://www.sapo.vn/bang-gia.html) and Shopify norms [OK].

### A3. Feature matrix (one row per feature)

| Feature (VI / EN) | Free | Pro | Business |
|---|---|---|---|
| Sổ thu chi / Income and expense book | Unlimited | Unlimited | Unlimited |
| Cửa hàng / Locations | 1 | 1 | 3 (+79k per month per extra) |
| Người dùng / Users | 1 | 2 | 5 |
| Hộ chiếu tín dụng / Credit passport | Yes, 2 shares per month | Unlimited shares | Unlimited, plus a branded PDF |
| Chứng từ tải lên / Evidence uploads | 50 per month | 1,000 per month | 5,000 per month |
| Đồng bộ sao kê / Bank sync | Manual CSV | Auto-sync 1 account | Auto-sync 5 accounts |
| Agent thu tiền / Cash-flow collection agent | View, 5 reminders per month | 200 reminders, 30-day forecast | Unlimited reminders, 90-day forecast, low-cash alerts |
| Agent thuế / Tax agent | Deadline calendar | Tax estimate plus draft declaration | Pro features, plus multi-period review and anomaly flags |
| Lượt AI / AI runs (fair use) | 20 per month | 300 per month | 1,500 per month |
| Hồ sơ vay / Loan-ready pack | Pay per use | 1 free per year (yearly plan) | 2 free per year |
| Hỗ trợ / Support | FAQ | Zalo chat | Priority Zalo plus 1 onboarding call |

AI run caps exist only to protect free-tier provider rate limits. They are not a margin lever, because a run costs about 0.

### A4. Add-ons and one-off products

| Product | Price | Rationale |
|---|---|---|
| Hồ sơ vay sẵn sàng / Loan-ready pack | 499,000 (3 for 1,190,000) | Under 1% of a typical 100 to 500M loan, and far below broker fees of 1 to 3% [OK]. Same price whether or not the loan is approved. |
| Hỗ trợ tra cứu CIC / CIC check assistance | 49,000 (Pro and Business: 29,000) | The owner runs their own lookup through the official CIC channel (https://cic.gov.vn). We sell the explanation and the passport link, not CIC data, as Decree 58/2021 requires [OK]. |
| Thêm lượt AI / Extra AI runs | 29,000 per 200 | Simple top-up. |
| Thêm cửa hàng / Extra branch | 79,000 per month | |
| Hóa đơn điện tử / E-invoice block (later) | Pass-through plus about 20% (300 invoices for about 390k) | Follows the meInvoice block model (https://meinvoice.vn/bang-gia [OK]). |

Launch offer: Pro free for 3 months for the first 1,000 household businesses. Payment is VietQR through PayOS (https://payos.vn), with a webhook that unlocks the plan automatically. Periods are prepaid, with a renewal reminder 7 days before expiry and no auto-debit.

### A5. Bank plans (VND, excluding VAT)

| | Pilot | Partner | Enterprise |
|---|---|---|---|
| Target | People's Credit Funds, microfinance, one branch | Mid-size banks, finance companies | Large banks |
| Platform fee | 0 for 3 months, then 5,000,000 per month | 25,000,000 per month | From 100,000,000 per month (minimum 1.2B per year) |
| Included consented passport views | 50 per month | 500 per month | 5,000+ |
| Extra view | 30,000 | 20,000 | 10,000 to 15,000 |
| Qualified application (complete loan pack) | 200,000 | 150,000 | 100,000 or included |
| Success fee (paid by the bank, never deducted from the loan) | 1.0%, cap 5M | 0.7%, cap 4M | 0.3 to 0.5%, negotiated |
| Portfolio monitoring | None | 5,000 per account per month | 2,000 to 3,000 per account per month |
| Access | Dashboard | Dashboard, API, webhooks | API, SSO, dedicated environment |
| SLA | Email | 99.5% | 99.9%, account manager |

Rationale: a 200M loan at Partner rates costs the bank about 1.55M VND, which is below typical branch acquisition cost [OK]. For each application the bank pays either the lead fee or the success fee, not both. All fees are charged for the service and workflow, never "per person's data" (Decree 13/2023 and the 2025 Personal Data Protection Law [OK]).

### A6. Fairness promise (Cam kết công bằng)

1. We never charge owners based on their score, limit, loan amount or approval.
2. Owner prices are flat and published.
3. Lender rankings are not for sale, and any sponsored placement is labelled.
4. Each offer shows how that lender pays TrustLedger.
5. Consent is per lender, time-limited, revocable and logged.
6. The scoring method is the same for every lender, and owners can see and dispute their own evidence.
7. Banks never see data from owners who did not consent.

### A7. FAQ (8 items, write each in VI and EN)

1. **Is bookkeeping really free forever?** Yes. Bookkeeping and the basic passport stay free, and banks fund the platform.
2. **Do you sell my data?** No. Data is shared only with a lender you choose, for a purpose you approve, and you can revoke access at any time.
3. **Does a higher score cost more?** No. See the fairness promise.
4. **How do I pay?** By VietQR bank transfer. Your plan unlocks automatically within minutes.
5. **Can I cancel?** Yes. Plans are prepaid with no auto-debit, and when a plan ends you drop back to Free with your data kept.
6. **Does the tax agent file for me?** No. It estimates your tax and fills a draft for you to review and submit on the tax portal. Final responsibility stays with you.
7. **Is the CIC check official?** You run the lookup yourself on the official CIC channel. We help you read it and attach it to your passport.
8. **Is AI used on my data?** Yes, for reading receipts and writing explanations. Personal identifiers are masked first, all numbers are calculated by code, and we use providers that do not train on your data.

---

## B. Free agent architecture

### B1. Core principle
Code does the math and the LLM only extracts and explains. All tax amounts, forecasts, scores and reconciliation come from versioned, unit-tested Python. The LLM never outputs a number that the owner relies on.

### B2. Provider choice and fallback chains (all free tiers, OpenAI-compatible)
Use the `openai` Python SDK with `base_url`, plus a small router with per-task chains in `providers.yaml`. A call falls back to the next provider on HTTP 429, 5xx or a 20s timeout.

| Task | Chain |
|---|---|
| Classify and extract (JSON) | Groq Qwen3 32B or Llama 3.3 70B > Cerebras > Cloudflare Workers AI > (later) self-hosted Qwen3 8B |
| Vietnamese chat and tax Q&A (streamed) | Groq gpt-oss-120b or Qwen3 > Cerebras > Gemini Flash (redacted text only) |
| Receipt images | pdfplumber or PaddleOCR / Tesseract (vie) first > text LLM to structure > Gemini Flash only for low-confidence redacted images |

Sources to check (all [OK]): https://console.groq.com/docs/rate-limits, https://inference-docs.cerebras.ai/support/rate-limits, https://developers.cloudflare.com/workers-ai/platform/pricing/, https://ai.google.dev/gemini-api/docs/rate-limits

Avoid sending real data through the Gemini unpaid tier, OpenRouter free loggers or Mistral free: these may train on your data or use human review [OK]. The Vietnamese-tuned models SeaLLMs and Vistral are weak at JSON, so Qwen3 is preferred.

### B3. Cash-flow collection agent, step by step
1. **Ingest** (code): import CSV or XLSX statements, sync through Casso or SePay webhooks, add manual entries.
2. **Categorize** (LLM): turn the counterparty string into a category as strict JSON checked by Pydantic. Results are cached by merchant string.
3. **Reconcile** (code): match receivables to incoming transfers by amount, a date window and fuzzy name matching.
4. **Age receivables** (code): sort open receivables into 0 to 30, 31 to 60 and 60+ day buckets.
5. **Forecast** (code): weekday seasonality plus a moving average over 30 or 90 days, with a low-cash threshold alert.
6. **Draft reminders** (LLM): write polite Vietnamese reminder text from a template, with a VietQR payment link built by code.
7. **Owner approves** (UI): the owner taps to send by Zalo share link, SMS deep link or email. Nothing is sent automatically in v1.
8. **Explain** (LLM): a weekly summary paragraph built from the computed figures.

### B4. Tax agent, step by step
1. **Rules table** (code, dated, with source URLs): industry group rates under Circular 40/2021/TT-BTC, the 2026 threshold and self-declaration rules, and deadlines. Verify each against https://gdt.gov.vn and https://thuvienphapluat.vn.
2. **Revenue by period** (code): drawn from the reconciled books.
3. **Compute VAT and PIT** (code): unit-tested, with each figure linked to its evidence rows.
4. **Anomaly flags** (code): missing months, revenue jumps, and revenue near the threshold.
5. **Draft declaration** (template): the form fields are filled by code, and the LLM writes only the explanatory prose.
6. **Q&A** (LLM plus RAG over your curated legal snippets): every answer cites a snippet, with the disclaimer "not tax advice; verify".
7. **Deadline reminders**: from a daily cron.

### B5. Scheduling under the Vercel 60s limit
- An upload goes to Supabase Storage, the API inserts a `jobs` row with status `queued`, and the request returns immediately.
- Supabase pg_cron plus pg_net call `/api/worker` every minute (https://supabase.com/docs/guides/cron). The worker claims jobs with `FOR UPDATE SKIP LOCKED`, keeps each step under 45s, and saves progress in chunks (one page or 50 rows).
- A daily pg_cron job handles forecasts, deadlines and reminder drafts. Vercel Hobby cron is limited to one run a day, so prefer pg_cron.
- Chat streams over SSE from Groq or Cerebras.
- Notifications go out by Web Push (VAPID, free) and email (Resend or Brevo free tier). Zalo ZNS is paid per message, so leave it for later.

### B6. Privacy safeguards (Decree 13/2023, Personal Data Protection Law 2025 [OK])
- Mask names, tax codes, account numbers and phone numbers as tokens before any LLM call, and restore them afterwards. Send only the minimum fields needed.
- Add a separate consent checkbox for AI processing. The privacy policy must name the providers and disclose the cross-border transfer.
- Prepare the DPIA and the cross-border transfer dossier for A05.
- Turn off provider logging where possible. Log only metadata to `llm_calls` (provider, latency, tokens), never prompts.
- Enforce per-user daily quotas, and keep row-level security on every table.

### B7. Environment variables
`GROQ_API_KEY`, `CEREBRAS_API_KEY`, `CF_ACCOUNT_ID`, `CF_API_TOKEN`, `GEMINI_API_KEY` (optional), `LLM_PROVIDER_CHAIN_JSON`, `LLM_TIMEOUT_S=20`, `AI_DAILY_QUOTA_FREE=20`, `WORKER_SECRET` (shared by pg_net and the worker), `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `PAYOS_CLIENT_ID`, `PAYOS_API_KEY`, `PAYOS_CHECKSUM_KEY`, `CASSO_WEBHOOK_SECRET` or `SEPAY_API_KEY`, `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`, `RESEND_API_KEY`.

### B8. Cost estimate per 1,000 users (own estimate)
- Assume about 30% are active, with about 50 AI runs a month each, which is about 15k runs a month or 500 a day.
- That fits inside Groq, Cerebras and Cloudflare free tiers combined, so the cost is 0 USD.
- OCR runs inside the function, or on a free Oracle ARM VM.
- At about 5,000 users, add a 10 to 25 USD per month VPS or paid Flash-Lite or Groq. That is a few USD per 1,000 documents, still under 1% of Pro revenue.
- Supabase free covers about the first 500MB of data, then the 25 USD per month Pro plan.

### B9. Phased build plan
1. **Phase 1 (weeks 1 to 2):** the provider router and redaction, the `jobs` table with the pg_cron worker, `llm_calls` logging, quotas, the pricing page, and PayOS VietQR with webhook plan unlock and plan gating.
2. **Phase 2 (weeks 3 to 4):** the cash-flow agent: import, categorize, reconcile, receivables aging, forecast, and reminder drafts with Web Push and email.
3. **Phase 3 (weeks 5 to 6):** the tax agent: the rules table with tests, compute, anomaly flags, the draft declaration, and RAG Q&A with citations.
4. **Phase 4 (weeks 7 to 8):** the loan-ready pack PDF with QR verification, CIC assistance, the bank consent and dashboard for a Pilot partner, and the DPIA and legal review.
5. **Phase 5:** a self-hosted Qwen VPS for PII-heavy jobs, Zalo OA, the bank API with webhooks, and portfolio monitoring.

Before launch, check every vendor price, free-tier limit, CIC fee and 2026 household-business tax figure on the URLs cited above. Have a lawyer confirm the Decree 58 positioning and whether bank success fees need an agent arrangement under the 2024 Law on Credit Institutions.
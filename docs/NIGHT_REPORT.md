# Night report, 17/12/2026

Live: https://trust-ledger-coral.vercel.app
Checks: backend 59 tests pass, frontend build passes, live API checked from the browser.

## Done

1. **English demo data**
   - Corner Brew Coffee `cafe@demo.trustledger.app` (B, 91, limit 128M VND, CIC verified)
   - Green Valley Produce `produce@demo.trustledger.app` (C, 52)
   - Urban Thread Boutique `fashion@demo.trustledger.app` (D, 25, fraud flags)
   - Sunrise Mini Mart `grocery@demo.trustledger.app` (D, 41, building history)
   - Banks: Green Bank (Demo) `banker@greenbank.demo`, Star Bank (Demo) `banker@starbank.demo`
   - Password for all: Demo1234. Old `@demo.vn` accounts are removed automatically when the seed runs.
2. **Pricing page `/pricing`**, in Vietnamese and English:
   - Free, Pro 99k, Business 249k, with a monthly/yearly toggle
   - feature comparison table, add-ons, bank plans
   - fairness promise and 8 FAQ items
3. **Free agents**, on the Agents page inside the app:
   - **Model router:** OpenAI-compatible, tries Groq, then Cerebras, then Cloudflare. Personal data is masked before sending. With no key set, it falls back to templates.
   - **Job queue:** has a worker endpoint.
   - **Cash-flow agent:** reconciliation, 30-day forecast, low-cash alert, next actions.
   - **Tax agent:** VAT and PIT by industry group with links to the evidence, deadlines, a draft declaration, and Q&A with citations.
4. **Investor page `/investors`** and a stronger landing page:
   - How the score works, a Corner Brew Coffee case study (demo data), and an honest security section.
   - Market figures are marked "to verify".
5. **Other fixes**
   - The CIC form now shows a field-level error when the report date is missing.
   - The industry name in the bank list now follows the selected language.
   - SEO and offline-cache improvements.

## Needs you

- **Turn on AI for the agents:** create a free key at console.groq.com, then add `GROQ_API_KEY` in Vercel > Settings > Environment Variables and redeploy. Optional extras: `CEREBRAS_API_KEY`, `WORKER_SECRET`.
- **Supabase password:** the live site still runs on temporary SQLite. Data resets on cold start, so passport verify links issued by one server instance may not resolve on another.
- **Before showing investors:** verify the market figures and legal references, which are marked "to verify".

## Open risks

- No cron calls the worker yet. Jobs run inline when the user asks.
- The register page ignores `?plan=`.
- Some backend messages are still Vietnamese in English mode (tax Q&A fallback snippet, login errors).
- The Postgres seed path is untested.
- Deleting old demo audit rows breaks the audit hash chain, though nothing verifies the chain yet.
- Produce sits at 52, just above the C cutoff of 50.
- In the in-app browser the service worker failed to register while sw.js itself returns 200. This is probably a local cache issue. Check it in a normal browser.

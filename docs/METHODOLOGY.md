# TrustLedger credit passport: scoring methodology TL-SCORE-3.0

Model version: `TL-SCORE-3.0`. Every issued passport carries `model_version` and `params_hash` (SHA-256 of the canonical dump of every weight and threshold in `backend/app/services/passport.py::params()`). Code: `backend/app/services/{evidence,integrity,passport,suggest}.py`.

Regulatory references are marked **[legal verify]**: they are our reading and must be confirmed against the official text before use in a contract or bank submission.

## 1. Purpose and intended use

- The passport is a **pre-screening input** for a bank's own internal credit rating (XHTD) of a household business (HKD). It is not a credit decision, not a credit rating, not a CIC report, and not a replacement for the bank's appraisal under Circular 39/2016 [legal verify].
- Intended users: credit officers at banks and finance companies that receive the passport under the owner's revocable consent (max 180 days).
- Out of scope: AML/KYC determinations, collateral valuation, CIC lookup, loans above the pilot cap (`PASSPORT_LIMIT_CAP`, default 500m VND).

## 2. Data sources and evidence tiers

The tier hierarchy follows the reliability principles of ISA/VSA 500 (A31) and ISA 505 on external confirmation: evidence from an independent source obtained directly by the verifier beats external evidence supplied by the entity, which beats evidence the entity prepared itself. Documents beat oral statements; originals beat copies and photos. The key question an auditor asks is "who had custody of this between the source and us?"

| source_kind | Tier | Weight w | Rationale |
|---|---|---|---|
| bank_api | A | 1.00 | Pulled directly from the bank (ISA 505 style confirmation) |
| e_invoice_verified | A | 0.95 | GDT lookup matched on code, tax code and amount |
| tax_filing | B+ | 0.85 | Declaration accepted by the tax authority; corroborates totals only |
| bank (uploaded) | B | 0.80 | Third-party document routed through the owner |
| bank with integrity warning | B- | 0.60 | Holder name mismatch, running-balance break or non-bank PDF producer |
| pos_platform | B | 0.75 | Platform data |
| e_invoice (XML) | C+ | 0.70 | Signature not checked, not looked up |
| file (CSV/Excel) | C | 0.50 | Entity-prepared |
| photo | D | 0.30 | AI-read photo |
| manual | D | 0.20 | Self-declared |
| any row recorded > 30 days late and unmatched | D- | min(w, 0.15) | Cut-off risk (backdating) |
| three-way match (invoice + bank inflow, ±1%, ±3 days) | | +0.10 | Capped at 1.0 |

A row matched to another source gets at least w = 0.90. Rows excluded by the integrity engine get w = 0.

## 3. Reconciliation method

- Match rule: same direction, different source, amount within ±max(1%, 5,000 VND), date within ±3 days (`evidence.reconcile`).
- Three-way match: an e-invoice row matched to a bank or bank_api row gets the +0.10 bonus on both rows.
- Monthly reconciliation table (passport `assurance.reconciliation.months`): ledger revenue, bank credits (tier A/B), matched %, unmatched amount, tax-declared revenue per month (declared / 12), variance %. Status amber if more than 40% unmatched, red above 60%.
- Coverage cap: if bank and independent credits (tier A/B) cover less than 40% of ledger revenue, E is capped at 50.

## 4. Pillars, signals, weights and formulas

```
F = Σ pillar_score × pillar_weight                    (pillars 1-5, each 0..100)
E = evidence score (pillar 6)
S_raw = 0.65·F + 0.35·E
I = integrity multiplier in [0,1] (section 5)
S = round(S_raw × (0.6 + 0.4·I))
```

Verified revenue: each revenue row counts `amount × (0.5 + 0.5·w)`, and rows excluded by the integrity engine count 0. Unverified revenue is discounted, not discarded, because cash-heavy HKDs are the target market.

| Pillar | Weight | Signals (sub-weight) and scoring | Conceptual soundness |
|---|---|---|---|
| P1 Capacity | 30 | DSCR at a reference loan of 2 months of verified revenue (0.7): 0 below 1.0, 50 at 1.25, 100 at 1.5+. Margin vs industry band (0.3): 100 inside, minus 4 points per pp outside | DSCR 1.25 is a common SME lending floor; capacity is the first of the 5 Cs |
| P2 Stability | 20 | CV of monthly verified revenue (0.5): 100 at ≤ 0.20, 0 at ≥ 0.60. 6-month slope as share of mean (0.25): 0 at -10%/month, 100 at +5%/month. Max cumulative drawdown / average monthly revenue (0.25): 100 at 0, 0 at 3 | Open-banking lenders treat CV < 0.3 as stable |
| P3 History and diversification | 15 | Months of data (0.5): under 3 ineligible, 6 = 50, 12 = 100. Top-1 payer share (0.3): 100 at ≤ 30%, 0 at ≥ 60%. Repeat payers in 90 days (0.2): 100 at ≥ 40% | Tenure and payer diversity are core signals at MYbank, Grab and Shopee merchant lending |
| P4 Tax and compliance | 15 | Declaration on file (0.4). Ledger vs declared gap (0.4): 100 at ≤ 10%, 40 at 30%, 0 at ≥ 50%. E-invoice share when revenue ≥ EINV_THRESHOLD (0.2). No declaration: whole pillar = 30 (neutral-low) | From 2026 HKDs declare actual revenue (Res. 68, Res. 198, Decree 68/2026) [legal verify]; tax data is the backbone of China's Yinshuidai loans |
| P5 Conduct | 20 | Timeliness: share of rows recorded within 7 days, onboarding batch excluded (0.35): 0 at ≤ 50%, 100 at ≥ 90%. Debt declaration (0.25): declared 100, unknown 50, hidden repayments detected 0. Self-declared debt group (0.25): Group 1 = 100, Group 2 = 40, Group 3+ = 0 and knock-out. Cash buffer in months of opex (0.15): 100 at ≥ 1 | Character: ledger discipline and disclosure (5 Cs) |
| P6 Evidence E | 35% of S | `E = round(100·(0.35R + 0.25·min(1, C/0.8) + 0.20X + 0.10T)/0.90)`. R reliability (weighted), C = (A/B revenue + 0.5 × matched C/D revenue) / revenue, X reconciliation of non-external revenue, T continuity and freshness | ISA 500: the sufficiency and appropriateness of evidence |

The old anomaly penalties inside E (round numbers, month-end window dressing, duplicates) were removed: the integrity engine owns them, so E measures evidence quality only and nothing is penalised twice.

## 5. Integrity engine

`integrity.run()` returns signals, I, the full list of 22 checks (pass, fail or n/a) and the rows excluded from revenue. Penalties: info 0, warn 0.05, high 0.15, critical sets I = 0. `I = max(0, 1 - Σ penalties)`. Counterparty names are normalised (lowercase, no diacritics, bank and company prefixes removed).

| ID | Rule | Severity | Effect |
|---|---|---|---|
| IG01 ROUND_TRIP | Inflow from X matched to outflow to X within ±7 days at ±2% | >10% of revenue warn, >25% high | Matched inflows excluded |
| IG02 CIRCULAR_CP | Both sides ≥ 10m and \|net\|/gross < 0.2 | warn | Flag |
| IG03 SELF_TRANSFER | Counterparty contains owner name, or internal-transfer category | info | Excluded automatically, no penalty |
| IG04 WINDOW_DRESS | Last 30 days revenue / median of six prior 30-day blocks | >2 warn, >3 high | Excess above 1.5× median excluded |
| IG05 PERIOD_END | Last 5 days > 35% of month revenue in 2 of 3 months | warn | Flag |
| IG06 STRUCTURING | Amounts in [0.9, 0.999] × {10m, 400m}: ≥ 5 in 30 days and > 15% of count | warn | Flag |
| IG07 DUP_FILE | Same file SHA-256 | own warn, cross-business critical | n/a: data not captured yet |
| IG08 DUP_TXN | Same date, amount, counterparty, direction, source | info | Counted once |
| IG09 LATE_ENTRY | created_at - date > 30 days on > 20% of revenue, onboarding batch excluded | high | Rows become D- unless matched |
| IG10 BULK_EDIT | > 10% of rows edited in the 7 days before issue | high | Warning on passport |
| IG11 BENFORD | First-digit MAD on non-bank revenue, n ≥ 100 and spread ≥ 2 orders of magnitude | > 0.015 warn, > 0.022 high | Review only, never automatic rejection |
| IG12 ROUND_NUM | Non-bank revenue divisible by 100k | > 60% warn | Flag |
| IG13 CONCENTRATION | Top-1 > 50% or HHI > 0.25 (retail and F&B) | warn | Owner may annotate wholesale buyer |
| IG14 MARGIN_OUTLIER | Margin outside industry band by > 20 pp (F&B 40-70%, grocery and agri 8-30%, fashion 25-60%, services 40-85%) | warn | Flag |
| IG15 TAX_GAP | Ledger / declared revenue | > 1.3 warn, > 2 high, > 3 critical if no A/B evidence | P4 and cap |
| IG16 HIDDEN_DEBT | ≥ 3 monthly outflows within ±1% with loan keywords or to a lender, not declared | critical | Knock-out until declared |
| IG17 NAME_MISMATCH | Statement holder ≠ owner | high | n/a: data not captured yet |
| IG18 MULE_PASS | Outflow within 48h / inflow > 0.8 and retention < 5% (30 days) | high | Flag |
| IG19 BEHAVIOR_SHIFT | \|z\| > 3 on ≥ 2 of inflow, count, average ticket, new-payer share | warn | Flag |
| IG20 STATEMENT_BALANCE | Opening + Σ ≠ closing, or non-bank PDF producer | high | n/a: data not captured yet |
| IG21 INV_CANCEL | Cancelled invoice value / issued value, 90 days | > 5% warn, > 15% high | n/a: data not captured yet |
| IG22 REVOKE_REISSUE | ≥ 3 passports in 30 days with grade changes | warn | All versions visible to the bank |
| IG23 CIC_UNDECLARED_DEBT | A current CIC report shows debt but the owner declared "no loans" (`none_declared`), declared a better debt group (`group_understated`), or declared under 50% of CIC outstanding when CIC shows ≥ 10m (`outstanding_understated`) | high if the CIC report is verified, warn if self-reported | n/a without a current CIC report; no signal when nothing was declared (CIC then acts as the declaration) |

Benford caveat (Nigrini): retail prices cluster on round and psychological price points, so Benford is applied only to non-bank sources with enough spread and is never a basis for automatic rejection.

## 6. Grade caps, knock-outs and the grade scale

Grade from S: A ≥ 80, B 65-79, C 50-64, D 35-49, E < 35. Caps are applied after S and the worst wins:

| Condition | Cap | Key |
|---|---|---|
| Fewer than 3 months | E "Building history" | no_data |
| 3 to 5 months | C | few_months |
| 6 to 11 months | B | under_12m |
| E below 40 / 60 / 80 | D / C / B | insufficient_evidence / evidence_low / evidence_medium |
| A+B share below 30% / 50% | C / B | low_external / mid_external |
| No external evidence | C | no_external |
| Ledger vs tax gap above 50% | C | tax_mismatch |
| 1 high signal | B | integrity_high |
| 2+ high signals | C, no limit, status under_review | integrity_review |
| Current CIC report shows debt group 2 | B | cic_group2 |
| Any critical signal, debt group 3-5 (self-declared or CIC), or CIC bad debt within 5 years | D, limit 0, status blocked, sharing 409 | knockout |

Grade A also requires 12+ months, A+B share ≥ 70% (60% with a verified, clean CIC report) and no high signal (`a_gate`). A missing owner representation (ISA 580 style) makes the passport a draft that cannot be shared (409 `passport_blocked`).

## 6b. CIC-backed passport

The owner is the data subject of their CIC (National Credit Information Center) report and obtains it themselves through the CIC Credit Connect app or cic.gov.vn. TrustLedger never asks for CIC credentials. Three ways to attach it:

| Source | How | verified | Evidence level |
|---|---|---|---|
| `upload` | Owner uploads the CIC PDF. Best-effort text extraction (pypdf) and regex for report date, CIC score, debt group, total outstanding, monthly debt service, lenders, bad debt 5y, card overdue. Verified only if a CIC marker is present, the required fields (date, group, outstanding) parse, the date is not in the future and within 365 days, the score is in 150-850 and group 2+ has outstanding > 0. | true if consistent | A- |
| `upload` (unparsed) / `manual` | Parse failed: a draft is stored (not scored) and the owner confirms the figures through `POST /cic/manual` with `report_id`; or the owner types the figures. | false | B (self-reported) |
| `assisted` | Owner ticks explicit consent (`CIC-CONSENT-1.0`, Decree 13/2023) and TrustLedger or a licensed partner retrieves the report. Status pending, processing, done. In `DEMO_MODE` (default true) `POST /cic/request/{id}/simulate` advances the status. | true when done | A- |

Effects (only a report dated ≤ 90 days before the scoring date counts; older is `stale`, neutral, and suggestion S17 asks to refresh):

- Debt group 1 and no bad debt in 5 years: the P5 signals `debt_declared` and `debt_group` score 100 (listed in `cic.verified_signals` when verified) and a bonus is added to S after the integrity multiplier: +5 verified, +2 self-reported, 0 with an overdue card, minus 2 if the CIC score is below 500; S is capped at 100. Positive reason code P06.
- Debt group 2: grade capped at B (`cic_group2`), no bonus.
- Debt group 3-5 or bad debt within 5 years: knock-out as for self-declared group 3+, with `status_reasons` including `cic_verified` (or `cic_self_reported`) and `cic_bad_debt_5y`.
- The worst of self-declared and CIC debt group is used; CIC monthly debt service feeds DSCR (P1) and the limit (lower limit if there are debts).
- Missing CIC is neutral (no penalty beyond the existing neutral scores). Suggestion S16 "Attach your CIC report" simulates a verified group 1 report and shows the estimated gain.

The payload block `cic` is part of the hashed passport and is visible to a bank only through a consent that includes the `passport` scope.

## 7. Limit formula and bank-practice anchors

```
Rv      = median of last 6 full months of verified revenue
NCF     = median(Rv_m - opex_m)
L_rev   = 3 × Rv                      (bank practice: 2-3x average monthly credits)
L_ann   = 0.30 × verified revenue 12m
L_dscr  = annuity(max(0, min(NCF/1.25, 0.5·NCF) - existing debt service))
L_first = 0.15 × verified revenue 12m (first-loan cap; fintech norm 10-15% of annual revenue)
limit   = min(...) × haircut(E) × grade_factor × (0.6 + 0.4·I), floored to 1m, capped at PASSPORT_LIMIT_CAP
```

Haircut by E: 1.0 / 0.8 / 0.5 / 0 at E ≥ 80 / 60 / 40 / below. Grade factor A 1.0, B 0.85, C 0.6, D 0.3, E 0. Existing debt service = max(ledger loan repayments, declared monthly payments, CIC monthly debt service of a current report). Every term is shown in `limit_calc` with the binding constraint. A limit up to 100m VND is labelled "Eligible for simplified appraisal (Circular 39/2016)" [legal verify].

## 8. Indicative PD bands (uncalibrated)

| Grade | S | Grade factor | Indicative 12m PD band |
|---|---|---|---|
| A | ≥ 80 | 1.0 | < 1% |
| B | 65-79 | 0.85 | 1-3% |
| C | 50-64 | 0.6 | 3-8% |
| D | 35-49 | 0.3 | 8-20% |
| E | < 35 / building | 0 | n/a |

Always shown with: "Indicative only. Not calibrated: no default outcomes observed yet. Not a probability of default." and `pd_band.calibrated = false`.

## 9. Reason codes and the suggestion engine

- Reason codes (ECOA / Reg B style adverse-action reasons): points lost per signal = (100 - signal score) × sub-weight × pillar weight × 0.65 (0.35 for E signals). The top 4 negative codes (R01-R14) and top 3 positive codes (P01-P05) are returned with text in VI and EN.
- Suggestions (`suggest.py`): each rule (S01-S15) has a trigger and a simulation applied to a copy of the inputs; `build_core()` (pure, no DB) is re-run and `est_points = S_new - S`. Ranked by est_points / effort, top 6. Anti-gaming: never "increase revenue"; each text states which evidence counts (for example, internal transfers are excluded, late entries are downgraded).
- Suggestions are owner-only: not in the bank view, not in the hashed document.

## 10. Passport document, hashing, signing and verification

- The payload is serialised as canonical JSON (sorted keys) without `document`, `consent`, `suggestions` and `verification`, then hashed with SHA-256. An unchanged payload reuses the valid document id.
- Each new document records `prev_id`, `model_version`, `params_hash`. The bank sees `verification.previous_versions` and `superseded_by`, so regenerations are visible.
- The ledger is summarised by a SHA-256 hash chain over transactions; the audit log is append-only and hash-chained (`AuditLog.prev_hash`).
- `GET /verify/{id}` returns only: valid, revoked, expired, sha256, grade, model_version, masked name, issue and expiry dates.
- Roadmap: Ed25519 signature over the canonical JSON, then a qualified digital signature under the Law on E-Transactions 2023 [legal verify].

## 11. Governance (SR 11-7 style)

- Versioning: any weight or threshold change bumps `METHODOLOGY_VERSION` and changes `params_hash`; never applied retroactively to issued passports.
- Monitoring: PSI on the score distribution monthly (alert 0.10, action 0.25), grade migration, override rate reported by partner banks.
- Validation: not yet back-tested. Plan: shadow-mode pilot, AUROC target ≥ 0.70 after 6-12 months of outcomes, ±20% sensitivity analysis on every weight, benchmarking against the partner bank's scorecard, and independent validation by a party other than the developer.

## 12. Fairness

No protected attributes (gender, ethnicity, religion, region as proxy) are collected or used. Once outcomes exist, a four-fifths (0.8) disparate-impact check on approval rates will run per release.

## 13. Regulatory references [legal verify all]

- Circular 39/2016/TT-NHNN on lending, as amended by Circular 06/2023: appraisal of repayment capacity; simplified appraisal up to 100m VND.
- Circular 11/2021/TT-NHNN: debt classification Groups 1 to 5 (under 10, 10-89, 90-179, 180-359, 360+ days past due).
- Circular 41/2016 and its 2025 successor (Circular 14/2025): capital adequacy, retail risk weights.
- Decree 13/2023/ND-CP on personal data protection and the Personal Data Protection Law (effective 2026): explicit, revocable consent; DPIA.
- Decree 58/2021/ND-CP on credit information activities.
- Decree 123/2020/ND-CP and Circular 78/2021/TT-BTC on e-invoices; Decree 70/2025 (e-invoices from cash registers).
- Circular 40/2021/TT-BTC (HKD tax); Decree 68/2026 (revenue threshold, configurable as 500m or 1bn).
- Circular 64/2024/TT-NHNN on open APIs.
- Decree 94/2025/ND-CP on the fintech regulatory sandbox.
- Law on AML 2022 and Circular 09/2023 (cash transactions from 400m VND).
- Penal Code 2015, Art. 174 (fraudulent appropriation), referenced in the owner representation.
- Standards: ISA/VSA 230, 240, 315, 500, 505, 520, 530, 580; ISAE 3000, ISAE 3402, ISRE 2400; Fed SR 11-7; Basel CRE30-36.

## 14. Limitations and change log

Limitations printed on every passport: cash sales may not be traceable; TrustLedger does not access CIC itself (a CIC report is supplied by the owner or by a licensed partner with consent, and the bank must still check CIC under Circular 11/2021); the owner may hold undisclosed accounts; the model is not validated against defaults; this is not an AML/KYC determination. Rules IG07, IG17, IG20 and IG21 are listed as "n/a: data not captured" until document hashes, statement metadata and invoice status are ingested.

| Version | Change |
|---|---|
| TL-EVID-1.0 | Evidence tiers A-D, E score, S = 0.7F + 0.3E, limit min(2·Rv, DSCR) |
| TL-SCORE-3.0 (CIC add-on) | CIC report (upload, manual, assisted with consent), IG23 undeclared-debt check (23 rules), CIC bonus up to +5, group 2 cap B, CIC knock-out, CIC debt service in DSCR and limit, A-gate relief to 60% A+B with verified clean CIC, suggestions S16/S17, reason code P06; params_hash changes (`cic` block) |
| TL-SCORE-3.0 | 5 pillars + E, integrity engine (22 rules) and I multiplier, new tiers B+, B-, C+, D-, three-way match, coverage cap, knock-outs, owner representation, debt self-declaration, limit v3 (3·Rv, 30%, DSCR, 15% first loan, 500m pilot cap), reason codes, uncalibrated PD bands, suggestions engine, params_hash, hash-chained audit log, version chain |

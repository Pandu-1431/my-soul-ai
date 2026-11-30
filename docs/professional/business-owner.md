# Professional spec: business owner / project manager (F9 Tech) + career coach

Departments: `f9` (primary), `career` (owner's growth). Researched 2026-11-20. Builds on M9 code; nothing here re-does it. All money is `Decimal` stored as strings, India time via `app/depts/f9/clock.py`.

## 1. The professionals

**Owner-operator of a small Indian IT & digital-services firm** (5–30 people: web/app builds, maintenance retainers, digital marketing, AI-agent projects). Wears four hats: *seller* (pipeline, proposals), *delivery head* (projects on time and in budget), *finance* (invoices, GST, collections, cash), *people lead* (team, SOPs, hiring).
"Good" looks like: 13 weeks of cash visible at all times; no invoice older than 60 days unchased; weighted pipeline ≥ 3x next quarter's revenue target; every active project has a dated next milestone and a RAG status; GST/TDS filed before due date every month; one written weekly review, every week.

**Career coach** (for the owner as an F9 employee, future founder and UPSC aspirant): keeps the client's goals, skills gaps and evidence of achievements; runs a monthly 1:1 and a quarterly goal review; never decides for the client, asks questions and holds them to commitments.

## 2. How they work

| Cadence | Owner / PM does |
|---|---|
| Daily (20 min) | Check bank credits vs open invoices; triage new leads (reply within 24h); stand-up per active project (blockers only); log hours; one follow-up on the oldest overdue invoice. |
| Weekly (Mon 60 min) | Pipeline review: move/close stale deals (no activity 14 days); proposal follow-ups; project RAG review; 13-week cash forecast refresh; utilisation check; write weekly review (wins, misses, numbers, next 3 priorities). Friday: client status mails. |
| Monthly | Raise retainer/milestone invoices by the 1st–5th; GST: GSTR-1 by 11th, GSTR-3B by 20th; TDS deposit by 7th; PF/ESI by 15th; month close: revenue, gross margin per project, DSO, receivables aging; KPI scorecard; payroll; 1 SOP improved. |
| Quarterly | TDS returns (24Q/26Q); advance tax instalment; client health review (renew/upsell/drop); OKR reset; pricing review; career quarterly review. |
| Yearly | FY close 31 Mar; ITR + tax audit if applicable; GSTR-9 annual return; budget & targets for next FY; rate-card update; appraisals; invoice series restarts per FY. |

Key decisions: go/no-go on a lead, fixed-price vs T&M, stop work for non-payment, hire vs subcontract (utilisation > 85% for 4 weeks), drop a client (low margin + slow pay).

## 3. Artifacts they keep

| Artifact | Key fields |
|---|---|
| Lead / deal register (CRM) | client, source, service, value ₹, stage, probability, expected close date, next action + date, owner, lost reason |
| Proposal / SOW | scope, deliverables, out-of-scope, milestones (name, %, date), pricing model, payment terms (e.g. 40/40/20), validity, assumptions, change-request rate |
| Client master | legal name, GSTIN, state code, billing address, PIN, contact, payment terms days, TDS rate client deducts |
| Project charter + plan | goal, budget ₹, budget hours, start/end, milestones, RAG, risks |
| RAID log | Risk/Assumption/Issue/Dependency, impact (1–5), probability (1–5), owner, mitigation, due |
| Timesheet | person, project, date, hours, billable y/n |
| Tax invoice (Rule 46 CGST Rules) | number (≤16 chars, unique per FY), date, supplier & recipient GSTIN, place of supply, SAC, taxable value, CGST/SGST or IGST rate+amount, total in words, signature |
| Receivables aging | invoice, due date, days overdue, bucket, last follow-up |
| Expense / recurring cost register | vendor, category, amount, frequency, next date, GST input y/n |
| 13-week cash flow | week, opening, receipts, payments, closing |
| Compliance calendar | obligation, period, due date, filed on, ARN/reference |
| SOP library | title, owner, trigger, steps, version, last reviewed |
| Weekly review / KPI scorecard | week, KPIs, wins, misses, priorities |
| Career: goals, skills matrix, brag doc, 1:1 notes | goal + key results; skill, current 1–5, target 1–5; achievement, impact, evidence link, date |

## 4. Frameworks and methods

- **Weighted pipeline**: Σ(value × stage probability); use weekly to forecast revenue honestly.
- **BANT** (Budget, Authority, Need, Timeline): qualify a lead before writing a proposal.
- **SOW + change-request discipline**: anything outside scope becomes a priced CR; protects fixed-price margin.
- **RAG status + RAID log**: one-glance project health; review weekly.
- **Earned Value lite** (CPI = EV / AC, SPI = EV / PV): spot budget/schedule slip on fixed-price projects early.
- **Utilisation & realisation**: billable hours / available hours; billed ₹ / (hours × rate). Services-firm health metrics.
- **13-week cash flow** (turnaround-finance standard): week-by-week cash; use when cash < 3 months of costs.
- **DSO & aging buckets** (0–30/31–60/61–90/90+): collection discipline.
- **EOS-style weekly scorecard / L10**: 5–10 numbers, owner per number, red if off-track.
- **OKRs**: quarterly objectives with 2–4 measurable key results (also for career).
- **SOP (checklist form)**: write once a task repeats 3 times.
- **Coaching: GROW model** (Goal, Reality, Options, Will) for 1:1s; **SMART goals**; **brag document** for appraisals; **Ikigai/skills gap** for direction.

## 5. India-specific rules and deadlines

Always "verify on the official portal"; dates move by notification.

| Rule | Detail | Official source |
|---|---|---|
| GST registration | Mandatory for services above ₹20 lakh aggregate turnover (₹10 lakh special-category states); inter-state supply of services exempt below threshold. | https://cbic-gst.gov.in/ (CGST Act s.22) |
| Rate / SAC | IT services SAC 9983 (998313 IT consulting, 998314 IT design & development); 18%. Intra-state: CGST 9% + SGST 9%; inter-state: IGST 18%. | https://cbic-gst.gov.in/ (rate notifications) |
| Export of services | Zero-rated; supply under LUT (form RFD-11) without IGST; needs foreign-currency receipt. | https://www.gst.gov.in/ |
| Tax invoice | Rule 46 CGST Rules: ≤16 chars, consecutive serial unique per FY; issue within 30 days of supply for services (Rule 47). | https://cbic-gst.gov.in/ |
| Returns | GSTR-1 by 11th (QRMP: quarterly by 13th, IFF optional); GSTR-3B by 20th (QRMP: 22nd/24th by state, AP = 22nd); GSTR-9 annual by 31 Dec. | https://tutorial.gst.gov.in/userguide/returns/index.htm |
| E-invoicing (IRN) | Mandatory for B2B if aggregate turnover > ₹5 crore in any FY since 2017-18. | https://einvoice1.gst.gov.in/ |
| TDS by clients | Clients deduct TDS on professional/technical fees (old s.194J: 10% / 2% technical); now in the TDS table of the Income-tax Act, 2025 (in force 1 Apr 2026) — confirm section numbers. Reconcile with Form 26AS/AIS. | https://www.incometax.gov.in/iec/foportal/ |
| TDS by F9 | Deposit by 7th of next month (March: 30 Apr); quarterly returns 31 Jul / 31 Oct / 31 Jan / 31 May. | incometax.gov.in |
| Advance tax | 15 Jun 15%, 15 Sep 45%, 15 Dec 75%, 15 Mar 100% (cumulative). | incometax.gov.in |
| PF / ESI | Contribution + ECR by 15th of next month (20+ employees for EPF; ESI ≥10). | https://www.epfindia.gov.in/ |
| Professional tax (AP) | Monthly, employer deducts; due 10th. | AP Commercial Taxes |
| MSME payment | Buyers must pay Udyam-registered micro/small suppliers within agreed terms, max 45 days (MSMED Act s.15); delays can be filed on MSME Samadhaan; also disallowed for buyer under income-tax (old s.43B(h)). Useful collection lever if F9 is Udyam-registered. | https://samadhaan.msme.gov.in/ |
| Financial year | 1 Apr – 31 Mar; invoice series per FY. | — |

## 6. Free data sources (verified 2026-11-20 with curl from this Mac)

| Source | Endpoint | Format | Key | Limits / terms | Result |
|---|---|---|---|---|---|
| Frankfurter (ECB reference rates) | `https://api.frankfurter.app/latest?from=USD&to=INR`; history `/2026-04-01..2026-04-03?from=USD&to=INR` | JSON | none | No published hard limit, be polite (cache 1/day); data ECB, open | **Works**: `{"date":"2026-11-19","rates":{"INR":93.3}}`; range works with `-L` (301 redirect) |
| fawazahmed0 currency-api (fallback FX) | `https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@latest/v1/currencies/usd.json` | JSON | none | CDN, CC0 | **Works** (7.5 KB, dated 2026-11-19) |
| India Post PIN code | `https://api.postalpincode.in/pincode/530001` | JSON | none | Community API, no SLA; cache | **Works**: Visakhapatnam, Andhra Pradesh — fills state for place of supply |
| Razorpay IFSC | `https://ifsc.razorpay.com/SBIN0000813` | JSON | none | MIT-licensed dataset (github.com/razorpay/ifsc) | **Works**: bank, branch, NEFT/RTGS/UPI flags — validate bank details printed on invoices |
| Google public "Holidays in India" | `https://calendar.google.com/calendar/ical/en.indian%23holiday%40group.v.calendar.google.com/public/basic.ics` | iCal | none | Public calendar; personal use | **Works**: 565 events, 2021–2031 (61 for 2027) — working-day counts for capacity |
| Nager.Date | `https://date.nager.at/api/v3/PublicHolidays/2027/IN` | JSON | none | — | **Not usable**: HTTP 204, India not covered |
| ESCO skills/occupations (EU) | `https://ec.europa.eu/esco/api/search?text=project%20manager&type=occupation&language=en` | JSON | none | EU open data, attribution | **Works** (825 occupations) — career skills matrix seeds |
| Remotive jobs | `https://remotive.com/api/remote-jobs?search=india&limit=50` | JSON | none | Must link back + credit Remotive; 24h delay; few calls/day | **Works** (15 jobs) — career market signal |
| Arbeitnow jobs | `https://www.arbeitnow.com/api/job-board-api` | JSON | none | Free; 2.4 MB/page, mostly EU | **Works**, low India relevance (P3) |
| HN Algolia | `https://hn.algolia.com/api/v1/search?query=saas%20india&tags=story` | JSON | none | ~10k req/h/IP | **Works** — tech-trend signal for sales ideas |
| GitHub REST | `https://api.github.com/search/repositories?q=topic:invoice` | JSON | none (60 req/h) | GitHub ToS | **Works** |
| data.gov.in (OGD, e.g. company/MSME datasets) | `https://api.data.gov.in/resource/<id>?format=json&api-key=KEY` | JSON | **free key** (sign up at data.gov.in) | GODL-India licence | **Needs key**: `{"error":"Authorization field missing"}` |
| Adzuna India jobs | `https://api.adzuna.com/v1/api/jobs/in/search/1?app_id=..&app_key=..` | JSON | **free key** (developer.adzuna.com) | 250 req/day free tier | **Needs key** (HTTP 400 without) — P3 only |
| GST taxpayer search | `https://services.gst.gov.in/services/searchtp` | HTML + captcha | — | Captcha; scraping not allowed | **Blocked** for automation. Use offline GSTIN checksum instead. GSP APIs are paid: OUT OF SCOPE |
| MCA21 company data | `https://www.mca.gov.in` | HTML | — | Akamai 403 to scripts | **Blocked**; MCA paid data: OUT OF SCOPE |
| CPPP tenders | `https://eprocure.gov.in/cppp/...` | HTML | — | — | **Blocked/no feed** (404) |
| GST/IT portals | gst.gov.in ("Request Rejected" to curl), cbic-gst.gov.in 200, incometax.gov.in 200, einvoice1.gst.gov.in 200, epfindia.gov.in 200, samadhaan.msme.gov.in 200 | HTML | — | Human reference links only | Link out, never scrape |

Paid and OUT OF SCOPE: GSP/ASP GST APIs, Tally/Zoho Books APIs on paid plans, LinkedIn APIs, credit bureau checks.

## 7. Gap analysis

**Exists (f9):** kinds `client` (contact_name, email, phone), `project` (client_id, status lead/active/on_hold/done, budget), `task` (project_id, column), `invoice` (client_id, number unique, issued_on, items, tax_percent ≤28, invoice_status draft/sent/paid, paid_on auto); reference + safe-delete guard; `/invoices/{id}/totals` (line rounding half-up, tax on subtotal); `/projects/{id}/board`; `/summary` (active projects, outstanding, paid this month); web tabs Projects/Invoices/Clients, paise-exact `money.ts`, `nextInvoiceNumber` (`F9-YYYY-NNN`).
**Exists (career):** `application` pipeline + response rate, `resume_section` → Markdown resume, `interview_note`, `/interview-practice` with AI + bank fallback.

**Missing:**
- Sales: no deal stages/probability/value/next action, no proposals, project "lead" status is a weak substitute.
- GST: single `tax_percent`; no GSTIN/state/place of supply, no CGST/SGST vs IGST split, no SAC, no LUT/export, no due date, numbering uses calendar year not FY.
- Receivables: no due date ⇒ no aging, DSO, overdue list; no partial payments, no TDS-deducted tracking.
- Cash: no expenses, no recurring costs, no forecast.
- Delivery: no milestones, hours, RAG, RAID, budget burn; tasks have no assignee/due.
- Ops: no compliance calendar, SOPs, weekly review, KPI scorecard.
- Career: no goals/OKRs, skills matrix, brag doc, 1:1 coaching notes.
- No AI anywhere in f9.

## 8. Features to build

Rules for all: new kinds go into `KINDS` (extra="forbid", new fields optional with defaults so existing records still validate); computed numbers never stored; `clock.today()` for dates; tests with hand-worked numbers; no migrations.

### P1-1 Sales pipeline & proposals
Value: see what revenue is likely, and never let a lead go cold.
- Kind `deal`: `client_id`, `service` (web|app|ai_agent|marketing|maintenance|other), `value` Decimal, `stage` (lead|qualified|proposal|negotiation|won|lost), `probability` int 0–100 | null (null = stage default), `expected_close` date, `next_action` str, `next_action_on` date, `source` str, `lost_reason` str|null, `bant` {budget,authority,need,timeline: bool}.
- Kind `proposal`: `deal_id`, `scope` md (body), `milestones` [{name, percent, due}], `pricing` (fixed|tm|retainer), `payment_terms_days` int, `valid_until` date, `version` int.
- Endpoints: `GET /api/d/f9/pipeline` (per stage counts, sums, weighted, stale list); `POST /api/d/f9/proposals/{id}/draft` (AI); `POST /api/d/f9/deals/{id}/won` (creates project with budget=value; own DB only).
- Calc: default probability {lead 10, qualified 25, proposal 50, negotiation 75, won 100, lost 0}; `weighted = Σ money(value × p/100)` over open deals; `stale` = open and (`next_action_on` < today or updated_at < today−14); `win_rate = won / (won + lost)` over last 180 days by updated_at; milestones percent must sum to 100 (422 otherwise).
- Screen: Pipeline tab (stage columns, weighted total Stat, "Overdue next actions" list), Proposal editor with milestone table.
- AI: draft proposal from deal + notes (`ask_ai`, Markdown sections Scope/Out-of-scope/Milestones/Assumptions); mock: fills a fixed template with deal fields and shows "template, AI off".
- Approvals: none now (internal). Sending proposal to client = future `email.send` action (M8).
- Tests: deals 1,00,000 @lead, 2,00,000 @proposal, 50,000 @negotiation (p=90 override) ⇒ weighted 10,000 + 1,00,000 + 45,000 = **₹1,55,000.00**; milestones 40+40+10 ⇒ 422; won 3 lost 1 ⇒ win rate 0.75.

### P1-2 GST-correct invoices, receivables aging, payments
Value: invoices a CA would accept, and a daily list of who owes how much for how long.
- Extend `client`: `gstin` (validated: regex `^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$` + checksum), `state_code` 2 digits (auto = gstin[0:2]; or from PIN via India Post), `address`, `pincode`, `payment_terms_days` default 15, `tds_percent` default 0, `country` default "IN".
- Extend `invoice`: `supply_type` (intra|inter|export_lut) auto from supplier vs client state, `sac` default "998314", `gst_rate` (0|5|12|18|28; replaces tax_percent for new invoices, keep old field readable), `due_on` = issued_on + client terms, `currency` (INR|USD...), `fx_rate` Decimal|null. Kind `payment`: `invoice_id`, `received_on`, `amount`, `tds_deducted`, `mode` (neft|upi|cheque|swift), `ref`.
- Settings kind `business_profile` (single): legal_name, gstin, state_code (37 = Andhra Pradesh), lut_arn, bank IFSC (validated via Razorpay IFSC), invoice_prefix.
- Calc: GSTIN check char: chars map to 0–35 ("0-9A-Z"); for i=0..13, `p = v(c_i) × (1 if i even else 2)`; `s += p // 36 + p % 36`; check = `(36 − s % 36) % 36`. Tax: intra ⇒ `cgst = sgst = money(taxable × rate/2/100)`; inter ⇒ `igst = money(taxable × rate/100)`; export_lut ⇒ 0. `total = taxable + taxes`. `settled = Σ(amount + tds_deducted)`; `balance = total − settled`; status paid when balance ≤ 0. `days_overdue = max(0, today − due_on)`; buckets current, 1–30, 31–60, 61–90, 90+. `DSO = (receivables at month end / revenue of last 90 days) × 90`. FY invoice number `F9/26-27/001` (FY starts 1 Apr; ≤16 chars).
- Endpoints: `GET /api/d/f9/receivables` (aging + per client), `GET /api/d/f9/gst/{yyyy-mm}` (outward taxable, CGST, SGST, IGST, zero-rated totals for GSTR-1/3B prep), `GET /api/d/f9/invoices/{id}/print` (Rule 46 fields, amount in Indian words).
- Screen: Invoices tab adds GST split, due/overdue chips, Record payment; new Receivables card with buckets; GST month card.
- AI: polite/firm reminder drafts by bucket (`ask_ai`); mock: three fixed templates (gentle 1–30, firm 31–60, MSME-45-day notice 61+).
- Approvals: sending reminder/invoice email waits for M8 `email.send`; until then "Copy text". Recording payments is internal.
- Tests: `27AAPFU0939F1ZV` valid, change last char ⇒ 422; supplier 37 client 37 taxable 50,000 @18 ⇒ CGST 4,500 SGST 4,500 total 59,000; client 29 ⇒ IGST 9,000; taxable 333.33 intra ⇒ each 30.00 (29.9997 → 30.00), total 393.33; payment 53,100 + TDS 5,000 on 59,000 ⇒ balance 900 (not paid); due 2026-10-01, today 2026-11-20 ⇒ 50 days ⇒ 31–60; FY: 2027-03-31 ⇒ 26-27, 2027-04-01 ⇒ 27-28; old invoices with only tax_percent still total correctly.

### P1-3 Compliance calendar
Value: never miss a GST/TDS/PF date.
- Computed rules (code table, not records) with toggles in `business_profile`: `gst_scheme` (monthly|qrmp), `has_employees_pf`, `tds_deductor`, `advance_tax`. Kind `filing`: `obligation` (gstr1|gstr3b|tds_deposit|tds_return|advance_tax|pf_esi|ptax|gstr9), `period` "2026-10", `filed_on`, `reference` (ARN).
- Calc: GSTR-1 = 11th of period+1 (QRMP 13th after quarter); GSTR-3B = 20th (QRMP AP 22nd); TDS deposit 7th (March period ⇒ 30 Apr); PF/ESI 15th; advance tax 15 Jun/Sep/Dec/Mar with cumulative 15/45/75/100%; TDS returns 31 Jul/31 Oct/31 Jan/31 May. If due date is Sunday, show it unchanged with note "check portal for extensions" (no guessing). `status` = filed | due_soon (≤7 days) | overdue.
- Endpoint `GET /api/d/f9/compliance?months=3`. Screen: "Next 90 days" list with Mark filed. AI: none. Approvals: none (internal). Each row links the official portal.
- Tests: today 2026-11-20, monthly ⇒ GSTR-3B for 2026-10 due 2026-11-20 (due_soon/today), GSTR-1 2026-11 due 2026-12-11; TDS for 2027-03 due 2027-04-30; advance tax next 2026-12-15 at 75%.

### P1-4 Expenses & 13-week cash flow
Value: know today whether salaries can be paid in 8 weeks.
- Kind `expense`: `category` (salary|rent|software|freelancer|tax|other), `amount`, `frequency` (once|weekly|monthly|quarterly|yearly), `next_on` date, `vendor`, `gst_input` Decimal. Kind `cash_balance`: `as_of`, `amount` (latest wins).
- Calc: weeks start Monday (India date). Receipts per week = Σ invoice balance whose `expected_on` (= due_on + client avg delay, avg delay = mean(received_on − due_on) of client's paid invoices, floored at 0) falls in that week, overdue >90 days excluded unless flagged; plus open deals × probability at expected_close (toggle, off by default). Payments = recurring expansions of expenses. `closing_w = opening_w + receipts_w − payments_w`; `opening_1 = latest cash_balance`. `runway_weeks` = first week with closing < 0 (else "13+"). `monthly_burn = Σ monthly-normalised expenses` (weekly×52/12, quarterly/3, yearly/12).
- Endpoint `GET /api/d/f9/cashflow?weeks=13`. Screen: table + line chart, red weeks highlighted, runway Stat. AI: none. Approvals: none.
- Tests: balance 2,00,000; salary 1,50,000 monthly next 2026-11-30; invoice balance 1,00,000 expected 2026-12-02, today 2026-11-20 (Fri) ⇒ weeks of 16 Nov and 23 Nov close 2,00,000; week of 30 Nov closes 2,00,000 + 1,00,000 − 1,50,000 = 1,50,000; week of 28 Dec (next salary) 0; yearly 12,000 ⇒ burn 1,000/month.

### P1-5 Weekly review & KPI scorecard
Value: one Monday screen that tells the truth about the business.
- Kind `weekly_review`: `week_start` date (unique), `wins`, `misses`, `priorities` [3], `kpis` snapshot {revenue_invoiced, collected, weighted_pipeline, overdue_amount, dso, utilisation, active_projects, red_projects}.
- Endpoint `GET /api/d/f9/scorecard?week=YYYY-MM-DD` (computed live), `POST /api/d/f9/weekly-review/draft` (AI). KPI red rules: overdue_amount > 20% of receivables; pipeline weighted < 3× monthly target (target in business_profile); utilisation < 60% or > 90%.
- AI: summarise numbers + notes into wins/misses/priorities via `ask_ai_json` (model {wins:list, misses:list, priorities:list[3]}); mock ⇒ rule-based bullets from red KPIs. Approvals: optional `memory.create` proposal "save this week's lesson" (existing action).
- Tests: snapshot frozen at save; duplicate week ⇒ 409; mock output deterministic.

### P2
- **Delivery health**: kinds `milestone` (project_id, name, percent_of_budget, due_on, done_on), `timesheet` (project_id, person, date, hours ≤24, billable), `raid` (type, impact 1–5, probability 1–5, owner, mitigation, due_on); task gains `assignee`, `due_on`. Calc: `burn = Σhours × cost_rate / budget`; `EV = budget × Σ percent of done milestones`; `PV = budget × Σ percent of milestones due ≤ today`; `CPI = EV/AC`, `SPI = EV/PV`; RAG = red if CPI<0.9 or SPI<0.9 or overdue milestone, amber <1.0. Utilisation = billable hours / (working days × 8) using Google India holidays ICS for working days. Example: budget 4,00,000, done 40%, due 60%, cost 2,00,000 ⇒ EV 1,60,000, CPI 0.8, SPI 0.667 ⇒ red.
- **SOP library**: kind `sop` (owner, trigger, steps list, version, last_reviewed); stale if >180 days; AI turns notes into checklist (mock: split lines).
- **Client communication log + status mail draft**: kind `touchpoint` (client_id, channel, summary, follow_up_on); Friday AI status draft per project; send via M8 approval.
- **Career coach** (career dept): kinds `goal` (horizon quarter|year, key_results [{text, target, current}], linked to UPSC/F9/NGO), `skill` (name, esco_uri, current 1–5, target 1–5, evidence), `brag` (date, achievement, impact, metric, link), `coaching_session` (GROW: goal, reality, options, will, next_review). Calc: KR progress = current/target capped 1; goal score = mean KR; skill gap = Σ max(0, target−current). Endpoints `/goals/review`, `/skills/suggest?occupation=` (ESCO keyless). AI: GROW coach questions (mock: fixed GROW question bank, like existing QUESTION_BANK), appraisal summary from brag doc. Tests: KRs 3/4, 10/10, 0/5 ⇒ 0.583.

### P3
- FX for export invoices (Frankfurter, fallback jsdelivr; cached daily; `fx_rate` locked at issue date; INR value = money(amount × rate)).
- PIN → state autofill and IFSC check in forms.
- Market signals: Remotive (credit + link back), HN Algolia; Adzuna/data.gov.in only after owner signs up for free keys.

## 9. Risks

- **Not tax/legal advice**: every GST/TDS screen shows "Prepared for your CA; verify on gst.gov.in / incometax.gov.in". Rates, thresholds, due dates and the Income-tax Act 2025 section numbers change by notification; rules live in one code table with a `verified_on` date and a test.
- **Not an e-invoice/IRN system**: if turnover > ₹5 crore, invoices must be registered on the IRP; the app only drafts. No filing is ever done by the app.
- **Accuracy**: forecasts are estimates; label weighted pipeline and cash forecast as such. Money uses Decimal half-up, per-line rounding documented; rupee-rounding of grand total optional and shown.
- **Privacy**: client GSTINs, bank details, salaries are business-confidential and some employer data belongs to F9 Tech, not the owner personally — confirm the owner may keep it here; never send to AI unless needed (proposal/review prompts exclude bank details and GSTINs); deletion erases content.
- **Third-party terms**: Remotive requires attribution and link-back; community APIs (India Post, currency-api) have no SLA — cache and degrade gracefully; never scrape GST/MCA portals.
- **Outside actions**: no email/WhatsApp to clients without M8 approval actions; drafts only.
- **Career coaching** is supportive, not psychological or HR advice.

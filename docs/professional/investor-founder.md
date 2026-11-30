# Investor & Founder: professional spec for the `finance` department (M9b)

Owner context: one person in Vizag, salaried at F9 Tech, preparing for UPSC CSE 2027, learning Indian markets, and planning to fund and evaluate their own ventures (AI agents, apps, a startup, an NGO in 2027, schools). **Education and record keeping only, never advice.** Everything below is free. Data sources were checked with real requests on 2026-11-20.

---

## 1. The professionals and what "good" looks like

**A. Self-directed retail investor (learning stage).** Owns equity, mutual funds and index funds through a demat account and an MF platform. Good looks like:
- A **written Investment Policy Statement (IPS)**: goals, time horizon, target asset allocation, rebalancing bands, and assets they will not buy.
- An **emergency fund first** (6 months of expenses), then mostly low-cost index funds. Single stocks only after a written thesis.
- **Knows their real return** (XIRR after costs and tax), not just "it's up".
- Keeps a **decision journal** and judges *process* separately from *outcome*.
- Can read a balance sheet, P&L and cash-flow statement and explain a valuation in one paragraph.
- Pays tax correctly: capital gains computed per lot, reported in the ITR.

**B. Founder / venture evaluator (own-capital allocator).** Treats each idea as a small fund decision. Good looks like:
- Every idea has a **one-page thesis**, its **riskiest assumption**, and a **cheap test** with a kill criterion, written down before money is spent.
- Unit economics and **runway** are known to the month. Budget against actuals is reviewed monthly.
- Each venture has a **capital cap** (the most money it can lose) and **stage gates** (idea, validated, MVP, traction, scale).
- Picks the right legal and funding vehicle: bootstrapping, DPIIT recognition, Seed Fund, angels, or (for the NGO and schools) a Section 8 company or trust with 12A/80G and CSR-1.

## 2. How they work

| Cadence | Investor | Founder/evaluator |
|---|---|---|
| **Daily** (5 min, optional) | No trading. Glance at index level and P/E only to learn context. Write a journal entry when *tempted* to act. | Log spends and receipts per venture. Note one customer conversation or insight. |
| **Weekly** (Sun, 30 min) | Refresh prices (AMFI NAV, NSE bhavcopy). Read one annual report section. Review open decisions whose `review_on` date has passed. | Experiment review: hypothesis, result, keep or kill. Update the pipeline. |
| **Monthly** (1st weekend) | SIP confirmation, net-worth snapshot, allocation drift check (rebalance only if outside the band). Log dividends. | Budget against actuals, burn, runway and unit-economics refresh. Funding pipeline follow-ups. |
| **Quarterly** | Read the results of held companies (P&L, cash flow). Check thesis "breakers". Advance tax instalments (15 Jun, 15 Sep, 15 Dec, 15 Mar) if capital gains are large. | Stage-gate review: continue, pivot or stop. Capital cap check. |
| **Yearly** | Review the IPS. Tax-loss and gain harvesting window (Jan–Mar, within the ₹1.25 lakh LTCG exemption). ITR by 31 Jul. Fund portfolio overlap review. | Annual plan and budget, NGO and school filings, grant and CSR calendar (most CSR budgets are approved Apr–Jun). |

Key decisions: how much to invest each month; asset mix; whether a stock meets the checklist; when to sell (only if the thesis is broken, rebalancing, or the goal is reached); which venture gets the next ₹X and when to stop one.

## 3. Artifacts they keep

1. **IPS**: goals[], horizon_years, target_allocation {equity, debt, gold, cash}%, rebalance_band_pct, max_single_stock_pct, banned_list, emergency_months.
2. **Transaction ledger**: date, asset_type, symbol or scheme_code, isin, side, units, price, charges, notes.
3. **Holdings and price sheet** (derived): units, avg_cost, last_price, as_of, market value, unrealised P&L, weight%.
4. **Decision journal**: date, asset, decision, thesis, expected outcome, confidence %, pre-mortem, emotional state, review date, actual outcome, lesson.
5. **Company research note**: business model, moat, management, 5-year financials, ratios, valuation range, thesis breakers.
6. **Net-worth snapshot**: month, assets by class, liabilities, net worth.
7. **Venture one-pager** (Lean Canvas plus thesis): problem, customer segment, UVP, channels, revenue, costs, riskiest assumption, stage, capital cap.
8. **Experiment log**: hypothesis, metric, target, cost, start and end, result, decision.
9. **Unit-economics and runway model**: price, variable cost, CAC, churn, fixed costs, cash.
10. **Budget against actuals**: venture, month, category, budget, actual.
11. **Funding and grant pipeline**: source, type, amount, eligibility, deadline, status, docs_needed.
12. **Compliance calendar**: obligation, due date, entity, source link, status.

## 4. Frameworks and methods

- **Asset allocation and rebalancing bands**: rebalance only when a class drifts more than ±5 percentage points from target. Use monthly.
- **Core–satellite**: about 80% low-cost index (core), at most 20% in thesis-driven picks (satellite). Use it when setting the IPS.
- **XIRR (money-weighted return)**: the correct return measure for SIPs and irregular cash flows. Use it for every portfolio view.
- **Total expense ratio and direct plans**: a 1% TER gap compounds. Use when comparing funds.
- **Three-statement reading and DuPont**: ROE = margin × asset turnover × leverage. Shows *why* ROE is high. Use per company.
- **Quality checklist** (cash conversion OCF/PAT > 0.8, D/E < 1, interest coverage > 3, ROCE > cost of capital): a filter before valuation.
- **Valuation basics**: P/E, earnings yield (1/PE) compared with the 10-year G-Sec yield, simple 2-stage DCF and **reverse DCF** (what growth does today's price imply?). Use before any satellite buy.
- **Margin of safety** (Graham): buy only below an intrinsic-value range. Use with DCF.
- **Pre-mortem and base rates** (Kahneman, Tetlock): written before every decision.
- **Process against outcome grid** (Annie Duke): luck vs skill. Use when reviewing decisions.
- **Brier score**: calibrates confidence. Use when reviewing decisions.
- **Lean Canvas and riskiest assumption test** (Ash Maurya, Lean Startup): use when an idea is new.
- **Mom Test** customer interviews: ask about past behaviour, not opinions on the idea. Use during validation.
- **Unit economics** (CM, LTV:CAC ≥ 3, CAC payback < 12 months), **default alive** (Paul Graham: can you reach break-even on current cash?), **runway**. Use monthly per venture.
- **Theory of Change and logframe** (NGO/school): inputs, activities, outputs, outcomes, impact, with indicators. Needed for CSR and grant proposals.
- **Stage gates with kill criteria**: decide in advance what result stops the spending.

## 5. India-specific rules and deadlines (education only; check the source)

- **Capital gains on listed equity and equity MFs** (Finance (No. 2) Act 2024, from 23 Jul 2024): STCG (held ≤12 months) 20% (s.111A); LTCG 12.5% above ₹1.25 lakh a year (s.112A); no indexation. **Debt MFs bought on/after 1 Apr 2023**: taxed at slab (s.50AA). **Income-tax Act 2025** replaces the 1961 Act from 1 Apr 2026 and uses the term "tax year"; section numbers change, so always confirm on https://www.incometax.gov.in.
- **Deadlines**: advance tax on 15 Jun (15%), 15 Sep (45%), 15 Dec (75%), 15 Mar (100%); ITR (non-audit) by 31 Jul; Annual Information Statement (AIS) and Form 26AS on the IT portal show reported trades and dividends; dividends are taxed at slab, with TDS 10% above ₹5,000 (raised to ₹10,000 from FY 2025-26).
- **ELSS** has a 3-year lock-in. The 80C deduction applies only in the old regime; the new regime (s.115BAC) is the default.
- **SEBI**: only SEBI-registered Investment Advisers or Research Analysts may give personalised advice (SEBI (IA) Regulations 2013, (RA) Regulations 2014). The app must therefore never recommend. Check registrations at https://www.sebi.gov.in/intermediaries.html. SEBI's Aug 2024 circular bars regulated entities from associating with unregistered "finfluencers".
- **Nominee and KYC**: SEBI requires nomination (or a formal opt-out) for demat and MF folios. Track this as an IPS checklist item.
- **Startup India / DPIIT recognition** (https://www.startupindia.gov.in): the entity must be under 10 years old with turnover under ₹100 crore. Recognised startups get the s.80-IAC tax holiday (3 of 10 years, needs IMB approval; incorporation before 1 Apr 2030) and self-certification for labour and environment laws. "Angel tax" (s.56(2)(viib)) was abolished from AY 2025-26.
- **Startup India Seed Fund Scheme** (https://seedfund.startupindia.gov.in): through incubators, up to ₹20 lakh grant for proof of concept and up to ₹50 lakh as debt or convertibles. The startup must be DPIIT-recognised and incorporated no more than 2 years before applying.
- **NGO**: three vehicles: a trust (state Trusts Act), a society (Societies Registration Act 1860) or a **Section 8 company** (Companies Act 2013). Then 12A/12AB and 80G registration (Form 10A, provisional for 3 years), **NGO Darpan ID** (https://ngodarpan.gov.in) for government grants, and **CSR-1** registration with MCA to receive CSR funds. Foreign money needs **FCRA** (3 years of existence; https://fcraonline.nic.in).
- **CSR** (Companies Act s.135, CSR Rules 2014): companies with net worth ≥ ₹500 cr, turnover ≥ ₹1,000 cr or net profit ≥ ₹5 cr spend 2% of average net profit of the last 3 years on Schedule VII activities. Education (item ii) qualifies. Public CSR spend data: https://www.csr.gov.in (blocked to scripts; open it in a browser).
- **Schools**: under the RTE Act 2009 and state rules, a school must be run by a not-for-profit (trust, society or Section 8 company) and recognised by the state education department (AP: https://cse.ap.gov.in). For CBSE affiliation see https://saras.cbse.gov.in.

## 6. Free data sources (verified 2026-11-20 with curl)

| # | Source | Exact URL | Format | Key | Result |
|---|---|---|---|---|---|
| 1 | **AMFI NAV (all schemes, latest)** | `https://portal.amfiindia.com/spages/NAVAll.txt` (the old `www.amfiindia.com/spages/NAVAll.txt` 302-redirects here) | `;`-separated text: `Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date`; header rows for category and AMC | No | **Works**: 200, 1.53 MB, NAVs dated 19-Nov-2026 |
| 2 | AMFI NAV history | `https://portal.amfiindia.com/DownloadNAVHistoryReport_Po.aspx?frmdt=01-Nov-2026&todt=05-Nov-2026` (max 90 days per call; optional `&mf=<amc>`) | same style, 8 columns | No | **Works**: 200, 4.8 MB for 5 days (use narrow ranges) |
| 3 | AMFI scheme master | `https://portal.amfiindia.com/DownloadSchemeData_Po.aspx?mf=0` | CSV: AMC, Code, Scheme Name, Type, Category, NAV Name, Min Amount, Launch Date… | No | **Works**: 200, 4.1 MB |
| 4 | mfapi.in (community wrapper over AMFI) | `https://api.mfapi.in/mf/{code}`, `/mf/{code}/latest`, `/mf/search?q=` | JSON `{meta, data:[{date:"dd-mm-yyyy", nav}]}` | No | **Works**: 200. Unofficial, so use it only as a fallback for full history |
| 5 | **NSE CM bhavcopy (UDiFF)** | `https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{YYYYMMDD}_F_0000.csv.zip` | ZIP → CSV: `TradDt,…,ISIN,TckrSymb,SctySrs,…,OpnPric,HghPric,LwPric,ClsPric,…,PrvsClsgPric,…` | No (send a browser User-Agent) | **Works**: 200, 208 KB zip, 20261119 |
| 6 | NSE bhavcopy with delivery % | `https://nsearchives.nseindia.com/products/content/sec_bhavdata_full_{DDMMYYYY}.csv` | CSV: `SYMBOL, SERIES, DATE1, PREV_CLOSE, …, CLOSE_PRICE, …, DELIV_PER` | No | **Works**: 200, 402 KB |
| 7 | NSE equity master | `https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv` | CSV: SYMBOL, NAME, SERIES, LISTING DATE, ISIN, FACE VALUE | No | **Works**: 200, 186 KB |
| 8 | **Nifty indices close plus P/E, P/B, dividend yield** | `https://nsearchives.nseindia.com/content/indices/ind_close_all_{DDMMYYYY}.csv` (mirror `https://www.niftyindices.com/Daily_Snapshot/ind_close_all_{DDMMYYYY}.csv`) | CSV: `Index Name,Index Date,Open,High,Low,Closing Index Value,Points Change,Change(%),Volume,Turnover,P/E,P/B,Div Yield` | No | **Works**: 200. Nifty 50 25514.3, P/E 20.78 on 19-11-2026 |
| 9 | **BSE equity bhavcopy (UDiFF)** | `https://www.bseindia.com/download/BhavCopy/Equity/BhavCopy_BSE_CM_0_0_0_{YYYYMMDD}_F_0000.CSV` | CSV, same columns as NSE UDiFF | No | **Works**: 200, 870 KB |
| 10 | NSE JSON API | `https://www.nseindia.com/api/quote-equity?symbol=INFY` | JSON | needs cookies | **Blocked** (403 Access Denied). Do not use |
| 11 | BSE JSON API | `https://api.bseindia.com/BseIndiaAPI/api/...` | JSON | n/a | **Blocked** (403). Do not use |
| 12 | MOSPI CPI API | `https://api.mospi.gov.in/api/cpi/getCPIIndex?Format=JSON&limit=2` | JSON `{data:[{year,month,sector,index,inflation}]}` | No | **Works**: 200. Use for real (inflation-adjusted) returns |
| 13 | World Bank India indicators | `https://api.worldbank.org/v2/country/IND/indicator/FP.CPI.TOTL.ZG?format=json` | JSON | No | **Works**: 200 (CC BY 4.0) |
| 14 | RBI press releases RSS | `https://www.rbi.org.in/pressreleases_rss.xml` | RSS 2.0 | No | **Works**: 200, 61 KB (policy rate, G-Sec auction cut-offs) |
| 15 | RBI DBIE (statistics database) | `https://data.rbi.org.in/DBIE/` (old `dbie.rbi.org.in` timed out) | JS single-page app; manual Excel downloads | No | **Manual only**: the page loads (200) but has no simple keyless endpoint. Link to it; do not scrape |
| 16 | SEBI RSS | `https://www.sebi.gov.in/sebirss.xml` | RSS | No | **Responds but empty** (200, 0 items). Low value |
| 17 | Frankfurter FX (ECB rates) | `https://api.frankfurter.app/latest?from=USD&to=INR` | JSON | No | **Works**: 200, USD/INR 93.3 (19-11-2026). Not RBI; for learning only |
| 18 | data.gov.in OGD API | `https://api.data.gov.in/resource/{id}?format=json&api-key=KEY` | JSON/CSV | **Free key** (sign up at https://data.gov.in → My Account → API key) | **Needs key**: 400 "Authorization field missing" without one. Optional (CSR, MSME datasets) |
| 19 | Startup India / Seed Fund / NGO Darpan portals | links in §5 | HTML | No | 200, but **link only** (no API) |
| 20 | csr.gov.in, mca.gov.in | as above | HTML | n/a | **Blocked to scripts** (403). Link only |

Rules for all sources: rate limits are not published, so fetch **at most once a day per file** after 7 pm IST (market files appear about 6 pm), cache the result as items, and use a timeout of 20 s and a size cap of 10 MB (the AMFI history file is large, so ask for ≤ 7 days at a time). Terms: NSE, BSE and AMFI data are for personal, non-commercial use; never republish it. **Out of scope (paid or keyed)**: real-time quotes, Kite Connect (₹2,000/month), Screener/Trendlyne premium, Tickertape Pro, CMIE Prowess, Yahoo Finance scraping (against its terms), Alpha Vantage for NSE (poor coverage). Company financial statements have **no free keyless API**: NSE corporate-filing APIs are blocked. The owner enters key figures from the annual report PDF (link the BSE or NSE filing page), with AI-assisted extraction from pasted text.

## 7. Gap analysis against the existing code

**Already built** (`apps/api/app/depts/finance/`, `apps/web/src/app/(app)/d/finance/`):
- Kinds `watch` (symbol, name, thesis, risks) and `note` (topic) through `kit.items_router`.
- Exact Decimal calculators: SIP, lumpsum, FD, EMI, CAGR (`logic.py`, rounding half-up, with `DISCLAIMER`).
- `/explain` AI teacher with a mock fallback; web helpers `formatMoney` (Indian grouping) and `checkField`.
- The router comment says "no live prices: every free source needs a paid plan or an API key". **This is now false**: sources 1, 5, 8 and 9 above are keyless end-of-day files.

**Missing**:
- Transaction ledger, holdings, XIRR, end-of-day prices
- IPS and allocation drift
- Decision journal with review dates and calibration
- Financial-statement ratios and valuation
- Venture evaluation (unit economics, runway, break-even, experiments, budgets)
- Funding and compliance calendar
- Net worth
- Tax-lot (FIFO) capital-gains estimates

`watch` should gain an optional `scheme_code` / `isin` and pick up its last price from the cache.

## 8. Features to build

Shared conventions: all money is `Money` Decimal; dates are ISO; every computed number is derived at request time, not stored (DEPARTMENT_KIT rule). Price cache items are the exception because they are fetched facts. New logic goes in `logic.py` (or `invest.py` / `venture.py`) with Decimal at 100 digits. Fetch code goes in `depts/finance/sources.py` with a replaceable `http_client` (same pattern as `app/research/sources.py`).

### P1-1. Portfolio ledger, end-of-day prices and XIRR
**Value:** see your true holdings, current value and real return from your own records, using free daily prices.
- **Kinds:** `txn` {asset_type: "equity"|"mf"|"etf"|"gold"|"fd"|"other", symbol?: str, scheme_code?: int, isin?: str, side: "buy"|"sell"|"dividend"|"charge", units: Decimal(≤4dp), price: Money, charges: NonNegativeMoney=0, trade_date: date, account: str}. `price` {key ("NSE:INFY" / "AMFI:120503"), close: Decimal, as_of: date, source: "amfi"|"nse"|"bse"} (one item per key, upserted).
- **Endpoints:** `POST /api/d/finance/prices/refresh` (fetches AMFI NAVAll plus the NSE CM bhavcopy for the last trading day, falling back to as many as 5 earlier days; updates only keys present in `txn`/`watch`; commits before the network call); `GET /portfolio` → holdings[], totals, xirr_percent, stale_days; `GET /portfolio/realised?fy=2026-27`.
- **Calculations:**
  - Holdings use FIFO lots (the order the tax rules assume for demat): each buy is a lot; a sell consumes the oldest lots. avg_cost = Σ(remaining_units × lot_cost incl. charges) / remaining_units.
  - market_value = units × close; unrealised = market_value − cost; weight% = mv / Σmv × 100.
  - **XIRR**: find r such that Σ CF_k / (1+r)^((d_k − d_0)/365) = 0, with buys negative, sells and dividends positive, and today's market value as the final positive flow. Solve by Newton–Raphson from 0.1 (max 100 iterations, tolerance 1e-10), falling back to bisection on [−0.9999, 100]. Return 422 when all flows have the same sign.
- **Screen:** "Portfolio" card (totals as Stat tiles, holdings table that stacks to cards at 390px, "Prices as of 19-Nov-2026 (AMFI/NSE)", refresh button, stale warning when older than 3 days), plus an "Add transaction" form.
- **AI:** none needed. Mock-safe by design.
- **Approvals:** none (the fetch is a read-only public file, and only our own DB is written).
- **Tests (hand-worked):**
  - Buy 100 units at ₹100 on 2025-01-01, close ₹110 on 2026-01-01 (365 days): XIRR = 10.00%.
  - FIFO: buy 10 @ 100, buy 10 @ 120, sell 15 @ 130. Remaining 5 units @ 120, realised = 15×130 − (10×100 + 5×120) = 1950 − 1600 = ₹350.
  - Parsers: feed recorded snippets of the NAVAll and bhavcopy formats through `httpx.MockTransport`, including the header lines and a "N.A." NAV.
  - A holiday produces 404s, so the fetcher walks back up to 5 days.
  - Another user's txn returns 404.

### P1-2. Decision journal with calibration
**Value:** learn from your own decisions, separating luck from skill.
- **Kind** `decision`: {asset_ref: str, decision: "buy"|"sell"|"hold"|"skip"|"fund_venture"|"stop_venture", amount?: Money, thesis: Text, base_rate?: Text, pre_mortem: Text, confidence_pct: int 50–99, prediction: Text (falsifiable, e.g. "revenue CAGR ≥ 15% over FY26–28"), emotion: "calm"|"fomo"|"fear"|"greed"|"bored", review_on: date (stored as `due_at`)}. On review: outcome_true: bool, process_score 1–5, outcome_score 1–5, lesson: Text; status becomes `done`.
- **Endpoints:** `GET /decisions/due` (due_at ≤ today, open); `GET /decisions/calibration` → brier, buckets[{band:"50-59",n,hit_rate}], grid counts.
- **Calculations:**
  - Brier = mean((p − o)²), where p = confidence/100 and o = 1 if the prediction came true, else 0.
  - Example: p = 0.7 true → 0.09; p = 0.9 false → 0.81; mean = 0.45.
  - Grid: good process is process_score ≥ 4 and good outcome is outcome_score ≥ 4, giving four cells ("earned", "lucky", "unlucky", "deserved").
- **Screen:** "Decisions due" list (top of page), new-decision form with a required pre-mortem, and a calibration table.
- **AI:** `ask_ai_json` produces a "devil's advocate" (3 counter-arguments plus base-rate questions) from the thesis text, treated as data. Mock mode shows a fixed checklist of questions.
- **Approvals:** "Save lesson to memory" proposes `memory.create` (an existing action) so lessons reach the central brain only with approval.
- **Tests:** the Brier example above; empty set gives brier `null`; a confidence of 100 is rejected (422).

### P1-3. Venture evaluator: one-pager, unit economics, runway, break-even
**Value:** decide with numbers which idea gets your money and when to stop.
- **Kinds:**
  - `venture` {vtype: "ai_agent"|"app"|"startup"|"ngo"|"school", stage: "idea"|"validating"|"mvp"|"traction"|"scale"|"stopped", problem, customer, uvp, riskiest_assumption, capital_cap: Money, kill_criteria: Text, legal_form?: "none"|"proprietorship"|"llp"|"pvt_ltd"|"section8"|"trust"|"society"}.
  - `venture_model` {venture_id: int, price: Money (per unit or month), variable_cost: NonNegativeMoney, fixed_cost_month: NonNegativeMoney, cac: NonNegativeMoney, monthly_churn_pct: Rate, cash: NonNegativeMoney, revenue_month: NonNegativeMoney, cost_month: NonNegativeMoney}.
  - `experiment` {venture_id, hypothesis, metric, target: Decimal, cost: NonNegativeMoney, result?: Decimal, decision?: "keep"|"pivot"|"kill"}.
- **Endpoints:** `POST /venture/calc` (stateless) and `GET /ventures/{id}/summary` (model plus experiments plus spend from P2-2).
- **Formulas:**
  - CM = price − variable_cost; CM% = CM/price.
  - Break-even units/month = ceil(fixed_cost_month / CM) (undefined if CM ≤ 0).
  - LTV = CM / (churn/100) (undefined if churn = 0, shown as "∞, set churn").
  - LTV:CAC; CAC payback months = CAC / CM.
  - net_burn = cost_month − revenue_month; runway_months = cash / net_burn (when net_burn ≤ 0, show "default alive").
  - Capital used% = Σspend / capital_cap.
- **Hand-worked example:** price ₹499/month, variable ₹99, so CM = ₹400 (80.16%). Fixed ₹40,000/month gives break-even = 100 subscribers. Churn 5% gives LTV = ₹8,000; CAC ₹2,000 gives LTV:CAC = 4.0 and payback = 5 months. Cash ₹3,00,000 with cost ₹60,000 and revenue ₹20,000 gives burn ₹40,000 and runway 7.5 months.
- **Screen:** "Ventures" card list (stage pill, runway, capital used bar), detail with the one-pager, model inputs and results, and the experiment log.
- **AI:** `ask_ai_json` critiques the one-pager: riskiest assumptions and the cheapest test for each, in Mom Test style. Mock mode returns a static riskiest-assumption checklist per `vtype` (for an NGO: beneficiary need, funder fit, registration time).
- **Approvals:** none (internal). Contacting funders, if ever, would go through approvals.
- **Tests:** the example above; CM ≤ 0 gives break-even `null` plus a message; churn 0; burn ≤ 0 gives "default alive"; rounding half-up.

### P1-4. Market context tile (index valuation)
**Value:** learn what "expensive" or "cheap" means for the market without predicting it.
- **Data:** the `ind_close_all` file (source 8) is stored as `price` items with keys "IDX:Nifty 50" and extra fields pe, pb, div_yield.
- **Calculation:** earnings yield = 100/PE (20.78 → 4.81%). Show it next to a G-Sec 10-year yield the owner enters (no free keyless feed). Percentile of today's PE within the stored history = rank/n.
- **Screen:** a Stat row with the education caption "context, not a signal".
- **Tests:** a parser fixture, plus the 100/PE arithmetic.

### P2
- **P2-1. Company statement reader.**
  - Kind `financials` {symbol, fy, revenue, ebit, pat, interest, total_assets, equity, debt, cash, cfo, capex, shares_out}.
  - Ratios: ROE = PAT/avg equity; ROCE = EBIT/(equity+debt−cash); D/E; interest coverage = EBIT/interest; OCF/PAT; FCF = CFO − capex; EPS; DuPont split.
  - Valuation: P/E = price/EPS; 2-stage DCF: IV = Σ_{t=1..N} FCF₀(1+g)^t/(1+r)^t + [FCF_N(1+g_T)/(r−g_T)]/(1+r)^N, with 422 if r ≤ g_T. Reverse DCF solves g by bisection.
  - Example: FCF₀ 100, g 10%, N 2, r 12%, g_T 4%. Year 1 = 110/1.12 = 98.21; year 2 = 121/1.2544 = 96.46; TV = 121×1.04/0.08 = 1573/1.2544 = 1253.99; total 1448.66.
  - AI extracts figures from pasted annual-report text (`ask_ai_json`; the owner confirms each field). Mock: manual entry only.
- **P2-2. Budget against actuals and spend log.** Kinds `budget_line` {venture_id, month "YYYY-MM", category, budget} and `spend` {venture_id, date, category, amount, note}. Variance = actual − budget; variance% = variance/budget.
- **P2-3. IPS and allocation drift.** Kind `ips` (single item). drift_pp = actual% − target%; flag when |drift| > band. Rebalance amount for class c = target% × total − current_c.
  - Example: total ₹10L, equity 78% against target 70% with a 5pp band gives drift 8pp, flagged, move ₹80,000.
  - Emergency fund months = liquid/monthly_expense.
- **P2-4. Funding and compliance calendar.**
  - Kinds `funding_lead` {venture_id, source_type: "bootstrap"|"grant"|"seed_fund"|"angel"|"csr"|"loan"|"donation", name, amount, deadline, eligibility, status: "research"|"applying"|"submitted"|"won"|"lost"} and `obligation` {title, due_at, entity, source_url}.
  - Seeded with advance-tax dates, ITR 31 Jul and 12A/80G renewal reminders.
  - Approvals: "Add to UPSC/planner" through existing actions only. A calendar sync is a future connector action.
- **P2-5. Capital-gains estimator (education).** From FIFO realised lots per FY: STCG at 20%; LTCG at 12.5% on (LTCG − ₹1,25,000)⁺. The rates live in a dated constants table with a source URL.
  - Example: LTCG ₹2,00,000 gives tax ₹9,375 (plus cess 4%, ₹375, total ₹9,750).
  - Always labelled "estimate; verify with AIS and a CA".

### P3
- **Net-worth snapshot** (kind `networth` per month) and a real-return view using MOSPI CPI: real = (1+nominal)/(1+inflation) − 1.
- **Watchlist upgrade**: thesis breakers, last price from the cache, "days since thesis review".
- **Weekly finance review** via `ask_ai` over a summary of this week's decisions and spend (mock: a template).
- **Feeds**: RBI press releases RSS (policy rate, auction cut-offs) as learning notes. This links to the UPSC economy syllabus.
- **NGO/school setup checklist** generated per `legal_form`, with official links.

## 9. Risks

- **Legal:** SEBI forbids unregistered personalised advice. Every AI prompt must keep "Teach concepts only; never recommend buy/sell/hold or predict prices" (already in `EXPLAIN_SYSTEM`), and every screen and response shows `DISCLAIMER`. The devil's-advocate prompt critiques the owner's reasoning; it never offers an alternative pick.
- **Tax accuracy:** rates change every Budget, and the 2025 Act renumbers sections. Keep rates in one dated table, show the "as of" date and the source, and treat all output as an estimate.
- **Data accuracy:** end-of-day only, files can be late or missing (holidays), formats change (NSE switched to UDiFF in 2024). Show `as_of` and the source on every price, never fill gaps silently, and fail parsers loudly with tests on fixtures. Corporate actions (splits, bonuses) are not handled automatically, so the owner records an adjusting `txn`.
- **Terms:** exchange files are for personal use; never republish them or expose them to other users. Fetch once a day.
- **Privacy:** holdings and venture plans are sensitive. They are stored only in the owner's DB under `user.id`, never sent to AI unless the owner presses an AI button (and then only the text they chose). They never go into logs or test fixtures.
- **Behavioural:** price refresh could encourage over-checking, so default to a weekly refresh and give no intraday data.
- **Venture models** are only as good as their inputs. Show formulas and inputs next to every result, as the current calculators already do.

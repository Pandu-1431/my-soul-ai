# NGO Founder & Volunteer Programme Lead — professional spec (department `ngo`)

Researched 2026-11-20 for M9b. Builds on the existing workspace (`apps/api/app/depts/ngo/`, `apps/web/src/app/(app)/d/ngo/`). Not legal or tax advice: every rule below is checked with a CA/CS or the official portal before acting.

## 1. The professionals and what "good" looks like

| Role | Who | Good looks like |
|---|---|---|
| **Founder / Chief Functionary** | Sets mission, chooses legal form, signs filings, fundraises | Registered on time with 12A/80G and NGO Darpan; never misses a statutory date; a written Theory of Change; board meets on schedule with minutes |
| **Programme manager** | Plans and runs beach clean-ups, blood camps, menstrual-health/PCOD sessions, reuse drives | Every event has permissions, a staffed roster, a safety brief, and measured outputs (kg, units, pre/post scores) logged within 48 h |
| **Volunteer coordinator** | Recruits, screens, onboards, deploys, recognises volunteers | Consent and emergency contacts on file; minors only with parental consent; retention tracked; no event under-staffed |
| **Finance & compliance lead** (founder at first; part-time CA later) | Receipts, 80G certificates, books, TDS, ITR-7, audit | Every rupee receipted; restricted funds tracked separately; 85% application rule watched; Form 10BD filed by 31 May |
| **Safeguarding focal point** | Owns child/adolescent and data protection | Policy signed by every volunteer; incident register; no photos of minors without consent |

A credible first-year NGO in Vizag: legal entity + PAN + bank account in Q1, provisional 12A/80G applied immediately, Darpan ID, 12-20 well-documented events, an annual report with numbers that a CSR team can verify. CSR money is realistically a year-4 goal (see §5), so years 1-3 run on individual donors, small grants, and in-kind support.

## 2. How they work

**Daily (15-30 min):** check messages from volunteers/partners; log yesterday's event outputs and receipts; reply to sign-ups; glance at the compliance "due in 14 days" list.

**Weekly:** Monday plan: events in the next 21 days, roster shortfalls, permissions pending (GVMC, police for gatherings, beach/port authorities, school principals, licensed blood centre); Thursday: confirm volunteers and weather; weekend: run event, attendance, photos (consented), waste weighing; Sunday evening: update indicators and thank-you messages.

**Monthly:** close the books (reconcile bank to receipts register), deposit TDS by the 7th if any was deducted, volunteer-hours and retention report, one donor/partner update, social-media impact post (through Approvals), review risk register.

**Quarterly:** board/governing-body meeting (agenda, minutes, conflict-of-interest declarations), logframe review (actual vs target), TDS returns, budget vs actual, safeguarding review.

**Yearly (FY Apr-Mar):** audit by a CA, Form 10B/10BB, ITR-7, Form 10BD/10BE, annual report, AGM (if Section 8), renew policies, refresh Theory of Change, plan the next year's calendar around monsoon (Jun-Sep: few beach events), International Coastal Cleanup Day (3rd Saturday of September), National Voluntary Blood Donation Day (1 Oct), Menstrual Hygiene Day (28 May), World Environment Day (5 Jun).

**Key decisions:** legal form; which programme to scale; whether to take a grant with restrictions; whether an event goes ahead (weather, staffing, permissions); whether a volunteer may work with minors.

## 3. Artifacts they keep

| Artifact | Key fields |
|---|---|
| Legal-form decision memo | options, criteria scores, chosen form, reasons, date |
| Registration tracker | step, authority, documents, fee, filed_on, reference_no, status |
| Statutory register | PAN, TAN, registration no., 12A/12AB no. + validity, 80G no. + validity, Darpan ID, CSR-1 no., FCRA no. |
| Compliance calendar | obligation, law/section, frequency, due rule, next due, owner, filed_on, ack no. |
| Governing body register | name, role, DIN (Section 8), appointed_on, ceased_on, COI declaration date |
| Minutes book | meeting type, date, quorum present, resolutions, attachments |
| Volunteer register | name, phone, email, dob, minor flag, guardian consent, emergency contact, blood group, skills, consent version, safeguarding training date, status |
| Attendance / hours log | event, volunteer, checked_in, hours |
| Event plan + after-action report | type, location, permissions, risk checklist, needed/assigned, outputs, issues, lessons |
| Donation receipt register | receipt no., date, donor, PAN, mode, amount, purpose (corpus/restricted/general), 80G eligible |
| Fund ledger | fund, source, restricted?, received, spent, balance |
| Theory of Change + Logframe | goal, outcomes, outputs, activities, indicators, baseline, target, MoV, assumptions |
| Funder pipeline | funder, type (CSR/foundation/individual), Schedule VII item, ask, stage, next action, deadline |
| Safeguarding incident register | date, type, people involved (coded), action, reported_to, closed_on |
| Risk register | risk, likelihood 1-5, impact 1-5, score, mitigation, owner |

## 4. Frameworks and methods

- **Theory of Change (ToC):** backwards map from long-term change to preconditions, with assumptions. Use at founding and yearly refresh; CSR teams ask for it.
- **Logical Framework (LFA/logframe):** 4×4 matrix (Goal/Outcome/Output/Activity × Indicator/Means of verification/Assumptions). Use for every proposal and quarterly review.
- **SMART indicators:** Specific, Measurable, Achievable, Relevant, Time-bound; use when writing any indicator.
- **OECD-DAC criteria:** relevance, coherence, effectiveness, efficiency, impact, sustainability; use for annual self-evaluation.
- **Pre/post test with normalised gain:** for awareness sessions, `g = (post − pre) / (max − pre)`; use instead of raw % change so high-baseline groups are not penalised.
- **Most Significant Change:** collect short stories of change; use quarterly alongside numbers.
- **Volunteer lifecycle (recruit → screen → orient → train → deploy → recognise → retain/exit):** use to design the volunteer pipeline.
- **Fundraising cycle (identify → qualify → cultivate → ask → steward):** use for the funder pipeline stages.
- **Risk matrix (likelihood × impact, 1-25):** use before every event and monthly.
- **Fund accounting (restricted vs unrestricted):** ICAI's Technical Guide on Accounting for NPOs; use for every receipt.
- **Keeping Children Safe standards / Do No Harm:** use for school/adolescent PCOD and menstrual-health sessions.
- **SDG and Schedule VII mapping:** tag each programme (e.g., beach clean-up → SDG 14, Schedule VII (iv); blood camps and MHM → SDG 3/5/6, Schedule VII (i)).

## 5. India rules, deadlines and compliance (verify current versions)

**Legal forms**
| | Public charitable trust | Society | Section 8 company |
|---|---|---|---|
| Law | Indian Trusts Act 1882 principles + Registration Act 1908 (AP has no general public-trusts act) | Andhra Pradesh Societies Registration Act, 2001 | Companies Act 2013 s.8; Companies (Incorporation) Rules 2014 r.19-22 |
| Where | Sub-Registrar office (deed registered), AP IGRS `registration.ap.gov.in` | District Registrar of Societies, Visakhapatnam | MCA SPICe+ (INC-32) with INC-13 MoA |
| Minimum people | 2 trustees (practice) | 7 members | 2 directors + 2 members |
| Governance | Trustees, often self-perpetuating; hard to change deed | Elected governing body, annual filings to Registrar | Board, AGM, ROC filings; most credible to CSR funders |
| Cost (indicative, not official) | stamp duty + registration fee + drafting | registration fee + drafting | MCA fee nil for small capital; state stamp duty; DSC; professional fee commonly ₹15k-40k |

**Tax and identity**
- PAN (Form 49A, NSDL/UTIITSL) for the entity; TAN (Form 49B) only once it deducts TDS (staff salary, contractor payments). TDS deposit by the 7th of next month (30 April for March); quarterly returns 24Q/26Q due 31 Jul, 31 Oct, 31 Jan, 31 May.
- 12A/12AB and 80G: new entities apply for **provisional** registration (Form 10A), valid 3 years; convert with Form 10AB at least 6 months before expiry or within 6 months of starting activities, whichever is earlier. Donor statements: Form 10BD by 31 May, certificates Form 10BE to donors by 31 May. Audit report Form 10B/10BB one month before the ITR due date; ITR-7 by 31 October (audited). Apply at least 85% of income in the year; cash donations above ₹2,000 get no 80G deduction. Source: https://www.incometax.gov.in (reachable, HTTP 200).
- **Important:** the Income-tax Act, 2025 replaced the 1961 Act from 1 April 2026; section and form numbers above are the 1961-Act names. Before building, map each to the new Act/Rules on incometax.gov.in and store the law reference as data, not code.
- GST: services by an entity registered under 12AB by way of charitable activities are exempt (Notification 12/2017-CT(Rate), entry 1); registration only above the ₹20 lakh threshold of taxable supplies (AP). Source: https://www.gst.gov.in (HTTP 200).

**CSR**
- Companies Act 2013 s.135 + Schedule VII; Companies (CSR Policy) Rules 2014 (amended 2021). Qualifying companies (net worth ≥ ₹500 cr, turnover ≥ ₹1,000 cr, or net profit ≥ ₹5 cr) spend 2% of average net profit of the previous 3 years.
- Rule 4(1): an independent implementing agency must be a Section 8 company/registered trust/society with 12A and 80G **and an established track record of at least three years** in similar activities. Rule 4(2): register via **Form CSR-1** on MCA (signed by a practising CA/CS/CMA), giving a CSR registration number. So a 2027 NGO can file CSR-1 once 12A/80G arrive, but most corporates will fund it only from ~2030; plan smaller grants first. MCA and csr.gov.in block scripted access (HTTP 403, Akamai).

**NGO Darpan** (NITI Aayog), https://ngodarpan.gov.in (HTTP 200, Angular app, no public API): free unique ID; needed for government grants and FCRA. Needs PAN of the entity and of 3 office bearers, Aadhaar-linked.

**FCRA 2010 (amended 2020)**: no foreign money without registration or prior permission. Registration generally needs 3 years of existence and ≥ ₹15 lakh programme spend over the last 3 years; receipts only into the FCRA account at SBI New Delhi Main Branch; admin expenses ≤ 20%; no transfer of FC to other organisations; annual return FC-4 by 31 December. Source https://fcraonline.nic.in (timed out from this network; reach via browser). For 2027: **do not accept foreign donations, including from NRIs holding foreign citizenship.**

**Section 8 calendar** (if chosen): AGM by 30 Sep; AOC-4 within 30 days of AGM; MGT-7/7A within 60 days; ADT-1 within 15 days; DIR-3 KYC by 30 Sep; board meetings at least one per half-year (Section 8 exemption).

**Programme-specific**
- Blood camps: under the Drugs and Cosmetics Rules 1945, only a licensed blood centre collects blood; the NGO organises. Donor eligibility (NBTC/MoHFW Guidelines for Blood Donor Selection): age 18-65, weight ≥ 45 kg (350 ml) / ≥ 50 kg (450 ml), Hb ≥ 12.5 g/dL, interval ≥ 90 days (men) / ≥ 120 days (women).
- Safeguarding: POCSO Act 2012 s.19/21 mandatory reporting; POSH Act 2013 Internal Committee once ≥ 10 workers; DPDP Act 2023 + DPDP Rules 2025 (phased in): purpose-specific consent for volunteer data, verifiable parental consent for under-18s.
- Waste: Solid Waste Management Rules and Plastic Waste Management Rules — hand collected waste to GVMC; do not burn or dump.
- Health messaging (PCOD, menstruation): awareness only, delivered with a qualified doctor/ANM; no diagnosis or product promotion.
- Volunteer accident cover: Pradhan Mantri Suraksha Bima Yojana (₹20/yr, ages 18-70) is a cheap suggestion for regular volunteers.

## 6. Free data sources (verified 2026-11-20 with curl)

| Source | Endpoint | Format | Key | Limits / licence | Result |
|---|---|---|---|---|---|
| Open-Meteo forecast | `https://api.open-meteo.com/v1/forecast?latitude=17.7&longitude=83.3&daily=precipitation_probability_max,temperature_2m_max,uv_index_max,sunrise&timezone=Asia%2FKolkata&forecast_days=3` | JSON | none | 10,000 calls/day non-commercial; CC BY 4.0 (attribute) | **works** (200, 562 B) |
| Open-Meteo marine | `https://marine-api.open-meteo.com/v1/marine?latitude=17.7&longitude=83.33&hourly=wave_height,sea_level_height_msl&timezone=Asia%2FKolkata` | JSON | none | same | **works** (200); sea level ≈ tide proxy, not for navigation |
| Open-Meteo air quality | `https://air-quality-api.open-meteo.com/v1/air-quality?latitude=17.7&longitude=83.3&current=pm2_5,us_aqi` | JSON | none | same | **works** (200) |
| India Post pincode | `https://api.postalpincode.in/pincode/530003` | JSON | none | undocumented; cache results | **works** (200, 6 post offices, District Visakhapatnam) |
| Nominatim geocoding | `https://nominatim.openstreetmap.org/search?q=RK+Beach+Visakhapatnam&format=json&limit=1` | JSON | none | 1 req/s, real User-Agent, ODbL | **works** (200) |
| eRaktKosh blood stock (MoHFW) | `https://eraktkosh.mohfw.gov.in/BLDAHIMS/bloodbank/nearbyBB.cnt?hmode=GETNEARBYSTOCKDETAILS&stateCode=28&districtCode=-1&bloodGroup=all&bloodComponent=11&lang=0` | JSON with HTML fragments, Latin-1 | none | undocumented internal endpoint, government terms; fetch ≤ once/day, show link back | **works** (200, 413 AP centres, 32 in Visakhapatnam); fragile, treat as optional |
| OpenAlex (evidence for programme design) | `https://api.openalex.org/works?search=menstrual%20health%20education%20intervention&per-page=1` | JSON | none (free key raises budget) | shared $0.10/day keyless budget per IP; CC0 | **works** (already used by `app/research`) |
| Wikipedia action API | `https://en.wikipedia.org/w/api.php?action=query&prop=extracts&exintro=1&explaintext=1&titles=...&format=json` | JSON | none | CC BY-SA | **works**; REST summary returned 404 for missing title |
| data.gov.in (CSR spend, NFHS-5 district health) | `https://api.data.gov.in/resource/<id>?api-key=KEY&format=json` | JSON/CSV | **free key** (sign up at data.gov.in → My Account → API key) | Govt Open Data Licence India | **needs key** (no key: "Authorization field missing"; public sample key: 429) |
| Overpass (OSM hospitals, schools, beaches) | `https://overpass-api.de/api/interpreter` | JSON | none | fair use; public instance discourages automation | **blocked/flaky** (406/502/504 across 3 mirrors); prefer Nominatim or manual entry |
| Nager.Date holidays | `https://date.nager.at/api/v3/PublicHolidays/2027/IN` | JSON | none | — | **no India data** (204); keep holidays as manual items |
| NGO Darpan | `https://ngodarpan.gov.in/` | HTML app | — | no API | reachable (200), link only |
| MCA / CSR portal | `https://www.mca.gov.in/`, `https://www.csr.gov.in/` | HTML | — | — | **blocked** (403); link only |
| FCRA | `https://fcraonline.nic.in/` | HTML | — | — | timed out; link only |
| GuideStar/Candid, paid CRMs, SMS gateways | — | — | paid | **OUT OF SCOPE** | — |

## 7. Gap analysis vs existing code

**Exists:** kinds `volunteer` (name, phone, skills, available_weekends), `event` (type beach_cleanup/blood_camp/awareness/other, location, starts_at, hours, needed, volunteer_ids), `csr_proposal` (company, ask_amount, purpose, proposal_status); roster/assign/unassign with ownership guard and delete-protection; `/impact` (events held, volunteer-hours = hours × assigned for past events, shortfalls); CSR draft via AI with a mock template; Indian ₹ grouping; tabs Events/Volunteers/CSR.

**Missing:** anything about setting up the organisation (legal form, registrations, statutory IDs); a compliance calendar; attendance (hours count *assigned*, not *attended*); event outputs (kg waste, blood units, pre/post scores) so impact is only effort, not results; volunteer consent, minors, emergency contacts, blood group, lifecycle stage; Theory of Change/logframe/indicators; donations, receipts, funds; funder pipeline beyond one-off proposals (no stage, deadline, Schedule VII item, CSR eligibility check); governance (board, minutes, COI); safeguarding/incident and risk registers; weather go/no-go for beach events. Approvals has only `memory.create` and `upsc.revision.schedule`, so outward messages wait for M8.

## 8. Features to build

All records use `department_items` (no migrations). Add kinds to `KINDS` in `schemas.py`; computed numbers are never stored. Decimal for money/hours; dates in Asia/Kolkata via `clock`.

### P1-a Setup Navigator (legal form + registration roadmap)
- **Value:** turns "set up an NGO in 2027" into an ordered checklist with documents, authorities and costs.
- **Data:** `setup_step` {step_key, phase: "entity"|"tax"|"identity"|"funding"|"banking", authority, documents: [str], depends_on: [step_key], fee_estimate: Money|null, filed_on: date|null, reference_no, source_url}; `statutory_id` {id_type: "PAN"|"TAN"|"REG"|"12A"|"80G"|"DARPAN"|"CSR1"|"FCRA"|"GST", number, issued_on, valid_until|null}; `legal_form_choice` {scores: {trust, society, section8} per criterion, chosen}.
- **Endpoints:** `POST /setup/seed?form=trust|society|section8` (creates the canonical step list from a static table in `logic.py`, idempotent by step_key), `GET /setup/roadmap` (steps with `blocked_by`), `POST /setup/form-score`.
- **Calc:** form score = Σ weight_c × score_c,f (weights from user, 1-5 scores from a static table: credibility to CSR, setup cost, governance flexibility, change difficulty, compliance load). Step is `ready` iff all depends_on done. Progress % = done / total × 100, rounded half-up.
- **Screen:** "Setup" tab: score card, ordered steps with ready/blocked chips, statutory IDs card with expiry warnings.
- **AI:** "explain this step" via `ask_ai` using step text + source_url as data; mock shows the static description.
- **Approvals:** none (own DB).
- **Tests:** weights {credibility 3, cost 2} with section8 scores (5,2) and trust (3,4): section8 = 3·5+2·2=19, trust = 3·3+2·4=17 → section8 wins. Seeding twice gives no duplicates. Step with an undone dependency shows blocked.

### P1-b Compliance calendar
- **Value:** never miss 10BD, ITR-7, TDS, AGM, FC-4 or 12AB renewal.
- **Data:** `obligation` {code, law_ref, frequency: "monthly"|"quarterly"|"yearly"|"once"|"relative", due_rule: {month?, day?, offset_days?, anchor?: statutory_id type or "agm"}, applies_to: ["trust","society","section8","tds","fcra"], filed_on, ack_no}. Seeded from a static table with the dates in §5.
- **Endpoints:** `GET /compliance/calendar?fy=2027` → occurrences with due date, days_left, state; `POST /compliance/{id}/filed`.
- **Calc:** FY y runs 1 Apr y – 31 Mar y+1. Monthly TDS: due = 7th of following month, except March → 30 April. Quarterly TDS: Q1 31 Jul, Q2 31 Oct, Q3 31 Jan, Q4 31 May. Relative: due = anchor + offset (AOC-4 = AGM + 30 d). Provisional 12A: renewal_by = valid_until − 6 months. days_left = due − today (IST). State: overdue <0, due_soon 0-14, upcoming >14, filed.
- **Screen:** "Compliance" tab: next 5 due, month grid, filters by entity form.
- **AI:** none needed; optional "what is this filing" explanation, mock shows law_ref + link.
- **Approvals:** proposing `memory.create` reminders is optional; calendar sync waits for M8.
- **Tests:** TDS for March 2028 deduction → 30 Apr 2028; AGM 25 Sep 2027 → AOC-4 25 Oct 2027, MGT-7 24 Nov 2027; 12A valid_until 2030-03-31 → renew by 2029-09-30; today 2027-05-20 and 10BD due 2027-05-31 → 11 days, due_soon.

### P1-c Volunteer lifecycle, consent and attendance
- **Value:** safe, lawful volunteer data and true hours.
- **Data:** extend `Volunteer` (all optional, backward compatible): email, dob, guardian_name, guardian_consent_on, emergency_contact, blood_group, last_donation_on, sex: "f"|"m"|"x"|null, stage: "applied"|"onboarded"|"active"|"inactive"|"exited", consent_version, consent_on, safeguarding_trained_on. New kind `attendance` {event_id, volunteer_id, checked_in: bool, hours: Decimal|null}; guard checks both ids belong to the user (reuse `_check_volunteers`).
- **Endpoints:** `POST /events/{id}/attendance` (bulk), `GET /volunteers/metrics`.
- **Calc:** attended_hours = Σ (hours ?? event.hours) over checked_in; show rate = attended / assigned; retention (90 d) = volunteers active in both the previous and current 90-day window / volunteers active in the previous window; minor = age(dob, event date) < 18 → assignment to `blood_camp` refused (422) and other events require guardian_consent_on.
- **Screen:** volunteer form gets consent/emergency section; event card gets a check-in list; metrics card.
- **AI:** none (personal data stays out of prompts).
- **Approvals:** WhatsApp/email reminders wait for M8; now a "copy message" button.
- **Tests:** dob 2010-03-01, event 2027-02-28 → 16 → blood camp 422; 10 assigned, 8 checked in, event 3 h, one override 2 h → hours 3·7+2 = 23, show rate 80%; retention: prev window {A,B,C,D}, current {B,D,E} → 2/4 = 50%.

### P1-d Event outputs and go/no-go
- **Value:** impact as results, not just effort; safe beach events.
- **Data:** add to `Event` optional `outputs`: {waste_kg, plastic_kg, bags, km_cleaned, donors_registered, donors_deferred, units_collected, participants, pre_avg, post_avg, max_score}, `permissions`: [{authority, status, ref}], `checklist`: [str done flags]. Weather is fetched, never stored.
- **Endpoints:** `GET /events/{id}/conditions` (Open-Meteo forecast + marine for event lat/lon; Nominatim geocode cached into event data as lat/lon on save); `GET /impact` extended.
- **Calc:** kg per volunteer-hour = waste_kg / attended_hours; plastic share = plastic_kg / waste_kg; deferral rate = deferred / registered; collection rate = units / registered; normalised gain g = (post − pre)/(max − pre) (null if pre = max). Go/no-go: "no-go" if precipitation_probability_max ≥ 70 or max wave height ≥ 2.5 m; "caution" if ≥ 40 or UV ≥ 8; else "go".
- **Screen:** after-event form per type; conditions badge on upcoming events; impact card adds results.
- **AI:** after-action summary (`ask_ai` with outputs as data); mock builds a sentence from numbers.
- **Approvals:** impact social post → future `social.post` action (M8); now draft only.
- **Tests:** 120 kg, 23 h → 5.22 kg/h; 60 registered, 9 deferred → 15%; pre 4, post 8, max 10 → g = 0.67; precip 75 → no-go; fake `httpx.MockTransport` for Open-Meteo, outage → "conditions unavailable".

### P1-e Theory of Change and logframe
- **Value:** the backbone of every proposal and report.
- **Data:** `programme` {name, schedule_vii_item, sdgs: [int], problem, long_term_goal, assumptions: [str]}; `indicator` {programme_id, level: "goal"|"outcome"|"output", statement, unit, baseline: Decimal, target: Decimal, target_date, means_of_verification, source: "manual"|"event_outputs", source_field?}; `indicator_reading` {indicator_id, value, on}.
- **Endpoints:** `GET /programmes/{id}/logframe`, `POST /programmes/{id}/toc-draft` (`ask_ai_json` returns a draft list of outcomes/indicators for the owner to accept).
- **Calc:** progress % = (actual − baseline)/(target − baseline) × 100, clamped 0-100 for display, raw kept; actual = latest reading, or for `event_outputs` the sum of that output field over past events of the programme's type. RAG: green ≥ expected pace, where expected = elapsed_days/total_days × 100; amber ≥ 0.75×expected; else red.
- **AI:** draft ToC; mock returns a fixed example for the chosen event type, labelled "example".
- **Tests:** baseline 0, target 2,000 kg, actual 500 → 25%; halfway through year → expected 50, 25 < 37.5 → red; target = baseline → 422 at creation.

### P2
- **Donations & funds register:** kinds `donation` {receipt_no (auto FY sequence `2027-28/0001`), donor_name, donor_pan, mode, amount, fund: general|corpus|restricted, restricted_purpose, eligible_80g}, `expense` {fund, amount, category: programme|admin, voucher}. Calcs: fund balance = Σ receipts − Σ expenses; flag cash > ₹2,000 as not 80G-eligible; application % = programme+admin spend / income (warn < 85%); admin share. CSV export shaped like Form 10BD columns. Test: ₹1,500 cash eligible, ₹2,500 cash not; income ₹4,00,000, spent ₹3,20,000 → 80%, warn.
- **Funder pipeline + CSR eligibility:** extend `csr_proposal` with stage (identify→qualify→cultivate→ask→steward), deadline, schedule_vii_item, programme_id; check: CSR-ready iff 12A and 80G statutory_ids valid, CSR1 present and first registration date ≤ today − 3 years. Proposal draft pulls logframe and outputs.
- **Governance:** `board_member`, `meeting` {type, date, quorum_required, present, resolutions}, `coi_declaration`; quorum met iff present ≥ quorum_required; flags missing quarterly meeting.
- **Blood-camp helper:** donor eligibility from volunteer data (next eligible = last_donation_on + 90/120 d); link and same-day Vizag stock summary from eRaktKosh (cached once per day, parse defensively).

### P3
- Annual report generator (AI from indicators, mock template); risk and safeguarding registers with score = likelihood × impact; data.gov.in NFHS-5 district indicators and CSR spend in Visakhapatnam (needs the owner's free key); evidence lookups via existing research pipeline (OpenAlex) for programme design; cross-department link to the venture evaluator (NGO as one of the owner's ventures).

## 9. Risks

- **Legal/tax:** rules change (Income-tax Act 2025, DPDP Rules phasing, FCRA amendments). Every rule is stored with `law_ref` and `source_url` and shown with "verify with a CA/official portal". The app never tells the owner a filing is complete; it records what the owner says.
- **Financial:** receipts and 80G statements are drafts, not legal certificates; cost figures are estimates.
- **Privacy:** volunteer DOB, phone, blood group and minors' data are personal data under DPDP; keep them out of AI prompts, export only on request, allow deletion, record consent version. No photos of minors stored.
- **Health:** blood eligibility and PCOD content are informational; a licensed blood centre and doctor decide.
- **Data accuracy:** eRaktKosh is undocumented and may change; Open-Meteo marine sea level is not a tide table; Overpass is unreliable; AI drafts must never invent registrations or numbers (keep the existing placeholder rule).
- **Safety:** go/no-go is advisory; the event lead decides on the beach.

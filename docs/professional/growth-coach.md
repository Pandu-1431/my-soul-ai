# Growth Coach, Learning Scientist and Tech & Geopolitics Analyst

Departments: `languages`, `progress`, `daily_life`, `global_intelligence`.
Owner context: single user in Visakhapatnam, preparing for UPSC CSE 2027 (Sociology optional), works at F9 Tech, plans an NGO in 2027, studies investing and makes posters and videos. Everything here costs nothing. Sources were checked on 2026-11-20.

## 1. The professionals and what "good" looks like

| Role | Who | Good looks like |
|---|---|---|
| Performance / growth coach | An executive coach who works on habits, time, energy, reviews and goals (OKR / 12-Week-Year style) | The client has 3 to 5 clear outcomes each quarter. Each week has a written plan and an honest review. Most deep-work hours are protected. The coach can tell from data whether an outcome is on track. |
| Learning scientist / language coach | Applies retrieval practice, spacing, interleaving and deliberate practice. Coaches English and Hindi for exams, interviews and public speaking | Card retention is 85 to 90%. Practice sits just past current ability and gets quick feedback. Answer-writing and speaking are measured (words, time, filler words, errors), not guessed. |
| Technology & geopolitics analyst | Keeps a tech radar and country watchlists, scans the horizon, writes weekly briefings and makes calibrated forecasts | Every claim is cited. Each briefing opens with BLUF ("bottom line up front") and uses the standard estimative-probability words. Radar items are reviewed at least every 90 days. Forecasts are scored with the Brier score. |

## 2. How they work

**Daily**
- Coach: plan the day the evening before or first thing in the morning. Time-block the calendar: one or two 90-minute deep blocks in the morning (UPSC GS / optional), shallow work grouped together, a fixed shutdown time. Pick the "Big 1" task. Check in habits. A 2-minute end-of-day note covers what was done, energy level (1 to 5) and one lesson.
- Learning: 15 to 25 minutes of due flashcards, one answer written to a time limit (UPSC: 150 or 250 words in 7 or 11 minutes), 10 minutes of speaking (shadowing or a 2-minute talk) and a word log from reading the newspaper.
- Analyst: a 20-minute scan of PIB, The Hindu International, BBC World, Hacker News and arXiv. Mark the 3 to 5 signals that matter and note one "so what" for India or UPSC.

**Weekly (Sunday evening, 45 to 60 minutes)**
- Coach: a GTD-style weekly review. Clear inboxes, review last week's numbers (tasks done, habit rate, study minutes, deep-work hours, card retention), move OKR key results forward, choose next week's Big 3 and block them on the calendar.
- Learning: one full timed essay or mock answer set, re-practise last week's error log, and a speaking recording that is scored.
- Analyst: a one-page weekly brief (BLUF, the 3 to 5 developments that matter, indicators to watch, India angle). Update the radar where evidence changed something. Resolve forecasts whose date has passed.

**Monthly**
- Review habits: keep, change or drop. Run a time audit (planned vs actual hours by category). Do a self-assessment of communication skills. Write a horizon-scanning note: one emerging technology and one geopolitical trend in depth.

**Quarterly / yearly**
- Score the quarter's OKRs (0.0 to 1.0) and write a retrospective. Set the next quarter's OKRs. Rate the 8 life areas on a "wheel of life" (1 to 10) and redesign the radar rings.
- Yearly: life vision, then annual themes, then four quarters. Key dates for the owner: the UPSC CSE 2027 notification and Prelims date (from the UPSC exam calendar), the NGO registration in 2027, and the start of the Indian financial year (1 April) for venture budgets.

## 3. Artifacts and their key fields

| Artifact | Key fields |
|---|---|
| Objective (OKR) | title, quarter (`2026-Q4`), why, area (upsc/f9/ngo/health/language/money/creative), status |
| Key result | objective_id, metric, baseline, target, current, direction (up/down), weight, confidence (1 to 10), log[] |
| Weekly review | week_start, wins[], misses[], lessons[], big3_next[], energy_avg, numbers{} (snapshot), mood |
| Quarterly review | quarter, okr_scores{}, wheel{area: 1 to 10}, keep/stop/start lists |
| Time block | date, start, end, category, task_id, planned_min, actual_min, done |
| Energy log | date, sleep_h, sleep_quality 1 to 5, energy_am, energy_pm, moderate_min, vigorous_min, steps |
| Habit | (exists) target_per_week, checkins[] |
| Deliberate-practice session | skill, sub_skill, goal, minutes, difficulty 1 to 5, feedback_source, errors[], rating |
| Flashcard | (exists) language, front, back, ease, interval_days, repetitions, due, plus a new history[] |
| Vocabulary entry | word, language, meaning, example, source_url, pos, register (formal/informal), card_id |
| Speaking drill | language, prompt, seconds, words, fillers, wpm, self_scores{clarity, structure, delivery} |
| Writing drill | language, prompt, kind (essay/gs/sociology/paper_a/paper_b), limit_words, words, minutes, errors[] |
| Radar blip | quadrant, ring, horizon, rationale, evidence[], last_reviewed, moved |
| Signal | url, source, title, captured_at, score, topic_id, so_what |
| Forecast | question, probability, resolve_by, outcome, resolved_at, rationale |
| Watchlist / topic | (exists) keywords[], feeds[], last_scanned_at |
| Brief | (exists) topic_id, sources[], ai_generated, matched_headlines |

## 4. Frameworks and methods

- **OKRs (Doerr / Google).** Objectives are qualitative; each has 2 to 5 measurable key results scored 0.0 to 1.0, where 0.6 to 0.7 is a good score for a stretch goal. Use for quarterly outcomes.
- **12-Week Year.** Treat a quarter as a "year" with weekly execution scores (share of planned tactics done, aim for 85% or more). Use for the weekly scorecard.
- **GTD weekly review (Allen).** Get clear, get current, get creative. Use every Sunday.
- **Time-blocking / deep work (Newport).** Give every minute a job and protect deep blocks. Use for daily planning.
- **Eisenhower matrix.** Sort tasks by urgent and important when choosing the Big 1 or Big 3.
- **Atomic Habits (Clear).** Implementation intentions ("At [time] in [place] I will…"), habit stacking, never miss twice. Use when designing habits.
- **Energy management (Loehr & Schwartz).** Work in 90-minute cycles and recover between them. Use when placing blocks by energy peak.
- **Deliberate practice (Ericsson).** A specific sub-skill, at the edge of ability, with immediate feedback, repeated. Use for answer-writing, speaking and Hindi.
- **Retrieval practice and the spacing effect (SM-2, already built; FSRS later).** Use for facts, vocabulary and UPSC static content.
- **Interleaving.** Mix subjects within a review session (GS2 and Sociology together) so the brain must work out which method applies.
- **Feynman technique.** Explain the idea in plain words and find the gaps. Use for Sociology thinkers.
- **CEFR "can-do" descriptors (A1 to C2).** Use for English and Hindi self-assessment each month.
- **PREP / STAR answer structures.** Point, Reason, Example, Point for speaking; Situation, Task, Action, Result for the UPSC interview and job interviews.
- **ThoughtWorks Technology Radar.** Four quadrants (Techniques, Tools, Platforms, Languages & Frameworks) and four rings (Adopt, Trial, Assess, Hold). Use for the tech radar.
- **Three Horizons (H1 now, H2 emerging, H3 future) and STEEP/PESTLE.** Use for horizon scanning.
- **BLUF + ICD 203 analytic standards.** Briefings lead with the conclusion, state confidence and use set probability words: almost no chance (1–5%), very unlikely (5–20%), unlikely (20–45%), roughly even (45–55%), likely (55–80%), very likely (80–95%), almost certain (95–99%).
- **Analysis of Competing Hypotheses (Heuer).** For contested questions, weigh the evidence against each hypothesis.
- **Brier score (Tetlock, Superforecasting).** `BS = mean((p - o)^2)` where p is the stated probability and o is 1 if it happened, 0 if not. Lower is better; 0.25 is what always answering 50% scores.

## 5. India-specific rules and dates

- **UPSC CSE structure** (rules at https://upsc.gov.in/examinations/active-exams; calendar at https://upsc.gov.in/examinations/exam-calendar). Mains has Paper A (an Indian language from the Eighth Schedule) and Paper B (English), 300 marks each. These are qualifying papers (25% each). Their scores are not counted, but failing either one means the other papers are not marked. The Essay paper is 250 marks, the merit total is 1750 (Mains) + 275 (Personality Test) = 2025. The communication features must therefore train Paper A, Paper B, the Essay and the interview. Take the 2027 dates only from the official calendar, never from AI.
- **DPDP Act 2023 and DPDP Rules 2025** (https://www.meity.gov.in/data-protection-framework). Personal health or energy logs and speech recordings are personal data. Keep them in our own database, never send them outside without approval, and allow erasure (deleting a department item already erases it).
- **CERT-In Directions 28 April 2022** (https://www.cert-in.org.in). Relevant to the F9 Tech angle of the radar's security watch: incidents must be reported within 6 hours. This is shown as information only.
- **Dietary and activity guidelines.** ICMR-NIN Dietary Guidelines for Indians 2024 (https://www.nin.res.in/dietaryguidelines/) and the WHO physical-activity guideline of 150 to 300 minutes of moderate activity a week (https://www.who.int/publications/i/item/9789240015128). These are used as reference bands only, not medical advice.
- **Official sources for briefings:** PIB (pib.gov.in) and MEA (mea.gov.in). The MEA has no working RSS feed (see section 6), so MEA items are linked by hand.

## 6. Free data sources (checked with curl on 2026-11-20)

| Source | Endpoint | Format | Key | Limits / terms | Result |
|---|---|---|---|---|---|
| Hacker News API | `https://hacker-news.firebaseio.com/v0/topstories.json`, `/v0/item/{id}.json` | JSON | No | No published limit; be polite (fewer than 1 request/s) | **Works** (200) |
| HN Algolia search | `https://hn.algolia.com/api/v1/search?query=llm&tags=story&hitsPerPage=20` | JSON | No | 10,000 requests/hour per IP | **Works** (200) |
| arXiv RSS | `https://rss.arxiv.org/rss/cs.AI` (also `cs.CY`, `cs.RO`, `cs.CL`) | RSS 2.0 | No | Updated daily; metadata CC0 | **Works**. cs.AI is 875 KB with 400 items, close to the 1 MB cap in `feeds.py`; cs.CY is 53 KB |
| arXiv API | `http://export.arxiv.org/api/query?search_query=cat:cs.CY&max_results=10` | Atom | No | 1 request every 3 s | **Works** over http (200). The https host returned **429** on a burst, so space calls out and reuse the HTTPS rule only if a redirect allows it |
| Hugging Face daily papers | `https://huggingface.co/api/daily_papers?limit=20` | JSON | No | Undocumented public API, may change | **Works** (200) |
| GitHub search | `https://api.github.com/search/repositories?q=created:>2026-11-01+topic:llm&sort=stars&per_page=10` | JSON | No (optional token) | 60 requests/hour core, 10/min search unauthenticated | **Works** (200, limit header 60) |
| Lobsters | `https://lobste.rs/hottest.json` | JSON | No | Small site, at most 1 call/hour | **Works** |
| dev.to | `https://dev.to/api/articles?top=7&per_page=20` | JSON | No | Public API | **Works** |
| TechCrunch RSS | `https://techcrunch.com/feed/` | RSS | No | Headline and link only, personal use | **Works** |
| MIT Technology Review RSS | `https://www.technologyreview.com/feed/` | RSS | No | Same as above | **Works** (95 KB) |
| The Hindu International | `https://www.thehindu.com/news/international/feeder/default.rss` | RSS | No | Same as above | **Works** |
| PIB English (exists) | `https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3&reg=3` | RSS | No | Government of India content | **Works** (20 items) |
| BBC World (exists) | `https://feeds.bbci.co.uk/news/world/rss.xml` | RSS | No | Personal use | Already in use |
| Free Dictionary API | `https://api.dictionaryapi.dev/api/v2/entries/en/{word}` | JSON | No | Free; data from Wiktionary (CC BY-SA) | **Works** (meaning, phonetics, audio) |
| Datamuse | `https://api.datamuse.com/words?ml=resilient&max=10` | JSON | No | 100,000 requests/day | **Works** (synonyms, related words) |
| Wiktionary REST (Hindi) | `https://en.wiktionary.org/api/rest_v1/page/definition/{word}` | JSON | No | CC BY-SA 4.0; send a User-Agent | **Works** for संकल्प (meanings under the `hi` key) |
| Tatoeba | `https://tatoeba.org/en/api_v0/search?from=eng&to=hin&query={w}&limit=5` | JSON | No | CC BY 2.0 FR | **Works** (English–Hindi example sentences) |
| Wikipedia summary | `https://en.wikipedia.org/api/rest_v1/page/summary/{title}` | JSON | No | CC BY-SA; send a User-Agent | **Works** |
| Wikidata search / SPARQL | `https://www.wikidata.org/w/api.php?action=wbsearchentities&search=…&format=json`, `https://query.wikidata.org/sparql?format=json&query=…` | JSON | No | CC0; 60 s query timeout | **Works** (both) |
| OpenAlex (exists) | `https://api.openalex.org/works?search=…` | JSON | Optional | Without a key, a shared daily budget per IP; a **free key** gives its own budget | **Works**, with a notice recommending the free key |
| Crossref | `https://api.crossref.org/works?query=…&rows=5&mailto=…` | JSON | No | Polite pool with `mailto` | **Works** |
| World Bank indicators | `https://api.worldbank.org/v2/country/IND/indicator/GB.XPD.RSDV.GD.ZS?format=json` | JSON | No | CC BY 4.0 | **Works** (India R&D % of GDP) |
| Our World in Data | `https://ourworldindata.org/grapher/{slug}.csv` | CSV | No | CC BY | **Works** (filter the rows in our code) |
| Open-Meteo forecast | `https://api.open-meteo.com/v1/forecast?latitude=17.69&longitude=83.22&daily=sunrise,sunset,uv_index_max&timezone=Asia/Kolkata` | JSON | No | Fewer than 10,000/day, non-commercial, CC BY 4.0 | **Works** (Vizag) |
| Open-Meteo air quality | `https://air-quality-api.open-meteo.com/v1/air-quality?latitude=17.69&longitude=83.22&current=pm2_5,us_aqi` | JSON | No | Same as above | **Works** |
| CISA KEV | `https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json` | JSON | No | US public domain | **Works**, but it is **1.86 MB**, above the 1 MB cap, so it needs its own cap of 3 MB or should be P3 |
| NVD CVE 2.0 | `https://services.nvd.nist.gov/rest/json/cves/2.0?resultsPerPage=20` | JSON | Optional | 5 requests per 30 s without a key | **Works** |
| GDELT DOC 2.0 | `https://api.gdeltproject.org/api/v2/doc/doc?query=…&mode=artlist&format=json` | JSON | No | 1 request every 5 s | **Blocked (429)** on both tries; leave out of P1 |
| Google News RSS | `https://news.google.com/rss/search?q=…&hl=en-IN&gl=IN&ceid=IN:en` | RSS | No | Terms do not clearly allow automated use | Works, but **not used** |
| ReliefWeb v2 | `https://api.reliefweb.int/v2/reports?appname=…` | JSON | Approved appname | Free, but an appname request is required | **Needs sign-up** (403; v1 gone with 410) |
| Reddit JSON | `https://www.reddit.com/r/…/top.json` | JSON | OAuth | | **Blocked** (403) |
| MEA RSS | `https://www.mea.gov.in/rss/press-releases.xml` | | | | **Not available** (returns the HTML app shell) |
| Quotable | `https://api.quotable.io/random` | | | | **Dead** (no connection) |
| Paid: Gartner, CB Insights, Oxford Analytica, Stratfor, Grammarly, ELSA | | | | | **OUT OF SCOPE** |

All new feeds go through `app/depts/newspaper/feeds.py`'s safe downloader (HTTPS only, size cap, DOCTYPE refusal). JSON sources need a sister `fetch_json(key)` in the same style, with `http_client()` replaceable in tests.

## 7. Gap analysis

**What already exists**
- `languages`: `flashcard` (SM-2, `/review`, `/flashcards/{id}/grade`) and `practice` (`/correct`, AI grammar correction with a mock notice). English and Hindi.
- `progress`: `goal` (target, unit, deadline), `checkin`, `study_log`; `/goals/summary` (percent, required_per_day, on_track), `/study/weekly` (also reads UPSC practice).
- `daily_life`: `task` (priority, tags, due_at), `habit` (streaks, weekly target), `reminder`; `/today`, `/plan-day` (AI order with a deterministic fallback).
- `global_intelligence`: `topic` (keywords against the `bbc_world` and `arxiv_ai` feeds), `brief` (cited [S1]; a headline list when the AI is off); `/topics/{id}/scan`.

**What is missing**
- `progress`: no OKR structure (objective, key results, weights, baseline, direction), no weekly or quarterly review, no wheel of life, no deliberate-practice log.
- `daily_life`: no time blocks, time audit, energy/sleep/activity log or shutdown ritual.
- `languages`: no dictionary lookup or vocabulary capture, no review history (so retention cannot be measured), no speaking or writing drills tied to the UPSC papers, no CEFR self-assessment.
- `global_intelligence`: only 2 feeds. No HN, GitHub, Hugging Face, PIB, The Hindu International or tech-press sources. No radar rings or quadrants, no signal register, no forecasts or Brier score, no weekly BLUF brief.

## 8. Features to build

The approvals actions that exist today are `memory.create` and `upsc.revision.schedule`. Calendar and email actions arrive in M8. Everything else below writes only to our own database, so it needs no approval.

### P1-1 OKRs and weekly scorecard (`progress`)
- **Value:** see each quarter's outcomes and know every Sunday whether they are on track.
- **Data:** `objective` {quarter: "YYYY-Qn", area, why}; `key_result` {objective_id, metric, baseline, target, current, direction: up/down, weight 1–5, confidence 1–10}; `weekly_review` {week_start, wins[], misses[], lessons[], big3_next[≤3], energy_avg, numbers{}, execution_pct}.
- **Endpoints:** `POST /krs/{id}/update` {current, note} appends to the log. `GET /okrs/summary?quarter=`. `GET /reviews/weekly/draft` returns the numbers plus prompts. `POST /reviews/weekly` saves the review.
- **Formulas:**
  - KR score `s = clamp((current − baseline)/(target − baseline), 0, 1)`. This works for "down" KRs because both the top and bottom of the fraction are negative.
  - Objective score `= Σ(w·s)/Σw`.
  - Quarter elapsed `e = (today − q_start + 1)/(q_end − q_start + 1)`.
  - Status: `on_track` if s ≥ e − 0.10, `at_risk` if s ≥ e − 0.25, else `off_track`.
  - Habit rate `= Σ min(this_week, target)/Σ target`.
  - Execution % `= tasks done this week (tagged `big3` or due in the week)/tasks planned`.
- **Worked examples:**
  - Q4 is 1 Oct to 31 Dec, 92 days. On 20 Nov, e = 51/92 = 0.554.
  - KR "40 timed answers": baseline 0, current 14, so s = 0.35. Since 0.35 < 0.454 and ≥ 0.304, the status is **at_risk**.
  - KR "fillers per 100 words down": 8 to 3, current 5, so s = (5−8)/(3−8) = 0.6.
  - Objective with weights 1, 1, 2 and scores 0.35, 0.6, 1.0: (0.35 + 0.6 + 2.0)/4 = **0.7375**.
- **AI:** the draft review turns the numbers into 3 reflection questions and a suggested Big 3. Mock fallback: fixed questions ("What moved a KR? What blocked you? What will you stop?") and the Big 3 from the KRs with the lowest s/e ratio.
- **Approvals:** "save this lesson to memory" goes through `memory.create`.
- **Screens:** quarter header (score dial, days left), KR rows (bar, status chip, confidence), "Sunday review" wizard, and review history.
- **Tests:** the examples above; target equal to baseline gives a 422; a key_result pointing at another user's objective gives a 422 (same guard as check-ins); a quarter string like "2026-Q5" gives a 422; quarter boundaries for Q1 and in leap years.

### P1-2 Time-blocking and time audit (`daily_life`)
- **Value:** the day is planned in protected blocks, and the gap between plan and reality becomes visible.
- **Data:** `time_block` {date, start "HH:MM", end, category: deep/study/shallow/health/admin/break/creative, task_id?, actual_min?, done}; `energy_log` {date, sleep_h, sleep_quality 1–5, energy_am 1–5, energy_pm 1–5, moderate_min, vigorous_min, steps?}.
- **Endpoints:** `GET /blocks?date=`, `POST /blocks/suggest` (a draft, not saved), `GET /time-audit?week_start=`, `GET /energy/weekly`.
- **Rules and formulas:**
  - Blocks must not overlap: a 422 if `start < other.end and end > other.start` on the same date.
  - planned_min `= end − start`.
  - Adherence `= Σ min(actual, planned)/Σ planned`.
  - Deep ratio `= (deep + study)/total planned`.
  - Activity minutes `= moderate + 2·vigorous`, and the WHO target is met if the total is 150 or more.
  - Sleep debt `= max(0, 7.5·n − Σ sleep_h)` over n logged days.
- **Worked examples:**
  - Planned 90 deep, 60 study, 30 admin; actual 75, 60, 45. Adherence = (75 + 60 + 30)/180 = **91.7%**, deep ratio = 150/180 = **83.3%**.
  - Moderate 100, vigorous 30: 160, so the target is **met**.
  - Sleep of 6.5, 7, 8, 6, 7.5, 7 and 6 hours: 48 hours against 52.5, so the debt is **4.5 h**.
- **Suggest:**
  - Deterministic: fill the free time from `day_start` to `day_end` (defaults 06:00 to 22:00). Put high-priority due tasks into deep blocks before 12:00 (90 minutes each), others into 30-minute shallow blocks after 14:00, and add a 15-minute break after each deep block.
  - The AI only re-orders tasks within that slot grid. The output is checked: every id appears once and nothing overlaps, otherwise the deterministic result is used.
- **Approvals:** pushing blocks to Google Calendar waits for the M8 calendar action (`propose_action`). It is shown disabled until then.
- **Screens:** a day timeline (phone: a vertical list), an "actual" input on each block, a weekly audit bar per category, and a sleep/activity strip.
- **Tests:** overlaps and touching edges (10:00–11:00 next to 11:00–12:00 is allowed), end before start gives a 422, a block crossing midnight is rejected, and the examples above.

### P1-3 Vocabulary capture, retention and drills (`languages`)
- **Value:** words from the day's reading become cards in one tap, and speaking and writing improve with measurement.
- **Data:**
  - Extend `Flashcard` with `history: list[{d: date, q: 0–5}]`, at most 400 entries, default empty (so it stays backward compatible).
  - New `vocab` {word, language, meaning, example, pos, source: dictionaryapi/wiktionary/manual, source_url, card_id}.
  - New `speaking_drill` {language, prompt, seconds, words, fillers, self_clarity 1–5, self_structure 1–5}.
  - New `writing_drill` {language, kind: essay/gs/sociology/paper_a/paper_b, prompt, limit_words, words, minutes, errors[]}.
- **Endpoints:**
  - `GET /lookup?word=&language=`: English uses dictionaryapi.dev with Datamuse synonyms; Hindi uses Wiktionary with a Tatoeba example. Network only, nothing is saved.
  - `POST /vocab` creates a vocab entry and its flashcard together.
  - `GET /stats` returns retention and due forecasts.
  - `POST /drills/prompt` returns an AI prompt for an essay, a Paper A/B passage or an interview question.
- **Formulas:**
  - Retention (30 days) `= reviews with q ≥ 3/all reviews`; aim for 85–90%.
  - Due over the next 7 days is counted from `due`.
  - WPM `= words/(seconds/60)`; fillers per 100 words `= fillers/words·100`.
  - Writing pace `= words/minutes`; it must be at least 21 words per minute to fit 150 words in 7 minutes.
- **Worked examples:** 42 of 50 reviews correct gives **84%**. 312 words in 150 s gives **124.8 WPM**, and 9 fillers gives **2.88 per 100**. 230 words in 11 minutes gives **20.9 wpm**, below 22.7 (250 words in 11 minutes), so it is flagged as "slow".
- **AI:** the existing `/correct` feedback plus essay-structure feedback (intro / body / conclusion, multiple dimensions). Mock: word count, pace and a fixed checklist.
- **Approvals:** none (only our own database).
- **Screens:** a lookup box, then a "Save as card" button; a stats tile row (due today, retention, streak); a drill timer.
- **Tests:** simulated lookup responses (found, 404, oversized); grading appends to history and caps it at 400; retention with zero reviews returns `null`; a Hindi Unicode round trip.

### P1-4 Tech radar, signals and weekly brief (`global_intelligence`)
- **Value:** one place that turns technology and geopolitics news into a reviewed radar and a weekly BLUF brief with an India/UPSC angle.
- **Data:**
  - Extend `RadarFeed` with `pib`, `the_hindu_intl`, `techcrunch`, `mit_tr`, `arxiv_cy`.
  - New JSON sources: `hn` (Algolia search by keyword), `gh` (GitHub search) and `hf_papers`.
  - New kinds:
    - `blip` {quadrant: techniques/tools/platforms/languages, or for geopolitics: region/theme; ring: adopt/trial/assess/hold; horizon: H1/H2/H3; rationale; evidence[url]; last_reviewed; moved: in/out/none}
    - `signal` {topic_id, url, source, captured_at, score, so_what}
    - `forecast` {question, probability 0.01–0.99, resolve_by, outcome: null/0/1, resolved_at}
- **Endpoints:** `POST /topics/{id}/signals` (pull, score, top 20), `POST /signals/{id}/promote` (attach to a blip), `GET /radar`, `POST /briefs/weekly`, `POST /forecasts/{id}/resolve`, `GET /forecasts/calibration`.
- **Formulas:**
  - HN signal score `= (log10(1+points) + 0.5·log10(1+comments))·0.5^(age_h/24)`.
  - A blip is stale if `today − last_reviewed > 90` days.
  - Brier score `= mean((p − o)²)`.
  - Calibration: forecasts are grouped into 10% bins, and each bin shows how often the event actually happened.
- **Worked examples:**
  - 250 points, 120 comments, 12 hours old: (2.3997 + 1.0414)·0.7071 = **2.433**.
  - Forecasts 0.8 (happened), 0.3 (did not), 0.6 (did not): (0.04 + 0.09 + 0.36)/3 = **0.163**.
- **AI:** the weekly brief in this format: BLUF, then 3 to 5 key developments [S#], "so what for India/UPSC", and indicators to watch. It must use ICD 203 words for likelihood. Mock: the existing `fallback_brief` list grouped by topic.
- **Approvals:** "Add to UPSC revision" uses `upsc.revision.schedule`, and "Save insight" uses `memory.create`.
- **Screens:** a radar (4 quadrant cards on a phone, a circular plot on desktop), a signal inbox (promote or dismiss), the brief, and a forecast ledger with the Brier score.
- **Tests:**
  - Simulated HN, GitHub and HF JSON responses, including oversized and malformed ones.
  - The score example above.
  - A probability of 0 or 1 gives a 422.
  - Resolving a forecast twice gives a 409.
  - A blip with last_reviewed 91 days ago shows as stale; 90 days ago does not.

### P2
- **Quarterly review and wheel of life** (`progress`). `quarterly_review` {quarter, okr_scores, wheel{8 areas 1–10}, keep[], stop[], start[]}. The lowest two areas are suggested as the next quarter's objectives. Balance gap `= max − min`.
- **Deliberate-practice log** (`progress`). `practice_session` {skill, sub_skill, minutes, difficulty, feedback_source, errors[], rating}. An error that repeats 3 or more times in 14 days becomes a "focus drill". Weekly minutes are counted per skill.
- **Morning brief strip** (`daily_life`). Sunrise and sunset, UV index and AQI from Open-Meteo for Vizag. It shows "outdoor workout OK" if `us_aqi ≤ 100` and the time is before 09:00 or `uv < 6`.
- **UPSC interview / personality practice** (`languages`). AI questions from owner-written DAF notes, with STAR scoring. Mock: a fixed question bank.
- **India and country watch** (`global_intelligence`). World Bank and OWID indicators (R&D % of GDP, internet use) shown next to entity cards from Wikidata and Wikipedia.

### P3
- FSRS scheduler as an option alongside SM-2. A security watch from CISA KEV (needs a 3 MB cap) and NVD for F9 Tech's stack. GitHub trending by topic with an optional token. Forecast calibration charts. GDELT, only with 5 s spacing and caching. A CEFR self-assessment form with a monthly trend.

## 9. Risks

- **Health:** the energy, sleep and activity numbers come from WHO and ICMR-NIN bands and are **not medical advice**. The screen says so. No diagnosis wording is used.
- **Accuracy:** AI briefs may be wrong. Every claim needs [S#], and items without sources are labelled. The radar ring is the owner's judgement, not a fact. UPSC dates come only from upsc.gov.in. Dictionary data from Wiktionary may be incomplete for Hindi, so the source is shown.
- **Licences:** CC BY-SA content (Wiktionary, Wikipedia) needs attribution on screen. News RSS is stored as headline, link and short snippet only, never full text. Google News and Reddit are not used.
- **Privacy (DPDP 2023):** speech or writing drills and health logs stay in our database. They are sent to Gemini only when the owner runs an AI action, and the screen shows "sent to AI". No audio is uploaded in P1; only numbers are entered.
- **Rate limits:** arXiv 1 request every 3 s, GitHub 60 requests per hour, GDELT 1 request every 5 s. Calls are cached per scan, and a source error never fails the whole scan (it appears in `errors[]`, as today).
- **Feed size:** arXiv cs.AI is about 875 KB, close to the 1 MB cap. Prefer cs.CY/cs.CL, or switch to the arXiv API with `max_results`.
- **Investing or geopolitical briefs are not financial or legal advice.** Venture and market items in the radar are for learning only.

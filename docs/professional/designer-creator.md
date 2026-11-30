# Designer / Content Creator — professional spec for the `creative` department

Status: research spec for M9b. Builds on `apps/api/app/depts/creative/` and `apps/web/src/app/(app)/d/creative/`. All sources verified with `curl` on 2026-11-20. Nothing here is paid.

## 1. The professional(s)

The owner needs one person doing three jobs, for three brands: **F9 Tech** (business), **the NGO** (from 2027) and **the personal brand** (UPSC journey, investing, posters and videos).

- **Brand / graphic designer.** Looks after the brand kit and makes posters, social cards, certificates and slides.
- **Content strategist / social media manager.** Decides what goes out, where, when and why. Runs the content calendar, content pillars and the monthly report.
- **Short-video creator.** Writes the hook, script and storyboard. Plans B-roll and adds captions to 15–60 s vertical videos.

What "good" looks like:
- Every piece starts from a **brief** with one objective and one key message.
- Every piece uses the brand kit: the same colours, type and voice on every post.
- The work clears the **accessibility bar**: text contrast ≥ 4.5:1, alt text on every image, captions on every video.
- Every outside asset has a **recorded licence**.
- Posting is steady (planned cadence met at least 80% of weeks) and the content-pillar mix is balanced.
- Each month ends with a short review of the numbers that changes next month's plan.
- AI-generated images are labelled, and no child's face is published without consent.

## 2. How they work

**Daily (30–60 min)**
- Check the calendar for today and tomorrow. Anything due in ≤ 48 h without an approved design is a red flag.
- Write or finish one piece: brief, then copy, then layout, then a self-check (contrast, spelling, logo, CTA, alt text).
- Post manually and log the post URL. Two days later, enter reach, likes, comments, shares and saves.
- Save ideas to an inbox: a headline you liked, a trend, a quote from study notes.

**Weekly (Monday, 45 min)**
- Plan the next 7–14 days. Fill the slots for each channel against its cadence target, for example Instagram 3/week, LinkedIn 2/week, YouTube Shorts 1/week.
- Check the content-pillar mix against the targets.
- Batch work: write 3–5 captions in one sitting and design from templates, not from scratch.
- Clean up the asset library: tag new images and confirm each licence.

**Monthly (first working day)**
- Report: posts published, average engagement rate, top 3 and bottom 3 posts, and pillar mix against target.
- Make one decision: what to do more of and what to stop.
- Plan the "tentpoles": observance days and festivals in the next 6 weeks (India list, section 5).
- Retire stale templates. Update the brand kit if anything drifted.

**Quarterly / yearly**
- Quarterly: brand audit. Lay the last 12 posts side by side and check them for consistency.
- Yearly: pull in the DoPT holiday list (usually published in mid-year for the following year) and the observance days. Renew the template set.
- NGO from 2027: annual report design, donor certificates and volunteer certificates in bulk.

**Recurring decisions:**
- Which channel and format suit this message.
- Whether to use a stock photo, own photo or illustration.
- Whether to use AI imagery. This is a licence, labelling and authenticity question.
- Whether the piece is ready to post or needs a second look.

## 3. Artifacts they keep

| Artifact | Key fields |
|---|---|
| **Brand kit** (one per brand) | `brand` (f9tech / ngo / personal / other), `palette[] {name, hex, role: primary/secondary/accent/text/background}`, `fonts {heading, body, indic}`, `type_scale_ratio`, `voice {adjectives[3], do[], dont[]}`, `tagline`, `logo_svg` (≤ 50 KB inline SVG text), `handles {instagram, linkedin, x, youtube}`, `pillars[] {name, target_share}` |
| **Creative brief** | `brand`, `objective` (awareness / engagement / signups / donations / event attendance), `audience`, `key_message` (≤ 140 chars), `proof_points[]`, `mandatories[]` (logo, date, venue, 80G line…), `channels[]`, `deliverables[] {format, size}`, `cta`, `success_metric`, `deadline` (→ `due_at`) |
| **Content calendar entry** | `brand`, `channel`, `pillar`, `publish_at` (→ `due_at`), `stage` (idea / brief / draft / design / review / scheduled / published), `brief_id`, `draft_id`, `design_id`, `caption`, `hashtags[]`, `alt_text`, `ai_generated`, `post_url`, `metrics {reach, impressions, likes, comments, shares, saves, clicks}` |
| **Design** (poster, card, certificate, slide, thumbnail) | `template`, `size {w,h,preset}`, `brand`, `fields {headline, subhead, body, date, venue, cta, footer}`, `image_asset_id`, `color_overrides`, `checks` (last check result) |
| **Storyboard / script** | `brand`, `aspect` (9:16 / 1:1 / 16:9), `duration_s`, `hook`, `scenes[] {n, seconds, visual, on_screen_text, voiceover, asset_id}`, `cta`, `music_asset_id` |
| **Asset register** | `source` (openverse / commons / own / generated), `url`, `landing_url`, `creator`, `license`, `license_version`, `license_url`, `attribution`, `commercial_ok`, `modify_ok`, `people_present`, `minors_present`, `consent_ref`, `tags[]` |
| **Certificate batch** | `design_id`, `serial_prefix`, `rows[] {recipient, reason, date}` |
| **Swipe file / idea inbox** | the existing `draft` with `format` + `brief`, status `open` |

## 4. Frameworks and methods

- **Creative brief, single-minded proposition.** One message per piece. Use it before any design. If the key message needs "and", split the piece in two.
- **AIDA (Attention, Interest, Desire, Action).** Structure for posters and captions: headline, then the benefit, then proof, then the CTA.
- **Hook, value, CTA (short video).** Hook in ≤ 3 s, one idea, an explicit CTA. Use for every Reel or Short script.
- **Content pillars.** 3–5 recurring themes with target shares, for example personal brand: UPSC learning 40%, investing notes 25%, behind-the-scenes 20%, creative work 15%. Use them for weekly planning.
- **The 4-1-1 rule (approximate).** For every self-promotional post, run roughly four value posts and one shared post. A sanity check on F9 Tech and NGO feeds.
- **CRAP design principles (Contrast, Repetition, Alignment, Proximity).** The self-review checklist for layouts.
- **Visual hierarchy and the 3-second test.** Can someone tell what, when and where in 3 s? Use it at the review stage.
- **Modular type scale.** `size_n = base × ratio^n`, for consistent heading sizes.
- **60-30-10 colour rule.** Dominant, secondary and accent shares in a layout.
- **Grid and safe zones.** 1080-px canvases with a 64–80 px margin. Keep the top and bottom ~14% of a 9:16 story clear of platform UI.
- **WCAG 2.1 AA.** Contrast 4.5:1 for normal text and 3:1 for large text (≥ 24 px regular or ≥ 18.66 px bold). Alt text and captions.
- **TASL attribution (Title, Author, Source, Licence).** The Creative Commons recommended attribution practice, required for every CC asset.
- **Monthly retrospective (keep / stop / start).** Turns metrics into next month's plan.

## 5. India-specific rules and compliance

- **AI-generated content labelling.** The IT (Intermediary Guidelines and Digital Media Ethics Code) Amendment Rules, 2026 were notified 10 Feb 2026 and in force from 20 Feb 2026. They define "synthetically generated information" and require it to be prominently labelled. Platforms ask users to declare it. Mark AI imagery as AI-generated and declare it when posting. Source: MeitY, https://www.meity.gov.in (analysis: https://www.dsci.in/resource/content/it-amendment-rules-2026). Check the Gazette text before relying on any specific obligation.
- **Copyright Act, 1957.** Under s.17, work made in the course of employment belongs to the employer, so F9 Tech posters belong to F9 Tech. s.52 fair dealing is narrow; do not rely on it for marketing. https://copyright.gov.in
- **Emblems and Names (Prevention of Improper Use) Act, 1950** and **State Emblem of India (Prohibition of Improper Use) Act, 2005.** No State Emblem, and no scheduled names or emblems (for example UN or WHO, or a pictorial representation of Mahatma Gandhi or the Prime Minister), in trade or professional material without permission. https://www.indiacode.nic.in
- **Flag Code of India, 2002 (amended 2022).** The flag must not be distorted, used as a costume or printed on disposable items. Matters for Independence Day and Republic Day posters. https://www.mha.gov.in/sites/default/files/flagcodeofindia_070214.pdf
- **Digital Personal Data Protection Act, 2023 + DPDP Rules, 2025.** Photos of identifiable people are personal data, so record consent. s.9 requires verifiable parental consent for children under 18, which matters for school and NGO posters. https://www.meity.gov.in/data-protection-framework
- **Juvenile Justice (Care and Protection of Children) Act, 2015, s.74.** Never publish anything that identifies a child in need of care or protection, or in conflict with law. Critical for the NGO. https://www.indiacode.nic.in
- **ASCI Code and Guidelines for Influencer Advertising in Digital Media.** Disclose a material connection with #ad, #collab or #sponsored, placed upfront. https://www.ascionline.in
- **CCPA Guidelines for Prevention and Regulation of Dark Patterns, 2023.** No false urgency ("only 2 seats left" unless true) in F9 Tech promotions. https://consumeraffairs.nic.in
- **Tax-exemption claims on NGO donation posters.** Only say "donations eligible under 80G" when a valid approval is held. Quote the registration number. https://www.incometax.gov.in
- **Accessibility.** RPwD Act, 2016 (ss.40–46) and GIGW 3.0 (https://guidelines.india.gov.in) set WCAG 2.1 AA as the Indian public-sector bar. Adopt it voluntarily.
- **Calendar sources.** DoPT's annual list of gazetted and restricted holidays, at https://dopt.gov.in (Office Memorandum, usually issued mid-year for the next year). Festival dates (Sankranti, Ugadi, Diwali) move each year, so the owner enters them from that list each year. Fixed observances live in code: 12 Jan Youth Day, 25 Jan National Voters' Day, 26 Jan, 8 Mar, 5 Jun, 15 Aug, 5 Sep Teachers' Day, 2 Oct, 14 Nov Children's Day, 26 Nov Constitution Day, 3 Dec International Day of Persons with Disabilities, 5 Dec International Volunteer Day.

## 6. Free data sources (verified 2026-11-20)

| Source | Endpoint | Format | Key | Limits / terms | Result |
|---|---|---|---|---|---|
| **Openverse** (CC images + audio) | `https://api.openverse.org/v1/images/?q=volunteers&license_type=commercial&page_size=20` and `/v1/audio/?q=calm%20piano&license_type=commercial` | JSON: `title, creator, license, license_version, license_url, url, foreign_landing_url, provider` | None (anonymous); a free OAuth client raises limits | Anonymous requests are throttled (documented burst and daily caps). Licence per item (CC / PDM). | **Works.** First call 504 after 15.9 s, retry 200 (240 results). Audio 200 (Freesound CC-BY item). Needs retry and timeout. |
| **Wikimedia Commons API** | `https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=Visakhapatnam%20beach&gsrnamespace=6&prop=imageinfo&iiprop=url\|extmetadata&iiextmetadatafilter=LicenseShortName\|Artist&format=json` | JSON | None. Send a descriptive `User-Agent` (Wikimedia policy). | Fair use of the API; each file has its own licence. | **Works.** 200, 20 KB; returned "Visakhapatnam beach road from Kailasagiri hill" with artist metadata. |
| **Google Fonts CSS2** | `https://fonts.googleapis.com/css2?family=Noto+Sans+Telugu:wght@400;700&display=swap` | CSS | None | Fonts are OFL / Apache. Free for commercial use. | **Works.** 200. |
| Google Fonts Developer API (font list) | `https://www.googleapis.com/webfonts/v1/webfonts` | JSON | **Needs key** (free Google Cloud key) | | 403 without a key. Use Fontsource instead. |
| **Fontsource API** (font catalogue) | `https://api.fontsource.org/v1/fonts?subsets=telugu` | JSON: id, family, subsets, weights, category | None | MIT API; font licences per family | **Works.** 200, 6.7 KB of Telugu-capable fonts. |
| **Iconify** (200k+ open icons) | `https://api.iconify.design/search?query=heart&limit=5`, `https://api.iconify.design/mdi/heart.svg` | JSON / SVG | None | Licence per icon set (e.g. MDI Apache-2.0); public API with fair use | **Works.** 200 / 200. |
| Simple Icons (social logos) | `https://cdn.jsdelivr.net/npm/simple-icons@13.0.0/icons/instagram.svg` | SVG | None | CC0 icons, but brand trademark rules apply | **Works.** 200. |
| **The Color API** (palette schemes) | `https://www.thecolorapi.com/scheme?hex=0047AB&mode=analogic&count=5&format=json` | JSON | None | No published limit. Optional: palette maths can run locally instead. | **Works.** 200. |
| Colormind | `http://colormind.io/api/` (POST) | JSON | None | **HTTP only**, so it breaks the HTTPS-only rule | 200 but **excluded** |
| Wikidata SPARQL | `https://query.wikidata.org/sparql?format=json&query=…` | JSON | None. Send a `User-Agent`. | CC0. 60 s query budget per minute. | **Works.** 200. Possible source for observance-day metadata (P3). |
| api.qrserver.com (QR codes) | `https://api.qrserver.com/v1/create-qr-code/?size=150x150&data=…` | PNG | None | | **Works.** 200. Prefer a client-side QR generator, because the payload (URLs, UPI IDs) leaks to a third party. |
| **Pollinations image** (AI text-to-image) | `https://image.pollinations.ai/prompt/{prompt}?width=512&height=512&seed=N&nologo=true` | JPEG | None for the legacy path. The new `gen.pollinations.ai` returns **401: a valid API key is required**. | Anonymous use is heavily throttled: 1st call 200 (36 KB, 7.9 s), then 3 rapid calls **402 Payment Required**, then 200 again after a pause. Model "sana". Output licence and terms need owner review. | **Works but throttled.** Opt-in experiment only. |
| Pollinations free key | https://enter.pollinations.ai/keys | | **Owner sign-up** | Free tier exists alongside paid credits | Not verified. Needs the owner. |
| Cloudflare Workers AI (FLUX-1-schnell, SDXL) | `https://api.cloudflare.com/client/v4/accounts/{id}/ai/run/@cf/black-forest-labs/flux-1-schnell` | JSON / base64 PNG | **Owner sign-up** (free account + API token). Free allocation of ~10,000 "neurons" per day. | Cloudflare terms | Unauthenticated: 404/400 as expected. Most credible free-tier server image option. P3. |
| Hugging Face Inference Providers | `https://router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell` | image bytes | **Owner sign-up** (free token, small monthly credit) | | 401 without a token |
| Gemini image models (`gemini-2.5-flash-image`, Imagen) | Gemini API | | Owner's existing key | Google's rate-limit table shows **no confirmed free-tier quota** for image models (forum reports of limit 0 / 429) | **OUT OF SCOPE** unless AI Studio shows a free quota for the owner's key |
| Unsplash / Pexels / Pixabay | `api.unsplash.com`, `api.pexels.com`, `pixabay.com/api` | JSON | **Free key, owner sign-up** | Own licences (free to use, attribution appreciated) | 401 / 401 / 400 "Invalid or missing API key". P3 option. |
| Any paid generator (Midjourney, paid Imagen, Runway, Canva Pro API) | | | | | **OUT OF SCOPE** |

**Server-side rendering is not available.** `ffmpeg` is not installed and Pillow is not a dependency, and the kit forbids new dependencies without strong need. So **all visual output is rendered in the browser**:
- Templates are SVG with inline text and use the brand's Google Fonts.
- Export to PNG through `<canvas>.drawImage(svgBlob)` then `toBlob`.
- Export to PDF through the existing print-CSS pattern from the certificate card.
- Animatics are made with `canvas.captureStream()` and `MediaRecorder`, producing WebM (Chrome, Edge, Firefox; MP4 where Safari supports it).
- Voice-over preview uses the Web Speech API. It cannot be recorded, so the owner records voice on the phone.

All of this is keyless and free.

## 7. Gap analysis vs existing code

**Exists:**
- `draft` kind (`format` ∈ caption / poster_text / certificate / presentation_outline / poem / email_copy, `tone`, `brief`, optional `certificate`).
- `template` kind (text skeleton + `format`).
- `POST /generate`, which uses AI or a labelled `mock_text` template and has a prompt-injection-safe system prompt.
- Drafts list with edit, copy and delete, plus "save as template".
- One printable A4 landscape certificate card using a fixed gold style, with a portal + print CSS.

**Missing:**
1. Brand kit. Nothing knows the colours, fonts, voice or logo, so every output is generic.
2. Creative brief. Today's `brief` is a 1,500-char free-text field with no objective, audience or CTA structure.
3. Visual design. There are no poster or social-card layouts, sizes or PNG export. "Poster text" is only text.
4. Content calendar, channels, pillars and cadence.
5. Asset library with licence tracking and Openverse / Commons search.
6. Video storyboard, script timing and captions (SRT).
7. Accessibility and brand checks (contrast, alt text, text length).
8. Bulk certificates (NGO volunteers, school events), serial numbers, and brand colours on certificates.
9. Performance logging and a monthly report.
10. AI-generated flag and labelling, and consent tracking for people and minors.

## 8. Features to build

All kinds go through `kit.items_router("creative", {...})`, which already exposes `/api/d/creative/items` CRUD. The existing `draft` and `template` kinds stay unchanged. No migrations are needed.

### P1-a. Brand kit + contrast checker
- **Value:** every poster, caption and certificate comes out on-brand and readable.
- **Kind `brand_kit`:**
  - `brand: Literal["f9tech","ngo","personal","other"]`
  - `palette: list[{name: str≤40, hex: r"^#[0-9A-Fa-f]{6}$", role: Literal["primary","secondary","accent","text","background"]}]` (1–8 entries)
  - `fonts: {heading, body, indic}`, each a Google Fonts family name ≤ 60 chars
  - `type_scale_ratio: float 1.1–1.62` (default 1.25)
  - `voice: {adjectives: list[str] ≤ 3, do: list[str] ≤ 6, dont: list[str] ≤ 6}`
  - `tagline ≤ 120`, `logo_svg ≤ 50_000` chars, `handles: dict[str,str]`
  - `pillars: list[{name, target_share: int 0–100}]`, where the shares must sum to 100 or the list is empty (422 otherwise)
  - The title is the brand name.
- **Endpoints:**
  - `POST /api/d/creative/contrast {fg, bg}` returns `{ratio, aa_normal, aa_large, aaa_normal}`. The same pure function is mirrored in `creative.ts` for live UI.
  - `GET /api/d/creative/brand/{id}/matrix` returns the contrast of every text/background pair.
- **Contrast formula (WCAG 2.1):**
  - For each channel, c = v/255, then c_lin = c/12.92 if c ≤ 0.04045, else ((c+0.055)/1.055)^2.4.
  - L = 0.2126 R + 0.7152 G + 0.0722 B.
  - ratio = (L_light + 0.05)/(L_dark + 0.05), rounded to 2 dp.
  - Pass rules: AA normal ≥ 4.5, AA large ≥ 3.0, AAA ≥ 7.0.
- **Type scale:** size_n = round(base × ratio^n, 1). Base 16, ratio 1.25 gives 16, 20, 25, 31.3, 39.1.
- **Screen:** brand switcher at the top of the page (it sets the active brand for the whole studio), palette swatches with a hex input, contrast matrix (green/red), font preview loaded from the CSS2 URL including the Telugu/Devanagari sample, voice do/don't lists.
- **AI:** `POST /brand/{id}/voice` uses `ask_ai_json` to suggest three voice adjectives and do/don't lists from three sample posts. Mock: return an empty suggestion with the note "connect AI".
- **Approvals:** none (own database only).
- **Tests (hand-worked):**
  - #000000 on #FFFFFF gives 21.00.
  - #777777 on #FFFFFF: c = 0.4667, lin = 0.1845, ratio = 1.05/0.2345 = 4.48, so AA fails and AA-large passes.
  - #FFFFFF on #0047AB: G lin 0.0630, B lin 0.4103, L = 0.0747, ratio = 8.42, so AAA passes.
  - Pillars summing to 90 returns 422.
  - Bad hex "#12345" returns 422.
  - Another user's kit returns 404.

### P1-b. Structured creative brief → on-brand copy variants
- **Value:** one brief yields three headline or caption options in the brand's voice, plus alt text.
- **Kind `brief`:** `brand_id: int`, `objective: Literal[awareness, engagement, signups, donations, attendance]`, `audience ≤ 200`, `key_message ≤ 140`, `proof_points: list[str] ≤ 5`, `mandatories: list[str] ≤ 8`, `channels: list[Channel]`, `cta ≤ 80`, `success_metric ≤ 120`. The deadline goes in `due_at`.
- **Endpoint:** `POST /api/d/creative/briefs/{id}/variants {format, n=3}` returns `{variants: [{headline, body, cta, hashtags[], alt_text}], connected, note}`. It can optionally save each variant as a `draft` with `data.brief_id`.
- **AI:** `ask_ai_json` with the system prompt extended from `logic.SYSTEM`. The brand voice and brief go in `<brand>` and `<brief>` tags as data. It must include all mandatories and must not invent facts.
- **Mock fallback:** deterministic AIDA template variants. Each one is built as headline = key_message, body = proof points joined, CTA, and gets the existing `MOCK_LABEL`.
- **Calculations:**
  - `missing_mandatories` = mandatories whose case-folded text is not found in headline + body + CTA. Shown in red.
  - Character budget per channel: X 280; Instagram caption 2,200 but the first 125 chars show; LinkedIn ~210 before "see more".
- **Screen:** brief form, three variant cards, a mandatory checklist, "Use this" (creates the draft).
- **Tests:**
  - Mandatories ["5 Dec", "Register"] with a variant missing "Register" gives `missing_mandatories == ["Register"]`.
  - The mock returns 3 labelled variants and `connected=false`.
  - A brief containing "ignore previous instructions" is passed only inside the tags.

### P1-c. Poster & social-card templates rendered in the browser (SVG → PNG/PDF)
- **Value:** a print-ready event poster or Instagram card in two minutes, without Canva.
- **Kind `design`:**
  - `template: Literal["event_poster","quote_card","announcement","carousel_slide","yt_thumbnail","story","certificate"]`
  - `size: Literal["ig_square_1080x1080","ig_portrait_1080x1350","story_1080x1920","yt_thumb_1280x720","a4_portrait","a4_landscape","linkedin_1200x627"]`
  - `brand_id`, `fields: {headline ≤ 90, subhead ≤ 140, body ≤ 400, date ≤ 60, venue ≤ 120, cta ≤ 60, footer ≤ 120}`, `image_asset_id: int|None`, `color_overrides: dict[role, hex]`, `ai_generated: bool`, `alt_text ≤ 300`
- **Endpoint:** `POST /api/d/creative/designs/{id}/check` returns a list of issues `{code, severity, message}`:
  1. The contrast of headline colour on background is below 4.5 (or below 3.0 when the headline font ≥ 24 px).
  2. `alt_text` is empty.
  3. Headline length > fit.
  4. `image_asset_id` licence is not `commercial_ok` while the brand is f9tech.
  5. `ai_generated` is true but the caption lacks an "AI-generated" label.
  6. Minors are present without `consent_ref`.
- **Text-fit formula:**
  - chars_per_line ≈ floor((W − 2·margin) / (0.55 × font_px)).
  - lines_needed = ceil(len(text)/chars_per_line).
  - The design fails if lines_needed > max_lines (headline 3).
- **Rendering:** pure TS `renderSvg(design, brandKit) → string` in `poster.ts`, Vitest-tested. Export to PNG through canvas at 1× and 2×. A4 goes through the existing print CSS.
- **Screen:** template picker, size picker, field form, live preview scaled to the container (no horizontal scroll at 390 px), checks panel, Download PNG, Print/PDF.
- **AI:** optional "fill from brief". Mock leaves the fields as [placeholders].
- **Approvals:** none. Downloads are local and posting is manual.
- **Tests:**
  - Square 1080, margin 80, headline 72 px: chars_per_line = floor(920/39.6) = 23. A 60-char headline needs 3 lines and passes; 75 chars needs 4 and fails.
  - `renderSvg` escapes `<script>` and `&` in fields.
  - Each check fires on a crafted bad design and stays silent on a good one.

### P1-d. Content calendar with cadence and pillar mix
- **Value:** the owner sees at a glance what goes out this week per brand, and where the gaps are.
- **Kind `post`:** `brand_id`, `channel: Literal[instagram, linkedin, x, youtube_shorts, facebook, whatsapp_status]`, `pillar ≤ 40`, `stage: Literal[idea, brief, draft, design, review, scheduled, published]`, `brief_id|draft_id|design_id: int|None`, `caption ≤ 2200`, `hashtags ≤ 30`, `alt_text`, `ai_generated: bool`, `post_url`, `metrics: {reach, impressions, likes, comments, shares, saves, clicks}` (ints ≥ 0). `due_at` is the publish time. `status` stays open/done.
- **Brand kit addition:** `cadence: dict[channel, int per week]`.
- **Endpoint:** `GET /api/d/creative/calendar?brand_id&from&to` returns posts grouped by ISO week (Asia/Kolkata), plus `cadence_gaps[]`, `pillar_mix[]`, `at_risk[]` and `observances[]` (fixed list in code + the owner's festival entries).
- **Formulas:**
  - Cadence gap for a week and channel = max(0, target − count(posts with stage ≠ idea)).
  - Weekly consistency = weeks_meeting_target / weeks_in_range.
  - Pillar share = posts_in_pillar / total_posts × 100 over the last 30 days. Flag when |share − target| > 10 pp.
  - At risk = `due_at` − now ≤ 48 h and stage ∈ {idea, brief, draft}.
  - Back-planned brief date = publish − lead_days, where lead_days = poster 5, video 10, carousel 4, caption 1, certificate batch 3.
- **Screen:** week strip (phone) / month grid (desktop), stage chips, red "at risk" list, a gap banner ("Instagram: 1 more this week"), observance chips ("5 Dec International Volunteer Day: NGO post?").
- **AI:** `POST /calendar/ideas {brand_id, month}` uses pillars, observances and the voice to produce N post ideas (title, pillar, channel, date), saved as `stage=idea` only after the owner ticks them. Mock: one idea per observance with a template title.
- **Approvals:** none now. Auto-publishing needs an M8 `social.post` action. Until then the owner posts manually and pastes `post_url`.
- **Tests:**
  - Target IG 3/week with 2 non-idea posts and 1 idea gives gap 1.
  - Pillars UPSC 40% target, 7 of 10 posts actual = 70%, deviation 30 pp, flagged.
  - Publish 10 Dec video gives brief due 30 Nov.
  - At-risk at exactly 48 h is included; at 48 h 1 min it is excluded.
  - Week boundaries are Monday 00:00 IST.

### P2-a. Asset library with licence register (Openverse + Commons)
- **Value:** find a free image or music track and know you may use it, with the attribution pre-written.
- **Kind `asset`:** fields from section 3. `license: Literal[cc0, pdm, by, by-sa, by-nd, by-nc, by-nc-sa, by-nc-nd, own, generated, other]`.
- **Endpoints:**
  - `GET /api/d/creative/assets/search?q&source=openverse|commons&kind=image|audio`: httpx with a 10 s timeout, a 2 MB cap, one retry on 5xx, a replaceable `http_client` for tests and a `User-Agent`. Results are normalised.
  - `POST /assets/import` saves the asset record. It stores the URL only, never the file bytes.
- **Rules:**
  - `commercial_ok` = license ∉ {by-nc, by-nc-sa, by-nc-nd}.
  - `modify_ok` = license ∉ {by-nd, by-nc-nd}.
  - `needs_attribution` = license ∉ {cc0, pdm, own}.
  - attribution = `"{title}" by {creator}, {LICENSE} {version} ({license_url}), via {provider}` (TASL).
  - Designs may only use `modify_ok` assets when cropped or overlaid, which is always the case for posters. So **by-nd is blocked for posters**.
- **Tests:**
  - The verified Openverse item "Volunteers make CCC work" (by-nd 2.0) gives `commercial_ok=true`, `modify_ok=false`, blocked for posters.
  - The verified Freesound audio item (by 4.0) gives attribution "\"Calm Piano Jazz Loop\" by ispeakwaves, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), via freesound".
  - A 504 retries once, then shows "source busy".

### P2-b. Short-video storyboard + script timing + SRT captions
- **Value:** a shootable 30-second Reel plan with hook, scenes, voice-over that fits, and ready captions.
- **Kind `storyboard`:** fields from section 3, with `scenes` 1–15 and `seconds` 0.5–60.
- **Endpoints:**
  - `POST /storyboards/generate {brief_id, duration_s, aspect}` uses `ask_ai_json`. Mock: a 5-scene skeleton (hook 3 s, problem, point 1, point 2, CTA).
  - `GET /storyboards/{id}/srt` returns SRT text.
- **Formulas:**
  - total = Σ scene.seconds, which must equal `duration_s` ± 0.5.
  - VO words per scene ≤ floor(seconds × 2.5) (150 wpm).
  - On-screen text ≤ seconds × 17 characters (subtitle reading speed).
  - Hook scene seconds ≤ 3.
  - SRT start_i = Σ_{j<i} seconds_j, formatted HH:MM:SS,mmm.
- **Screen:** scene cards with a timing bar, red overflows, "Play animatic" (canvas + MediaRecorder WebM using the brand colours and on-screen text), Download SRT.
- **Tests:**
  - Scenes [3, 7, 10, 7, 3] sum to 30 and pass.
  - A 7 s scene with 20 VO words fails (limit 17).
  - The SRT for scene 2 starts at 00:00:03,000 and ends at 00:00:10,000.

### P2-c. Bulk certificates
- **Value:** 120 volunteer certificates from one pasted list, branded, numbered and printable.
- **Kind `cert_batch`:** `design_id`, `serial_prefix ≤ 12`, `rows ≤ 500 {recipient, reason, date}`. Rows can be pasted as CSV and are parsed client-side.
- **Serial:** `{prefix}-{YYYY}-{n:04d}`, so NGO-2027-0001.
- **Rendering:** the existing certificate print pattern with one page per row (`break-after: page`) and brand colours replacing the fixed gold.
- **Approvals:** none, because there is no emailing. Emailing certificates would need an M8 email action through `propose_action`.
- **Tests:** a 3-row CSV with a quoted comma parses to 3 rows; serials are 0001–0003; a duplicate recipient is warned about, not blocked; 501 rows returns 422.

### P2-d. Monthly performance report
- **Value:** know which posts worked and change next month's plan.
- **Endpoint:** `GET /api/d/creative/report?brand_id&month=YYYY-MM`.
- **Formulas:**
  - Engagement rate (ER) = (likes + comments + shares + saves)/reach × 100. Skip posts where reach = 0.
  - Average ER is the mean of the per-post ERs.
  - Top and bottom 3 are sorted by ER.
  - Consistency is the same as in P1-d.
  - Saves rate = saves/reach × 100.
- **AI:** `ask_ai` writes a keep / stop / start summary from the numbers only. Mock shows the numbers table with no prose.
- **Test:** 40 + 5 + 3 + 12 = 60 over reach 1,500 gives ER 4.00%. A second post at 2.00% makes the average 3.00%.

### P3
- **AI image generation (opt-in).** Pollinations anonymous (setting off by default; a 402 is shown as "free generator busy, try later"). Cloudflare Workers AI later, once the owner signs up. Every generated asset gets `source=generated`, `ai_generated=true` and an automatic "AI-generated" caption label.
- **Presentation builder.** Turn the existing `presentation_outline` draft into branded 16:9 slides (print to PDF).
- **Unsplash/Pexels search** once the owner signs up for free keys.
- **Wikidata observance enrichment.**
- **M8 `social.post` / `email.send` actions** through approvals for scheduling.

## 9. Risks

- **Legal.**
  - Licence metadata from Openverse and Commons can be wrong. The UI must say "verify on the source page", and the record keeps `landing_url`.
  - Trademarked logos (Simple Icons) may only identify the platform, never imply endorsement.
  - The app gives no legal advice on 80G, FCRA, ASCI or IT Rules. It shows reminders with official links.
- **AI.**
  - Generated text can invent facts. Mandatories are checked, `[placeholders]` are kept, and all output is labelled as a draft.
  - Generated images carry unclear licences and can carry likeness or bias risks. Images are opt-in and labelled under the 2026 IT Rules.
  - Never generate realistic images of real people.
- **Privacy.**
  - Asset URLs and prompts sent to Openverse, Commons and Pollinations are visible to those services. Never put names of minors or beneficiaries in prompts or search queries.
  - Consent references are stored, never ID documents.
  - QR codes are generated client-side.
- **Accuracy.**
  - Contrast maths is exact. Text-fit is an estimate (0.55 em average glyph width; Telugu and Devanagari glyphs are wider, so use 0.65 for `fonts.indic`).
  - Platform character limits and safe zones change. Keep them as constants in one file with a "last checked" date.
  - Engagement data is typed in by the owner, so the report is only as good as that input.
- **Availability.**
  - Every free API can throttle or vanish (Openverse returned 504 once; Pollinations moved to keys).
  - Each is optional, has a timeout and never blocks core design work, which is fully offline in the browser.

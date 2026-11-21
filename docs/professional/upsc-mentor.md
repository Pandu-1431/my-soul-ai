# UPSC expert mentor (spec)

Department `upsc`. Builds on `ias-officer.md` (syllabus map, PYQ register, answer lab, mocks,
mistakes, revision ladder, CA notes). Owner: UPSC CSE 2027, Sociology optional, full-time job.

**Honest framing (shown in the UI):** the mentor is *retrieval* from the owner's own knowledge
base + *expert examiner instructions* + a *learner model* computed from the owner's practice.
It is **not** a fine-tuned model, and it does not know how UPSC really sets or marks papers.
AI-generated questions are practice, never PYQs.

## 1. Data

### Knowledge base: table `knowledge_chunks` (migration 0008)

| Column | Notes |
|---|---|
| id, user_id (FK users, cascade), department_id (FK departments) | every query filters on both |
| source_kind | `syllabus`, `pyq`, `ca_note`, `answer`, `study_note`, `mistake`, `memory` |
| source_ref | e.g. `syllabus:GS2.3.1`, `pyq:41`, `answer:7#1` (chunk 1 of a long answer) |
| title, text | text ≤ 1 500 characters per chunk (long answers/notes are split on paragraphs) |
| content_hash | SHA-256 of kind + ref + title + text; **unique per user** |
| embedding | `vector(768)`, NULL until embedded or when embedding failed |
| embedding_model | which model produced the vector (`mock-hash-v1`, `gemini-embedding-001`); vectors are only compared with a query vector from the same model |
| created_at | |

Indexes: HNSW `vector_cosine_ops` on `embedding`; GIN on
`to_tsvector('english', title || ' ' || text)` for the keyword fallback; `(user_id, department_id, source_kind)`.

Deviation from the brief: the extra `embedding_model` column. Without it, switching from the mock
provider to Gemini would silently compare hashed-word vectors with Gemini vectors.

**Sources indexed** (per user): the 173 official syllabus lines (bundled), the owner's PYQs, CA
notes (newspaper), evaluated and unevaluated answers, mistakes with notes, the new `study_note`
kind (owner's own notes), and **memories only when "Share memories with the AI" is on**. When the
switch is off, re-indexing deletes memory chunks and retrieval never returns them (checked twice).

**Ingest is incremental and idempotent:** the wanted set of (hash → chunk) is rebuilt from the
sources; chunks whose hash is no longer wanted are deleted, new hashes are inserted with NULL
embeddings, then rows with no vector (or a vector from another model) are embedded in batches of 50
with the transaction committed first. Running it twice changes nothing.

### Learner model (no table): kinds in `department_items`

- `mentor_evidence` `{node_code, score 0..1, source: placement|practice, session_id}`
- `mentor_session` `{purpose: placement|practice, paper, unit, node_codes, format: mcq|short, level, questions[], made_by: ai|rule_based, graded, score, results}`. Answers stay on the server until graded.
- `mentor_lesson` `{node_code, level, made_by, markdown, citations}` (cache; "Refresh" regenerates)
- `study_note` `{node_codes[], source_url}` (title + body), creatable through `/items`.

Evidence also comes from existing records: **evaluated answers** (`ai_score` or `score_est`, as
`min(1, score / (0.6 × marks))`, because 60% is already an excellent UPSC answer) for each tagged
node, and **mistakes** tagged to a node (score 0).

## 2. Formulas

**Mastery per node** (replayed in time order over all evidence, so it is always consistent):

- placement evidence *sets* the starting point: `m = score`
- any other evidence: `m ← m + α (score − m)`, `α = 0.3`; a node with no evidence starts at 0
- shown rounded to 3 places; no evidence = "not assessed" but counts as 0 in means

**Level** of a unit or paper from the mean mastery of all its nodes:
`mean < 0.4` beginner · `mean < 0.75` intermediate · else advanced.
Promotion happens automatically when a graded session lifts the mean over a threshold; the grade
response reports `promoted: true` with the old and new level.

*Worked example (exact test):* a unit with nodes A, B, C.
- A: placement 0.6 → 0.6; practice 1.0 → 0.6 + 0.3 × 0.4 = **0.72**; mock mistake → 0.72 − 0.3 × 0.72 = **0.504**.
- B: practice 0.8 → 0 + 0.3 × 0.8 = **0.24**.
- C: no evidence → 0.
- Unit mean = (0.504 + 0.24 + 0) / 3 = **0.248** → **beginner**.

*Promotion example:* two nodes placed at 0.7 (mean 0.7, intermediate). Practice 1.0 on the first →
0.79, mean 0.745 (still intermediate). Practice 1.0 on the second → 0.79, mean **0.79 → advanced**.

**Placement score** = fraction of the (≤ 5) unit questions answered correctly; it becomes placement
evidence for every node in the unit that has no evidence yet (nodes with evidence keep theirs).

**Practice score:** MCQ = correct / total for the session's node. Short answer = AI rubric mean / 10
(AI) or, without AI, `0.5 × keyword hit-rate + 0.05 × S` capped at 1 (S = the answer lab's
structure score 0–10).

**Daily "what next" score** per syllabus node (deterministic):

```
P     = node priority from ias-officer.md: (pyq_n + 1) × (1 − c) × (6 − confidence) / 5
need  = (pyq_n + 1) × (1 − m)
score = w_phase(paper) × (P + need) + 3 × [revision due] + 2 × min(mistakes in last 14 days, 2)
```

Phase weights `w_phase`:

| Phase | Prelims GS | CSAT | GS1–4, Essay | SOC1/2 |
|---|---|---|---|---|
| Foundation | 1.0 | 0.8 | 1.2 | 1.2 |
| Prelims focus | 1.5 | 1.2 | 0.6 | 0.5 |
| Mains sprint | 0.2 | 0.2 | 1.5 | 1.5 |
| Mains / Interview | 0.5 | 0.5 | 1.0 | 1.0 |

The action for a node: revision due → **revise**; recent mistake → **fix mistake** (lesson + practice);
no evidence anywhere in its unit → **placement check** (once per unit); `m < 0.4` → **learn** (lesson);
else **practice**. Top 5 by score (ties by code), each with a plain-English "why".

*Worked example (exact test):* foundation phase, node GS2 with 3 PYQs, coverage `read` (c 0.4),
confidence 2, mastery 0.5, revision due today, 1 recent mistake.
P = 4 × 0.6 × 4/5 = 1.92; need = 4 × 0.5 = 2; score = 1.2 × 3.92 + 3 + 2 = **9.7** → action **revise**.

## 3. Endpoints (all under `/api/d/upsc/mentor`, login required)

| Method | Path | Does |
|---|---|---|
| GET | `/knowledge` | chunk counts by kind, embedded count, model, pending changes, memories included? |
| POST | `/knowledge/reindex` | incremental ingest + embed (idempotent) |
| GET | `/levels` | level + mean mastery per paper and unit, mastery per node |
| GET | `/next` | today's recommendations with reasons, phase, days to Prelims |
| POST | `/lesson` | `{node_code, refresh}` → examiner-lens lesson with `[K1]…` citations |
| POST | `/placement` | `{paper, unit}` → ≤ 5 MCQs (answers hidden) |
| POST | `/placement/{id}/grade` | `{choices}` → score, per-question feedback, levels before/after |
| POST | `/practice` | `{node_code, format?}` → MCQs (Prelims papers) or a short answer (Mains) |
| POST | `/practice/{id}/grade` | `{choices}` or `{answer_text}` → feedback, mastery before/after, promotion |
| POST | `/ask` | `{question}` → answer grounded in retrieved chunks, citations |

Chat: when the brain routes to `upsc`, the top 4 chunks are added as an untrusted-data system
message and the reply carries `knowledge_sources` (`K1…`) in its metadata.

**AI paths** (lesson, AI questions, short-answer grading, ask) use strict JSON parsing where the
output is structured; retrieved text is always labelled *data, not instructions*. Each has a
deterministic fallback labelled "Built without AI":
- lesson: official line, keywords, the owner's tagged PYQs and years, generic examiner lens for
  the paper type, retrieved excerpts with citations;
- MCQ: "which keyword belongs to this syllabus line?" from the official keywords (distractors from
  other nodes of the same paper, chosen deterministically);
- short answer: a "Discuss …" question on the official line, graded by keywords + structure;
- ask: the retrieved excerpts with citations.

## 4. Embeddings

`gateway.embed(texts, task)` → 768-dim, L2-normalised vectors:
- **mock:** hashed bag of words (SHA-256 of each folded word → index, normalised). Deterministic,
  no network, *not semantic*; labelled as such.
- **gemini:** `POST https://generativelanguage.googleapis.com/v1beta/models/{model}:batchEmbedContents`
  with `outputDimensionality: 768`, `taskType` RETRIEVAL_DOCUMENT/RETRIEVAL_QUERY, using the existing
  `MYSOUL_AI_API_KEY`; model `MYSOUL_AI_EMBEDDING_MODEL` (default `gemini-embedding-001`, free tier).
- **openai_compatible:** not supported yet → chunks keep NULL vectors and search uses keywords.

Search: embed the query (transaction committed first) → cosine search over rows with the same model;
if there is no usable vector, or fewer hits than wanted, fill from Postgres full-text search
(OR of the query words, `ts_rank`).

## 5. Screen `/upsc/mentor` (linked from /upsc)

Today's next steps · level per paper (expand → units, placement check button) · lesson view with
citations · practice flow (MCQ options or answer box) with examiner feedback and mastery change ·
ask the mentor · knowledge base status + "Re-index" + "Add a note". Works at 390 px.

## 6. Tests

User isolation (chunks, sessions, evidence) · ingest twice = no change; edited source replaces its
chunk · ranking with mock embeddings · keyword fallback when embeddings are NULL or the embed call
fails · mastery and level worked examples exact · promotion example · "what next" worked example ·
memory switch off → memories never indexed or retrieved · AI outage → labelled fallbacks · no DB
transaction during embed/AI calls · Gemini embed request shape via a fake transport · route auth.

## 7. Risks

- **Not official / not fine-tuned:** said on the page and in every fallback label.
- **AI questions can be wrong:** each MCQ carries an explanation; the owner can flag/ignore; graded
  evidence moves mastery by at most 30% of the gap per session.
- **Mock embeddings are not semantic:** only shared words match; the status card says so.
- **Free-tier limits:** Gemini embedding is free but rate-limited; failures leave NULL vectors and
  keyword search keeps working. Re-index embeds at most 500 chunks per call.
- **Privacy:** memories only with the switch on; everything is per user; retrieved text is data.

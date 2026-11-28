# Contextual IAB Audience Extraction — Project Overview

Status: Draft v0.1 · Last updated: 2026-11-27 · Owner: Dhaval

This file brings the whole project together in one place:

1. **PRD**: what the product is and why it exists
2. **Technical Architecture**: how the production system is built
3. **LLM-as-Judge Review**: critique of 1 and 2, and the fixes applied
4. **Cost estimates**: production scale vs. learning scale
5. **Learning build plan**: the 8-week, Claude Pro–based build being executed now

> **What we're building now:** a *learning* version (Part 5). Parts 1–3 describe the full production design it is modelled on. Use them as the reference for *why* each piece exists.

---

## Glossary

| Term | Meaning |
| --- | --- |
| **IAB Audience Taxonomy 1.1** | IAB Tech Lab's standard list of audience segments (Demographic, Interest, Purchase Intent). About 1,558 segments. |
| **IAB Content Taxonomy 3.1** | IAB Tech Lab's standard list of what a page is *about*. |
| **ACS (Audience Criteria Spec)** | Our structured, versioned spec stating what a page must contain for its reader to plausibly belong to a segment. |
| **Contextual audience** | A ranked list of pages and domains where a segment's audience is likely to be reading. No user data. |
| **Hard negative** | A page that looks on-topic but should *not* match (for example, EV *stock* news for an EV *shopper* segment). |
| **Cascade** | Cheap model first, expensive model only for the uncertain cases. |
| **LLM-as-judge** | An LLM grading another model's output against a rubric, itself validated against human labels. |
| **Kappa (Cohen's κ)** | Agreement between two raters, corrected for chance. ≥ 0.7 is our bar for trusting a judge. |

---

# Part 1 — PRD

We will build a platform that turns every IAB Audience Taxonomy 1.1 segment into a machine-checkable audience search criteria spec. It crawls the open web and scores each page against those specs. The output is a **contextual audience per segment**: a ranked, refreshed list of URLs and domains where that audience is likely to be reading. **No user-level data is collected.**

## 1. Problem and opportunity

Buyers plan in audience terms ("in-market for EVs", "home-improvement enthusiasts"). The privacy-safe way to reach them is contextual: buy the pages those people read. Today that translation is done by hand, one segment at a time, with keyword lists. It is slow, inconsistent between vendors, and rarely refreshed.

IAB Tech Lab already supplies the vocabulary: [Audience Taxonomy 1.1](https://iabtechlab.com/standards/audience-taxonomy/) and [Content Taxonomy 3.1](https://iabtechlab.com/standards/content-taxonomy/). The missing piece is a systematic, auditable bridge:

**audience segment → what content that audience consumes → which live pages carry that content**

LLMs make this bridge cheap to build and to audit. They can write the criteria, classify pages against them at scale, and grade their own work under a rubric.

**Key constraint:** a page cannot reveal a reader's age, income or gender. Demographic segments can only ever be *affinity*, never verified identity.

## 2. Goals and non-goals

**Goals**

1. **Full taxonomy coverage.** Every non-sensitive Audience 1.1 leaf has a versioned, human-approved ACS.
2. **Contextual audiences at web scale.** Each segment maps to ranked pages and domains, with a confidence score and an evidence trail per page.
3. **Measurable quality.** Every spec and classification can be graded by an LLM judge whose agreement with humans is measured.
4. **Fresh and cheap.** Intent and news segments refresh daily, stable segments weekly. Cost per page has a budget.
5. **Activation-ready output.** URL and domain lists, Content Taxonomy 3.1 IDs for OpenRTB, and a page-lookup API.

**Non-goals**

- No user identifiers, cookies, device IDs or behavioural profiles. **No ID graph.** Identity resolution is out of scope.
- No demographic segments in the MVP. They return later as affinity only, after validation against panel or publisher first-party data.
- No sensitive segments. Every segment carries one class:
  - **None:** allowed.
  - **Restricted** (for example, personal finance): Interest only, never combined with demographic affinity, analyst sign-off required.
  - **Blocked:** never generated.
- No paywall bypass, login scraping, or crawling that ignores robots.txt.
- No brand-safety product in v1. A suitability signal is passed through.

## 3. Users and use cases

| User | Job to be done | What they use |
| --- | --- | --- |
| Agency or brand planner | "Reach *Purchase Intent > Automotive > EVs* without cookies" | Segment explorer, list export, page and domain counts |
| DSP or curation desk | Package contextual deals | Domain lists, CT 3.1 IDs, deal IDs |
| Publisher or SSP | Label inventory (Seller Defined Audiences) | Page-lookup API |
| Taxonomy analyst | Write and approve criteria | Criteria editor, judge scores, version diffs |
| Data-quality reviewer | Keep classification honest | Review queue, judge-vs-human dashboard |

## 4. Core concept: the Audience Criteria Spec (ACS)

One ACS per segment. An LLM drafts it and an analyst approves it. The classifier and the judge both read it. **The ACS is the product's unit of truth.**

| Taxonomy branch | Inference mode | What a match means |
| --- | --- | --- |
| Purchase Intent | Intent | The page serves someone actively evaluating or buying |
| Interest | Topical | The page is about a topic this audience follows |
| Demographic | Affinity only (post-MVP) | The content over-indexes for the group; never proof of identity |

```json
{
  "segment_id": "<Audience Taxonomy 1.1 unique ID>",
  "path": "Purchase Intent > Automotive > Vehicle Type > Electric",
  "taxonomy_version": "audience-1.1",
  "mode": "intent",
  "sensitivity": "none",
  "definition": "Readers comparing, pricing or shopping for battery-electric cars",
  "content_taxonomy_map": {"primary": ["<CT3.1 id>"], "secondary": ["<CT3.1 id>"]},
  "positive_signals": {
    "topics": ["EV range", "charging cost", "EV tax credit"],
    "entities": ["<car makes and models>"],
    "intent_cues": ["vs", "price", "lease deal", "test drive", "review"],
    "page_types": ["review", "comparison", "buying guide", "pricing"]
  },
  "negative_signals": ["EV stock market news", "battery chemistry research papers"],
  "hard_exclusions": ["accident or fatality reporting", "adult", "piracy"],
  "locale": {"languages": ["en"], "markets": ["US", "UK"]},
  "freshness_days": 30,
  "thresholds": {"include": 0.75, "review_band": [0.55, 0.75]},
  "golden_examples": {"positive": ["<url>"], "negative": ["<url>"], "hard_negative": ["<url>"]},
  "judge_rubric_id": "rubric-intent-v2",
  "status": "approved",
  "version": 3,
  "approved_by": "<analyst>"
}
```

Thresholds apply to **calibrated** scores (see Architecture §4).

## 5. Functional requirements

P0 = MVP · P1 = GA · P2 = later

| ID | Requirement | Pri |
| --- | --- | --- |
| FR-1 | Ingest Audience 1.1 and Content 3.1 from official IAB files; pin versions; diff new releases | P0 |
| FR-2 | Tag each segment with a sensitivity class; block sensitive classes from generation and export | P0 |
| FR-3 | LLM drafts an ACS per segment, grounded in its path, its siblings and sample pages | P0 |
| FR-4 | Criteria judge scores each draft; below threshold → regenerate or send to an analyst | P0 |
| FR-5 | Criteria editor: edit, approve, version; show effect on the evaluation set before publishing | P1 |
| FR-6 | URL frontier from Common Crawl, sitemaps, feeds and link discovery; recrawl by freshness need | P0 |
| FR-7 | Obey robots.txt and crawl-delay; identifying user agent; honour opt-outs within 48 h | P0 |
| FR-8 | Extract main content, title, metadata, language, page type, date; dedupe | P0 |
| FR-9 | Cascade classifier: embedding retrieval → cheap scorer → LLM scorer for uncertain cases | P0 |
| FR-10 | Each match stores score, ACS version, reason and a word-for-word evidence quote | P0 |
| FR-11 | Apply suitability and hard exclusions before audience entry | P0 |
| FR-12 | Roll up to section and domain; show volume, freshness, concentration (and topic index) | P0 |
| FR-13 | Export URL and domain lists and CT 3.1 IDs; publish via deal IDs or curation | P1 |
| FR-14 | Page-lookup API: URL → audience IDs + scores, p95 < 50 ms for cached pages | P1 |
| FR-15 | Daily judge sampling and smaller human sampling; track judge-vs-human agreement | P0 |
| FR-16 | Feed disagreements and flags back into golden sets and spec revisions | P1 |
| FR-17 | Taxonomy drift: map old → new IDs on IAB releases | P2 |

## 6. Non-functional requirements

| Area | Requirement |
| --- | --- |
| Scale | ≥ 1B unique English pages by GA, built from a union of several monthly Common Crawl archives (~2.1B pages each, all languages) plus a focused crawl |
| Freshness | Intent and news segments: 90% of pages crawled within 7 days. Interest: within 30 days. |
| Latency | Bid-time lookup p95 < 50 ms and never waits on an LLM; uncached URLs get a domain fallback. A separate async classify endpoint targets < 3 s. |
| Availability | APIs 99.9% monthly; batch may lag ≤ 24 h |
| Cost | Cost per 1,000 pages fixed in Phase 0 and tracked weekly |
| Privacy | No personal data about readers. Comments and profiles stripped. Text kept ≤ 90 days, then features and evidence only. |
| Sensitive data | Blocked by design; the export layer re-checks |
| Crawl ethics and legal | robots.txt and AI-crawler opt-outs honoured. Common Crawl pages used only if the host's *current* robots.txt still allows them. Legal review of text and data mining rules per market. |
| Auditability | Every membership traceable to snapshot hash, ACS, model and prompt versions, and score |

## 7. Success metrics

| Metric | Definition | GA target |
| --- | --- | --- |
| Segment coverage | Non-sensitive Interest and Purchase Intent leaves with an approved ACS and ≥ 1,000 pages | ≥ 90% |
| Precision | Share of included pages humans accept | ≥ 85% overall; per segment, lower 95% bound ≥ 75% on ≥ 100 labels |
| Recall proxy | Share of **independently sourced** positives found (never pages our own retrieval picked) | ≥ 70% |
| Judge validity | Judge-vs-human Cohen's κ per mode | ≥ 0.7 before a judge gates anything |
| Hard-negative rejection | Hard negatives kept out | ≥ 90% |
| Business | Lift vs. run-of-network contextual | Shown in 3 pilots |

Precision is weighted above recall.

## 8. Phasing

```mermaid
flowchart LR
  P0["Phase 0 · Pilot<br/>50 segments · 10M pages<br/>judge + human labels<br/>cost baseline"] -->|"Gate A: judge κ ≥ 0.7, cost in budget"| P1
  P1["Phase 1 · MVP<br/>Purchase Intent branch<br/>200M pages · domain export<br/>daily quality loop"] -->|"Gate B: precision ≥ 85%, 3 pilot buyers"| P2
  P2["Phase 2 · GA<br/>all safe 1.1 leaves<br/>1B+ pages · lookup API<br/>criteria editor"] -->|"Gate C: coverage ≥ 90%, lift in 3 campaigns"| P3
  P3["Phase 3 · Expand<br/>languages · custom segments<br/>CTV · distilled classifiers"]
```

## 9. Risks

| Risk | Mitigation |
| --- | --- |
| Demographic segments over-promised | Affinity-only, post-MVP, panel-validated |
| Sensitive inference by combination | Block sensitive CT nodes as *signals* too; combination audit before export |
| Judge shares the classifier's blind spots | Different model family; calibrate on humans; κ per segment |
| LLM cost outruns value | Cascade, content-hash caching, distillation |
| Publishers block the crawler | Respect it; offer a free SDA labelling API |
| Taxonomy version changes | Version pins, ID mapping, dual IDs |
| Prompt injection in pages | Page text treated as data; evidence-quote check |

**Open questions:** custom segments? per-page cost ceiling? which markets need TDM legal opinions? reach in pages, domains or impressions (needs an SSP partner)?

---

# Part 2 — Technical Architecture

Five layers. A criteria plane turns segments into approved specs. A two-tier crawler collects pages. A cost-aware cascade scores them. A build layer serves audiences. A judge-based quality loop feeds corrections back.

```mermaid
flowchart TB
  subgraph L1["1 · Criteria plane"]
    A1[IAB taxonomies] --> A2[ACS generator LLM] --> A3[Criteria judge] --> A4[(ACS registry<br/>approved, versioned)]
  end
  subgraph L2["2 · Crawl and content"]
    B1[Frontier<br/>Common Crawl, sitemaps, feeds] --> B2[Polite fetch] --> B3[Extract, dedupe] --> B4[Page profile<br/>small LLM, once per page]
  end
  subgraph L3["3 · Classification cascade"]
    C1[Retrieve top-20 leaf segments] --> C2[Fast scorer] --> C3[LLM scorer<br/>uncertain band only] --> C4[Evidence check]
  end
  subgraph L4["4 · Audience build and serving"]
    D1[Audience build + domain roll-up] --> D2[(Lakehouse)] --> D3[Lookup API] --> D4[Exports]
  end
  subgraph L5["5 · Quality loop"]
    E1[QA judge] --> E2[Human review] --> E3[Golden sets] --> E4[Calibration]
  end
  A4 -- approved specs --> L3
  L2 -- page profiles --> L3
  L3 -- scores + evidence --> L4
  L4 -- sampled memberships --> L5
  L5 -. labels retrain scorer, revise specs .-> L3
  L5 -.-> L1
```

## 2. Taxonomy and criteria service

1. **Ingest** official Audience 1.1 and Content 3.1 files ([IAB Taxonomies on GitHub](https://github.com/InteractiveAdvertisingBureau/Taxonomies)).
2. **Sensitivity gate:** rules plus an LLM check tag each node none / restricted / blocked; a human signs off once per taxonomy version.
3. **Grounding pack:** path, sibling and parent definitions, candidate CT 3.1 nodes, 20–50 sample pages.
4. **Generate:** an LLM fills the ACS schema with constrained decoding; golden examples are chosen from retrieved pages, never invented.
5. **Judge the spec:** any criterion < 4/5 → one regeneration with the critique attached → otherwise an analyst. Each quarter, check judge scores against measured precision (Goodhart guard).
6. **Human approval:** shows the precision and recall delta on the evaluation set.
7. **Version:** approved specs are immutable.

## 3. Crawl and content pipeline

| Tier | Source | Purpose | Refresh |
| --- | --- | --- | --- |
| Bulk | Common Crawl: WET for a cheap pre-filter, WARC HTML for pages that pass; host graph | Breadth | Monthly |
| Focused | Own crawler from sitemaps, RSS, high-yield hosts | Freshness for intent and news | Hourly–weekly |
| Partner | Publisher-pushed URLs (SDA) | Premium inventory | Near real-time |

- **Frontier priority:** host segment yield × change rate × campaign demand × link authority.
- **Politeness:** cached robots.txt (refreshed daily), crawl-delay, default 1 request/s per host, back-off on 429/5xx, identifying user agent, deny list.
- **Fetch:** plain HTTP; headless rendering only for thin single-page-app hosts (capped).
- **Extract:** main content, language, page type, date, schema.org; strip hidden text and comments.
- **Dedupe:** exact hash + MinHash/SimHash; classification cached by content hash.

## 4. Classification cascade

1. **Page profile (once per page):** a small LLM writes a summary, entities, CT 3.1 categories, page type, commercial-intent level and suitability flags.
2. **Candidate retrieval:** embed the profile; match against ACS embeddings; **leaf segments only**, top 20, roll up to ancestors; track recall@20.
3. **Fast scorer:** a small classifier accepts clear positives and rejects clear negatives.
4. **LLM scorer:** uncertain band only → JSON `{score, mode_check, evidence_quote, matched_signals, violated_negatives}`.
5. **Evidence check:** code verifies `evidence_quote` appears word for word on the page, else the score is dropped and the pair flagged.
6. **Training loop:** only human-labelled or panel-judged labels train the fast scorer; a human-labelled holdout tracks drift.

**Calibration:** a per-mode isotonic map converts raw score → human-accept rate. Thresholds apply to calibrated scores. Re-fit on every model or prompt change.

Page text is always wrapped as untrusted data. Instructions inside it are never followed.

## 5. Judge design (LLM-as-judge)

| Judge | Grades | Output | Used for |
| --- | --- | --- | --- |
| Criteria judge | Draft ACS vs. its IAB node | 1–5 per criterion + critique | Gate before human approval |
| Classification judge | One page × segment | accept / reject / unsure + reasons | Daily QA, training-label filter |
| Pairwise judge | Spec A vs. B on pages where they **disagree** + random sample | Preferred version | Is a spec edit an improvement? |

**Criteria rubric (1–5, anchored at 1/3/5):** Fidelity · Boundary vs. siblings · Mode correctness · Signal specificity · Safety · Testability.

**Protocol rules**

- Different model family from the generator and the scorer.
- Evidence before verdict; quotes checked by code.
- Decomposed, anchored scales; no holistic 1–10.
- Blind to classifier score, model name and spec version.
- Pairwise runs twice with the order swapped; inconsistent = tie.
- Don't reward length; log length to detect verbosity bias.
- `unsure` allowed, but report coverage beside κ and cap unsure at 10%.
- Panel of 3 for gating decisions.
- Frozen and versioned; re-calibrated on any change.

**Meta-evaluation:** ~3,000 double-labelled items, stratified by mode, rich in hard negatives. Human-human agreement sets the ceiling. κ is reported per mode and branch with confidence intervals. 1% of verdicts are human re-checked weekly.

## 6. Data model

| Entity | Key fields | Store |
| --- | --- | --- |
| `taxonomy_node` | node_id, taxonomy, version, parent_id, path, sensitivity | Postgres |
| `acs_spec` | spec_id, node_id, version, json, status, judge_scores, approved_by | Postgres (immutable) |
| `url` | url_hash, canonical_url, host, last/next_fetch, priority, robots_state | KV (frontier) |
| `page_snapshot` | content_hash, url_hash, fetched_at, lang, page_type, text_ref, profile_json | Object storage + lakehouse |
| `page_embedding` | content_hash, vector, model_version | Vector index |
| `page_segment_score` | content_hash, spec_id, stage, score, evidence_quote, model_version, prompt_version | Lakehouse |
| `judge_verdict` | item_id, judge_id, verdict, criteria_scores, rationale, human_label | Lakehouse |
| `audience` | segment_id, build_id, spec_id, urls, domain roll-up, volume, freshness | Lakehouse + serving KV |

## 7. Audience build, serving, activation

- **Daily build:** score ≥ threshold, within freshness, suitable → roll up to section and domain (list a domain only if ≥ N qualifying pages *and* ≥ X% of its pages; N and X are set in Phase 0).
- **Topic index:** (domain's share of pages in segment ÷ share across all crawled pages) × 100, with a minimum page count. This index is about **content**, not people. A people-based index would need panel or clean-room partners, not an ID graph.
- **Outputs:** URL and domain lists; CT 3.1 IDs (`site.content.cat` + `cattax`); SDA audience IDs; lookup API; deal IDs.
- **Lookup:** normalise → hash → KV → response; on a miss, domain fallback + priority crawl. Never blocks on an LLM.

## 8. Technology defaults (production)

Spark or Ray on object storage · StormCrawler or Scrapy · Kafka · Iceberg + Trino · FAISS or ScaNN · fine-tuned small encoder on GPU · frontier LLM via batch API · judges from a different model family · Airflow or Dagster · Aerospike or Redis + Kubernetes · internal analyst UI.

## 9. Cost model

```
Monthly cost ≈ F·c_fetch + PΔ·(c_profile + K·c_fast) + PΔ·u·c_large + J·c_judge
```

F = pages fetched · PΔ = new or changed pages · K = candidates per page (20) · u = uncertain share · J = judge calls. **u is the main lever.**

## 10. Observability, security, failure modes

- **Dashboards:** crawl and robots blocks, cascade funnel, u over time, per-segment precision, κ, freshness, cost per 1k pages.
- **Alerts:** segment volume ±30%, evidence-check failures rising, κ below threshold, robots.txt changes.
- **Failures:** LLM outage → serve last build, pairs wait. Regression → meta-eval blocks the rollout. Taxonomy break → dual IDs. Spam/MFA → domain quality score. Injection → drop the score, flag the host.

---

# Part 3 — LLM-as-Judge Review (summary)

**Verdict:** approve with required changes. The design is sound. The weak spot was *measurement*. The review used a fixed rubric, an anchored 1–5 scale, evidence before score, severity ratings and an adversarial stance. **Caveat:** the same model wrote and reviewed these documents (self-preference bias), so get an independent review from a different model family and from a human.

**Findings and status**

| # | Sev | Finding | Fix | Status |
| --- | --- | --- | --- | --- |
| P1 | High | Recall measured on pages our own retrieval found (circular) | Independent positives | Applied |
| P2 | High | Per-segment precision claim had no sample-size plan | Lower 95% bound ≥ 75% on ≥ 100 labels | Applied |
| P3 | High | PRD and Architecture disagreed on sensitive classes | none / restricted / blocked defined once | Applied |
| P4 | Med | Demographic affinity unmeasurable from content | Out of MVP; panel validation | Applied |
| P5 | Med | Lookup latency conflicted with serving design | Bid-time lookup vs. async classify | Applied |
| P6 | Med | "Reach" undefined | Page and domain counts until an SSP partner | **Open** |
| P7 | Med | 1B English pages ≠ one Common Crawl archive | Multi-archive union | Applied |
| P8 | Med | Archive pages may violate today's robots.txt | Re-check current robots.txt | Applied |
| P9 | Low | No market or pricing note | Add before investment | **Open** |
| A1 | High | Unchecked LLM labels trained the fast scorer | Verified labels only + holdout | Applied |
| A2 | High | Raw LLM scores used as probabilities | Isotonic calibration per mode | Applied |
| A3 | Med | WET lacks HTML structure | WET pre-filter, WARC extraction | Applied |
| A4 | Med | Top-20 retrieval vs. hierarchy | Leaf-only + roll-up + recall@20 | Applied |
| A5 | Med | Judge can game κ by abstaining | Coverage reported, unsure ≤ 10% | Applied |
| A6 | Med | Pairwise test set biased to the new spec | Disagreement set + random sample | Applied |
| A7 | Med | Spec generator optimised toward the judge (Goodhart) | Quarterly check vs. measured precision | Applied |
| A8 | Low | Fetch volume conflated with changed pages | Separate F | Applied |
| A9 | Low | Roll-up N and X% undefined | Set in Phase 0 | **Open** |

**Judge-principle audit, still partial:** rubric anchors not yet written (2 worked examples each); verbosity-bias control is log-only; adversarial robustness needs injection test pages in the meta-eval.

---

# Part 4 — Cost estimates

## Production (right-sized), indicative

Scope: only domains with ads.txt (>1M). The top 50k domains get page-level coverage; the long tail is sampled at ~200 pages/domain, refreshed quarterly. That gives ~120M pages scored per month and ~1,000 launched segments.

| Item | $/month |
| --- | --- |
| Page profiling (Haiku 5.5 batch: $0.05 / $0.25 per M tokens) | ~17k |
| Embeddings + fast scorer (self-hosted H100 ≈ $3/h) | ~4k |
| LLM scoring of uncertain 10% (Haiku; Sonnet 5.5 batch $1 / $5 for the hardest 2%) | ~15k |
| Judges (~260k calls) | ~3k |
| Human labels (20–30k at $0.50–1.00, assumption) | ~20k |
| Crawl and extraction | ~12k |
| Storage + vector index | ~5k |
| Serving | 10–20k |
| Platform | ~10k |
| **Infra + LLM + labels** | **~95–110k** |
| Run team (6–8 FTE) | 120–165k |
| **All-in** | **~215–275k** |

Build to GA (~12 months): ~$2.7–3.8M (people $2.0–2.8M, compute $0.5–0.7M, labels $0.08–0.16M, legal $0.10–0.15M).
Without right-sizing, LLM scoring alone is ~$230k/month.

## Learning version

About $0 beyond Claude Pro. Optionally $2–5 of API credit for one batch judge run.

---

# Part 5 — Learning build plan (Claude Pro) ← **we are here**

**Goal:** a working mini version in **8 weeks at 5–8 h/week, $0 beyond Pro**.

- **Claude Code (Pro):** writes and reviews code, drafts specs, judges small samples.
- **Local open-weight model (Ollama):** bulk page classification. It is a different family from the Claude judge, so it doubles as the self-preference safeguard.
- **You:** human labels (ground truth).

## How Pro capacity is used

Pro includes Claude Code but **not** API usage. Chat and Claude Code share the same limits (a five-hour session limit and a weekly limit).

| Job | Who | Why |
| --- | --- | --- |
| Scaffold, write, debug code | Claude Code | Highest learning value per token |
| Draft 30 specs, run criteria judge | Claude Code / chat | Small, within limits |
| Profile and score 20–30k pages | Local model via Ollama | Thousands of calls, must be free |
| Embeddings and retrieval | sentence-transformers + FAISS (CPU) | Free |
| Classification judge (400 items) | Claude Code, batches of ~50 | Different family from the scorer |
| Ground-truth labels | You | The yardstick |

**Rules**

- ≤ 2 focused Claude Code sessions/week (week 7 excepted), each started from `TODO.md`.
- Keep `CLAUDE.md` current so Claude doesn't re-learn the repo.
- Claude writes scripts; **you run them locally**. Don't paste large data into chat.
- **Never set `ANTHROPIC_API_KEY`** unless you intend to pay. If it is set, Claude Code uses it and bills the API instead of your subscription.
- Hit a usage warning? Move the task to next week.

## Scope

- **30 segments:** two Purchase Intent branches (for example, Automotive and Travel) + ~8 Interest segments, siblings included.
- **20–30k pages** from a few Common Crawl WET files, allowlist of ~300 domains. **No-GPU machine: start with 10–15k pages and a 3–4B local model.**
- **400 hand-labelled pairs**, ≥ 100 hard negatives.
- No demographic or sensitive segments.

## Local stack

| Layer | Tool |
| --- | --- |
| Env | Python 3.11+, `uv`, git |
| Corpus | `warcio`, `trafilatura`, `datasketch` |
| Storage | Parquet + DuckDB |
| Retrieval | `sentence-transformers` + FAISS |
| Local LLM | Ollama, ~7–8B instruct model, JSON mode |
| Metrics | `scikit-learn` (isotonic, Cohen's κ) |
| UI | Streamlit |

Hardware: 16 GB RAM laptop. Apple Silicon or an NVIDIA GPU helps. **This build: Windows/Linux, no GPU**, so overnight jobs use fewer pages and a smaller model.

## Proposed repo layout

```
iab-contextual/
├── CLAUDE.md            # project context for Claude Code
├── TODO.md              # next tasks; each session starts here
├── PROJECT.md           # this file
├── pyproject.toml
├── data/
│   ├── raw/             # IAB taxonomy files, WET files (gitignored)
│   ├── interim/         # parquet intermediates (gitignored)
│   └── segments.csv     # your 30 chosen segments
├── specs/               # ACS JSON files, one per segment, versioned
├── src/iabctx/
│   ├── taxonomy.py      # load + normalise taxonomies
│   ├── specs.py         # ACS schema + validation
│   ├── corpus.py        # WET streaming, filtering, dedupe
│   ├── profile.py       # local-LLM page profiles
│   ├── retrieve.py      # embeddings + FAISS
│   ├── score.py         # scorer + evidence check + calibration
│   ├── judge.py         # judge prompts + parsing
│   └── audience.py      # roll-up + topic index
├── eval/
│   ├── labels.parquet   # your ground truth
│   └── report.md        # metrics per stage
├── notes/               # what you learned, judge observations
└── app/                 # Streamlit: labeller + explorer
```

## Roadmap

```mermaid
flowchart LR
  W12["Weeks 1–2 · Specs<br/>repo, CLAUDE.md<br/>taxonomy loaded<br/>30 specs + criteria judge"] -->|"Gate A: 30 specs edited and approved by you"| W34
  W34["Weeks 3–4 · Data<br/>20–30k pages<br/>labelling app<br/>400 hand labels"] -->|"Gate B: 400 labels + self-agreement check"| W56
  W56["Weeks 5–6 · Cascade<br/>local profiles, FAISS<br/>scorer + evidence<br/>calibration"] -->|"Gate C: precision and recall per stage"| W78
  W78["Weeks 7–8 · Judge<br/>Claude judge, κ<br/>bias experiments<br/>domain index, Streamlit"]
```

## Week-by-week checklist

**Week 1: Setup and taxonomy**
- [ ] Install Claude Code, sign in with Pro, confirm no `ANTHROPIC_API_KEY` is set
- [ ] Claude Code: scaffold the repo, `CLAUDE.md`, `TODO.md`
- [ ] Claude Code: loader for Audience 1.1 and Content 3.1 → Parquet
- [ ] You: pick 30 segments → `data/segments.csv`

**Week 2: Criteria specs**
- [ ] ACS JSON schema + validator
- [ ] Claude drafts 30 specs (sibling negatives, hard negatives)
- [ ] Criteria judge (6 criteria) → scores saved
- [ ] You edit specs; log judge hits and misses → `notes/criteria-judge.md`

**Week 3: Corpus**
- [ ] Script: stream WET → English + allowlist → extract → dedupe
- [ ] Run overnight → `pages.parquet` (20–30k)
- [ ] DuckDB sanity checks

**Week 4: Your labels (most important)**
- [ ] Streamlit labeller (accept / reject / unsure)
- [ ] Label 400 pairs, ≥ 100 hard negatives
- [ ] Blind re-label of 50 → self-agreement = judge ceiling

**Week 5: Cascade part 1**
- [ ] Local-model page profiles (JSON), overnight
- [ ] Embeddings + FAISS top-k
- [ ] recall@10 and @20 on labels; choose k

**Week 6: Cascade part 2**
- [ ] Local scorer + `evidence_quote` + word-for-word check
- [ ] Isotonic calibration (fit on half, test on half)
- [ ] Precision and recall per stage and segment → `eval/report.md`

**Week 7: LLM-as-judge (Pro-heavy)**
- [ ] Judge prompt (evidence first; page text ≤ ~600 tokens)
- [ ] Run on 400 pairs in batches of ~50 over 3–4 days
- [ ] κ + unsure rate vs. your labels
- [ ] Bias experiments: order swap, filler padding, planted instruction

**Week 8: Audiences and write-up**
- [ ] Domain roll-up + topic index (min page count)
- [ ] Streamlit explorer
- [ ] README or blog: architecture, metrics, judge findings, what changes at scale

## Pro load by week

| Week | Sessions | Load |
| --- | --- | --- |
| 1 | 2 | Light |
| 2 | 2 + chat | Medium |
| 3 | 1–2 | Light |
| 4 | 1 | Light |
| 5 | 2 | Medium |
| 6 | 2 | Medium |
| 7 | 3–4 short runs | **Heavy** |
| 8 | 2 | Light |

Week 7 fallback: judge 200 pairs, or ~$1–2 via the Sonnet 5.5 Batch API.

## Done when the repo shows

1. 30 versioned specs + criteria-judge scores + your edits
2. 400-pair evaluation set + self-agreement
3. Precision and recall per cascade stage, before and after calibration
4. Judge κ, unsure rate, 3 bias experiments
5. Streamlit explorer (segment → domains, index, evidence)
6. Write-up comparing your findings with Part 3

**Stretch:** polite crawler for 2–3 news domains · pairwise spec judge · distilled scorer · swap the local model family and compare κ.

---

## Sources

- [IAB Tech Lab Audience Taxonomy](https://iabtechlab.com/standards/audience-taxonomy/)
- [IAB Tech Lab Content Taxonomy](https://iabtechlab.com/standards/content-taxonomy/)
- [IAB Taxonomies on GitHub](https://github.com/InteractiveAdvertisingBureau/Taxonomies)
- [Common Crawl blog (archive sizes)](https://commoncrawl.org/blog)
- [Claude API pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- [What is the Pro plan?](https://support.claude.com/en/articles/8325606-what-is-the-pro-plan)
- [Use Claude Code with your Pro or Max plan](https://support.claude.com/en/articles/11145838-use-claude-code-with-your-pro-or-max-plan)
- Full editable version: [Contextual IAB Audience Extraction — PRD, Architecture & Review](https://claude.ai/artifact/WCmDPS5TTK2esG4Z7eieFW)

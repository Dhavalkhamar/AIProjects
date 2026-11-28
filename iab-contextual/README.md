# iab-contextual

A learning project. It turns [IAB Audience Taxonomy 1.1](https://iabtechlab.com/standards/audience-taxonomy/) segments into explicit "audience criteria specs", then finds web pages that match them, and measures how good the matching is with **LLM-as-judge**, calibrated against my own hand labels.

No user data and no cookies. It works on page content only.

- **Full design:** [`PROJECT.md`](PROJECT.md) (PRD, architecture, review, costs, 8-week plan)
- **Context for Claude Code:** [`CLAUDE.md`](CLAUDE.md)
- **What's next:** [`TODO.md`](TODO.md)

## Status

| Week | Focus | Status |
| --- | --- | --- |
| 1 | Setup, taxonomy loader, segment choice | In progress |
| 2 | Criteria specs + criteria judge | Not started |
| 3 | Corpus from Common Crawl | Not started |
| 4 | Hand labels | Not started |
| 5–6 | Classification cascade + calibration | Not started |
| 7 | LLM-as-judge experiments | Not started |
| 8 | Audiences, topic index, write-up | Not started |

## Setup (Windows or Linux, no GPU needed)

1. Install **Python 3.11+**, **git** and **[uv](https://docs.astral.sh/uv/)**.
2. Clone and install:
   ```bash
   git clone https://github.com/<you>/iab-contextual.git
   cd iab-contextual
   uv sync
   ```
3. Load the IAB taxonomies (downloads two small files from IAB Tech Lab's GitHub):
   ```bash
   uv run python -m iabctx.taxonomy
   ```
4. Check the chosen segments:
   ```bash
   uv run python -m iabctx.segments
   ```
5. Run the tests:
   ```bash
   uv run pytest -q
   ```

## Repo layout

```
src/iabctx/      library code (taxonomy, specs, corpus, scoring, judge, audiences)
data/            segments.csv is committed; raw/ and interim/ stay local (gitignored)
specs/           one Audience Criteria Spec (JSON) per segment
eval/            hand labels + metric reports
notes/           what I learned, judge observations
app/             Streamlit labeller and explorer
tests/           unit tests with small fixtures
```

## Data and licences

- IAB taxonomies come from [InteractiveAdvertisingBureau/Taxonomies](https://github.com/InteractiveAdvertisingBureau/Taxonomies), pinned to a commit in `src/iabctx/taxonomy.py`.
- Web pages (from Week 3) come from [Common Crawl](https://commoncrawl.org/). Page text is kept locally for classification and is never committed or republished.

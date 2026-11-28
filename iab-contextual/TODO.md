# TODO

Work top-down. Each Claude Code session starts from the first unchecked item.

## Week 1: Setup and taxonomy

- [x] Repo scaffold, `CLAUDE.md`, `TODO.md`, `PROJECT.md`
- [x] Taxonomy loader: Audience 1.1 + Content 3.1 → Parquet (`uv run python -m iabctx.taxonomy`)
- [x] Draft 30 segments in `data/segments.csv` + validator (`uv run python -m iabctx.segments`)
- [ ] **You:** install Python 3.11+, git and uv; clone the repo; run `uv sync`, the loader and `uv run pytest -q`
- [ ] **You:** install Claude Code, sign in with Pro, confirm `ANTHROPIC_API_KEY` is **not** set
- [ ] **You:** review `data/segments.csv`: swap any segment you don't care about (keep the boundary pairs), then re-run the validator
- [ ] **You:** install Ollama and pull a small (3–4B) instruct model; check it answers in JSON mode (needed from Week 5, but test the install now)
- [ ] Explore with DuckDB: how many Purchase Intent vs. Interest leaves? Which leaf names appear under more than one parent? Note findings in `notes/week1.md`

## Week 2: Criteria specs (preview)

- [ ] ACS JSON schema (`src/iabctx/specs.py`) + validator (add `jsonschema`)
- [ ] Draft 30 specs in `specs/` (Claude), including sibling negatives and hard negatives
- [ ] Criteria judge (6-criterion rubric) → scores saved next to each spec
- [ ] You edit the specs; log judge hits and misses → `notes/criteria-judge.md`

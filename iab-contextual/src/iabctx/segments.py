"""Validate data/segments.csv against the loaded Audience 1.1 taxonomy.

Run:  uv run python -m iabctx.segments

Checks that every chosen segment:
  * exists in Audience 1.1 and is a leaf,
  * is not Demographic (affinity is out of scope, see PROJECT.md PRD section 2),
  * has a path that matches the taxonomy (catches typos and stale IDs).
Then prints the list grouped by boundary group, so you can see the hard pairs.
"""

from __future__ import annotations

import sys

import pandas as pd

from iabctx.taxonomy import INTERIM_DIR, ROOT

SEGMENTS_CSV = ROOT / "data" / "segments.csv"


def validate() -> pd.DataFrame:
    tax_path = INTERIM_DIR / "audience_1_1.parquet"
    if not tax_path.exists():
        sys.exit("Taxonomy not loaded yet. Run: uv run python -m iabctx.taxonomy")

    tax = pd.read_parquet(tax_path).set_index("node_id")
    seg = pd.read_csv(SEGMENTS_CSV, dtype=str).fillna("")

    errors = []
    for _, s in seg.iterrows():
        sid = s["segment_id"]
        if sid not in tax.index:
            errors.append(f"{sid}: not in Audience 1.1")
            continue
        node = tax.loc[sid]
        if not node["is_leaf"]:
            errors.append(f"{sid}: not a leaf ({node['path']})")
        if node["branch"] == "Demographic":
            errors.append(f"{sid}: Demographic segments are out of scope")
        if s["path"] and s["path"] != node["path"]:
            errors.append(f"{sid}: path mismatch\n   csv: {s['path']}\n   tax: {node['path']}")

    dupes = seg["segment_id"][seg["segment_id"].duplicated()].tolist()
    if dupes:
        errors.append(f"duplicate segment_ids: {dupes}")

    if errors:
        print("Problems in data/segments.csv:\n- " + "\n- ".join(errors))
        sys.exit(1)

    print(f"OK: {len(seg)} segments ({seg['mode'].value_counts().to_dict()})\n")
    for group, rows in seg.groupby("boundary_group"):
        print(f"[{group}]")
        for _, r in rows.iterrows():
            print(f"  {r['segment_id']:>5}  {r['path']}")
    return seg


if __name__ == "__main__":
    validate()

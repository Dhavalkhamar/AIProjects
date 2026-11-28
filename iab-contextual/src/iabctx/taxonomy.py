"""Load the official IAB Tech Lab taxonomies into tidy Parquet tables.

Run:  uv run python -m iabctx.taxonomy

Downloads Audience Taxonomy 1.1 and Content Taxonomy 3.1 from the IAB Tech Lab
GitHub repo, pinned to a commit so results are reproducible, then writes:

    data/raw/audience_1_1.tsv, data/raw/content_3_1.tsv      (as downloaded)
    data/interim/audience_1_1.parquet                         (one row per node)
    data/interim/content_3_1.parquet

Quirks handled (the files are hand-maintained spreadsheets):
  * Audience 1.1 has an empty first column and Windows line endings.
  * Content 3.1 has TWO header rows (a group header, then the real one).
  * The "Condensed Name" column drops middle tiers, so "New Vehicles > SUV" and
    "Pre-Owned Vehicles > SUV" look identical. We rebuild the full path from
    the parent chain instead.
"""

from __future__ import annotations

import csv
import io
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

# Pinned commit of github.com/InteractiveAdvertisingBureau/Taxonomies.
# Bump deliberately, then re-run and diff the outputs.
IAB_COMMIT = "0fa1a8b3d7b6a94d245ee858d936dcfe021ca2c5"
RAW_BASE = f"https://raw.githubusercontent.com/InteractiveAdvertisingBureau/Taxonomies/{IAB_COMMIT}/"

FILES = {
    "audience_1_1": "Audience Taxonomies/Audience Taxonomy 1.1.tsv",
    "content_3_1": "Content Taxonomies/Content Taxonomy 3.1.tsv",
}

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
INTERIM_DIR = ROOT / "data" / "interim"

# Branch name in the file -> inference mode used by our specs (PROJECT.md, PRD section 4).
MODE_BY_BRANCH = {
    "Purchase Intent": "intent",
    "Interest": "topical",
    "Demographic": "affinity",
}


def download(name: str, force: bool = False) -> Path:
    """Download one taxonomy file into data/raw/ (skipped if already there)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    dest = RAW_DIR / f"{name}.tsv"
    if dest.exists() and not force:
        return dest
    url = RAW_BASE + urllib.parse.quote(FILES[name])
    with urllib.request.urlopen(url, timeout=60) as resp:  # noqa: S310 (fixed, trusted URL)
        dest.write_bytes(resp.read())
    return dest


def _read_rows(path: Path) -> list[list[str]]:
    text = path.read_text(encoding="utf-8-sig")
    return list(csv.reader(io.StringIO(text), delimiter="\t"))


def _full_paths(df: pd.DataFrame, name_col: str) -> pd.Series:
    """Rebuild 'A > B > C' paths by walking parent IDs (the condensed names drop tiers)."""
    names = dict(zip(df["node_id"], df[name_col]))
    parents = dict(zip(df["node_id"], df["parent_id"]))

    def path(node: str) -> str:
        parts, seen = [], set()
        while node and node not in seen:
            seen.add(node)
            parts.append(names[node])
            node = parents.get(node, "")
        return " > ".join(reversed(parts))

    return df["node_id"].map(path)


def _add_tree_columns(df: pd.DataFrame) -> pd.DataFrame:
    parent_ids = set(df["parent_id"]) - {""}
    df["is_leaf"] = ~df["node_id"].isin(parent_ids)
    df["depth"] = df["path"].str.count(" > ") + 1
    return df


def parse_audience(path: Path) -> pd.DataFrame:
    rows = _read_rows(path)
    header = [h.strip() for h in rows[0]]
    idx = {h: i for i, h in enumerate(header)}
    tier_cols = [c for c in header if c.startswith("Tier ")]

    records = []
    for r in rows[1:]:
        r = r + [""] * (len(header) - len(r))
        node_id = r[idx["Unique ID"]].strip()
        if not node_id:
            continue
        tiers = [r[idx[c]].strip() for c in tier_cols]
        tiers = [t for t in tiers if t]
        records.append(
            {
                "node_id": node_id,
                "parent_id": r[idx["Parent ID"]].strip(),
                # Last non-empty tier is this node's own name ("Purchase Intent*" -> "Purchase Intent").
                "name": (tiers[-1] if tiers else r[idx["Condensed Name (1st, 2nd, Last Tier)"]].strip()).rstrip("*").strip(),
                "branch": tiers[0].rstrip("*").strip() if tiers else "",
                "extension_notes": r[idx["*Extension Notes"]].strip() if "*Extension Notes" in idx else "",
            }
        )

    df = pd.DataFrame.from_records(records)
    df["path"] = _full_paths(df, "name")
    df["mode"] = df["branch"].map(MODE_BY_BRANCH).fillna("unknown")
    df["taxonomy"] = "audience-1.1"
    return _add_tree_columns(df)


def parse_content(path: Path) -> pd.DataFrame:
    rows = _read_rows(path)
    # Find the real header row (the one that starts with "Unique ID").
    start = next(i for i, r in enumerate(rows) if r and r[0].strip() == "Unique ID")
    records = []
    for r in rows[start + 1 :]:
        if not r or not r[0].strip():
            continue
        records.append({"node_id": r[0].strip(), "parent_id": r[1].strip(), "name": r[2].strip()})

    df = pd.DataFrame.from_records(records)
    df["path"] = _full_paths(df, "name")
    df["taxonomy"] = "content-3.1"
    return _add_tree_columns(df)


def main(force: bool = False) -> None:
    INTERIM_DIR.mkdir(parents=True, exist_ok=True)

    aud = parse_audience(download("audience_1_1", force))
    aud.to_parquet(INTERIM_DIR / "audience_1_1.parquet", index=False)

    con = parse_content(download("content_3_1", force))
    con.to_parquet(INTERIM_DIR / "content_3_1.parquet", index=False)

    print(f"Audience 1.1: {len(aud):,} nodes, {int(aud['is_leaf'].sum()):,} leaves")
    print(aud.groupby("branch").size().rename("nodes").to_string())
    print(f"\nContent 3.1:  {len(con):,} nodes, {int(con['is_leaf'].sum()):,} leaves")
    print(f"\nWrote {INTERIM_DIR.relative_to(ROOT)}/audience_1_1.parquet and content_3_1.parquet")


if __name__ == "__main__":
    main(force="--force" in sys.argv)

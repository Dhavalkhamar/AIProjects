"""Parser tests against tiny fixtures that reproduce the real files' quirks."""

from pathlib import Path

from iabctx.taxonomy import parse_audience, parse_content

FIX = Path(__file__).parent / "fixtures"


def test_audience_full_path_keeps_middle_tier():
    df = parse_audience(FIX / "audience_sample.tsv").set_index("node_id")
    # Condensed names would make these two identical; full paths must differ.
    assert df.loc["810", "path"] == "Purchase Intent > Automotive Ownership > New Vehicles > SUV"
    assert df.loc["833", "path"] == "Purchase Intent > Automotive Ownership > Pre-Owned Vehicles > SUV"


def test_audience_branch_mode_and_leaves():
    df = parse_audience(FIX / "audience_sample.tsv").set_index("node_id")
    assert df.loc["810", "branch"] == "Purchase Intent"
    assert df.loc["810", "mode"] == "intent"
    assert df.loc["253", "mode"] == "topical"
    assert bool(df.loc["810", "is_leaf"]) is True
    assert bool(df.loc["806", "is_leaf"]) is False


def test_content_skips_group_header_row():
    df = parse_content(FIX / "content_sample.tsv").set_index("node_id")
    assert df.loc["151", "path"] == "Attractions > Amusement and Theme Parks"
    assert len(df) == 2

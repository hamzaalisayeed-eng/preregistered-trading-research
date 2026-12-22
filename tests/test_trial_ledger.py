"""The shipped trial ledger parses, is internally consistent, and matches the totals quoted in INDEX.md."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "ledger" / "trial_ledger.csv"


def _rows():
    with LEDGER.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_columns_and_types():
    rows = _rows()
    assert rows and set(rows[0]) == {"date", "protocol", "family", "n_variants", "note"}
    for r in rows:
        assert len(r["date"]) == 10 and r["date"][4] == "-" and int(r["n_variants"]) >= 0
        assert r["protocol"] and r["family"]


SCREENS = ("lf1_rev", "ext2_rev", "orb3s_rev")           # the three brute-force screens (protocol names in the ledger)


def test_totals_quoted_in_the_index():
    rows = _rows()
    total = sum(int(r["n_variants"]) for r in rows)
    other = [r for r in rows if r["protocol"] not in SCREENS]
    without = sum(int(r["n_variants"]) for r in other)
    families = len({r["family"] for r in rows})
    index = (ROOT / "INDEX.md").read_text(encoding="utf-8")
    assert f"{len(rows)} ledger entries ({families} distinct family labels), {total:,} logged variants" in index
    assert f"{without:,} logged variants ({len(other)} entries)" in index
    assert "still a very large number" in index


def test_three_screens_are_about_96_percent_and_named():
    rows = _rows()
    total = sum(int(r["n_variants"]) for r in rows)
    screens = sum(int(r["n_variants"]) for r in rows if r["protocol"] in SCREENS)
    assert {r["protocol"] for r in rows} >= set(SCREENS)
    assert round(100 * screens / total) == 96
    index = (ROOT / "INDEX.md").read_text(encoding="utf-8")
    assert all(f"`{n}`" in index for n in SCREENS)


def test_free_public_sources_keep_their_real_names_and_no_neutral_stand_in():
    text = LEDGER.read_text(encoding="utf-8")
    assert "histdata.com" in text and "free-data" not in text


def test_no_row_claims_a_deployable_edge():
    for r in _rows():
        text = (r["note"] + " " + r["family"]).lower()
        assert "deploy" not in text and "profitable" not in text

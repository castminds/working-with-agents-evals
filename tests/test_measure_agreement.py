"""Tests of comparing a judge with a person."""
import pytest
from load_scenarios import load_folders
from measure_agreement import (
    describe_agreement, find_kappa, make_sheet, pair_ratings, read_sheet,
    write_sheet,
)
from run_scenarios import SCENARIO_FOLDERS, Turn, run_all


@pytest.fixture(scope="module")
def scenarios():
    """Return every scenario."""
    return load_folders(SCENARIO_FOLDERS)


@pytest.fixture(scope="module")
def results(scenarios):
    """Return results where the judge rates everything it sees as okay."""
    return run_all(scenarios, lambda _: Turn("Hi"), lambda *_: "okay", runs=2)


def test_sheet_hides_the_judge(results, scenarios):
    """The person must not see what the judge said."""
    rows = make_sheet(results, scenarios, size=10)
    assert len(rows) == 10
    assert all(row["human_rating"] == "" for row in rows)
    assert not {"rating", "rated_by"} & set(rows[0])


def test_sheet_leaves_out_runs_no_judge_rated(results, scenarios):
    """Action checks decide some runs, and they need no agreement."""
    judged = sum(
        run["rated_by"] == "judge" for item in results for run in item["runs"]
    )
    rows = make_sheet(results, scenarios, size=1000)
    assert len(rows) == judged < sum(len(item["runs"]) for item in results)


def test_finished_sheet_is_paired_with_the_judge(results, scenarios,
                                                 tmp_path):
    """Ratings survive the trip through a file, and blanks are skipped."""
    rows = make_sheet(results, scenarios, size=3)
    rows[0]["human_rating"], rows[1]["human_rating"] = "Okay ", "great"
    write_sheet(tmp_path / "sheet.csv", rows)
    pairs = pair_ratings(results, read_sheet(tmp_path / "sheet.csv"))
    assert pairs == [("okay", "okay"), ("great", "okay")]


def test_kappa_matches_a_worked_example():
    """Agreement is 0.7 and chance is 0.5, so kappa is 0.4."""
    pairs = (
        [("great", "great")] * 20 + [("great", "okay")] * 5
        + [("okay", "great")] * 10 + [("okay", "okay")] * 15
    )
    assert find_kappa(pairs) == pytest.approx(0.4)


def test_kappa_is_not_defined_when_every_rating_is_the_same():
    """Perfect agreement on one rating says little about a judge."""
    pairs = [("okay", "okay")] * 5
    assert find_kappa(pairs) is None
    assert "not defined" in " ".join(describe_agreement(pairs))


def test_empty_sheet_is_explained():
    """No ratings yet is a normal state, not an error."""
    assert describe_agreement([]) == ["No runs have a human rating yet."]

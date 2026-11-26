"""Tests for src/ratings.py: the scale column, saving rows and per-scale summaries.

tmp_path is a pytest feature: a fresh empty folder for each test, deleted later,
so these tests never touch the real data/ratings.csv.
"""

import csv
from datetime import datetime

import pandas as pd
import pytest

import ratings

CONTEXT = {"temp_c": 18, "raining": False, "occasion": "daily", "style": 2,
           "layers": "Let the weather decide", "colour": "no preference", "round": 0}
OLD_HEADER = ratings.HEADER[:-1]          # the header before `scale` existed
NOW = datetime(2026, 11, 26, 12, 0, 0)


def read_rows(path):
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.reader(file))


def write_rows(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows(rows)


# ---- labels and rows
def test_three_point_labels():
    assert [ratings.label(s, 3) for s in (1, 2, 3)] == ["bad", "meh", "awesome"]


def test_row_ends_with_score_and_scale():
    row = ratings.make_row(3, 3, ["top", "jeans"], CONTEXT, now=NOW)
    assert row[-3:] == ["top | jeans", 3, 3]
    assert len(row) == len(ratings.HEADER)


def test_impossible_scores_are_refused():
    for score, scale in ((4, 3), (0, 3), (6, 5), (3, 4)):
        with pytest.raises(ValueError):
            ratings.make_row(score, scale, ["top"], CONTEXT)


# ---- saving
def test_new_file_gets_the_new_header(tmp_path):
    path = tmp_path / "r.csv"
    ratings.append_row(path, ratings.make_row(2, 3, ["top"], CONTEXT, now=NOW))
    rows = read_rows(path)
    assert rows[0] == ratings.HEADER and rows[1][-2:] == ["2", "3"]


def test_old_format_file_is_not_written_to(tmp_path):
    path = tmp_path / "r.csv"
    write_rows(path, [OLD_HEADER])
    with pytest.raises(ValueError):
        ratings.append_row(path, ratings.make_row(2, 3, ["top"], CONTEXT, now=NOW))
    assert read_rows(path) == [OLD_HEADER]          # file left exactly as it was


# ---- the one-time upgrade
def test_upgrade_marks_old_rows_as_5_and_keeps_scores(tmp_path):
    path = tmp_path / "r.csv"
    old_row = ["2026-10-13T12:46:39", "18", "False", "daily", "2", "x", "y", "0", "a | b", "4"]
    write_rows(path, [OLD_HEADER, old_row])
    assert ratings.add_scale_column(path) == 1
    assert read_rows(path) == [ratings.HEADER, old_row + ["5"]]


def test_upgrade_twice_changes_nothing(tmp_path):
    path = tmp_path / "r.csv"
    write_rows(path, [OLD_HEADER, ["t", "1", "False", "daily", "1", "x", "y", "0", "a", "3"]])
    ratings.add_scale_column(path)
    before = path.read_bytes()
    assert ratings.add_scale_column(path) == 0
    assert path.read_bytes() == before


# ---- summaries never mix scales
def test_summary_keeps_scales_apart():
    table = pd.DataFrame({"score": [5, 5, 1, 3], "scale": [5, 5, 3, 3]})
    summary = ratings.summarise(table)
    assert summary == {5: {"count": 2, "mean": 5.0}, 3: {"count": 2, "mean": 2.0}}
    # the pooled average would be 3.5, which is meaningless; it must not appear
    assert all(stats["mean"] != 3.5 for stats in summary.values())

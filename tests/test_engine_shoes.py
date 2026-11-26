"""Shoes are optional: if no shoe fits, looks are built without shoes and a note says why."""

import pandas as pd

from engine import build_outfits


def closet(shoes):
    rows = [("tee", "base", 1, "all"), ("jeans", "bottom", 1, "all")] + shoes
    return pd.DataFrame([{"name": n, "slot": s, "daily": d, "formal": 0, "party": 0, "date": 0,
                          "sport": 0, "formality": 1, "warmth": 2, "color": "black",
                          "season": season} for n, s, d, season in rows])


def test_shoe_is_used_when_one_fits():
    outfits, missing = build_outfits(closet([("white sneakers", "shoes", 1, "all")]), 25, "daily")
    assert missing is None and outfits == [("tee", "jeans", "white sneakers")]


def test_no_shoe_for_the_occasion_gives_looks_without_shoes_and_a_note():
    notes = []
    cat = closet([("white sneakers", "shoes", 0, "all")])        # not labelled daily
    outfits, missing = build_outfits(cat, 25, "daily", notes=notes)
    assert missing is None and outfits == [("tee", "jeans")]
    assert "labelled 'daily'" in notes[0]


def test_only_rain_boots_on_a_dry_day_gives_a_weather_note():
    notes = []
    cat = closet([("black rain boots", "shoes", 1, "all")])
    outfits, missing = build_outfits(cat, 15, "daily", is_raining=False, notes=notes)
    assert outfits == [("tee", "jeans")]
    assert "weather" in notes[0]


def test_rain_boots_are_used_in_the_rain():
    cat = closet([("black rain boots", "shoes", 1, "all")])
    outfits, _ = build_outfits(cat, 25, "daily", is_raining=True)
    assert outfits == [("tee", "jeans", "black rain boots")]


def test_closet_without_any_shoes_is_unchanged():
    notes = []
    outfits, missing = build_outfits(closet([]), 25, "daily", notes=notes)
    assert outfits == [("tee", "jeans")] and notes == []

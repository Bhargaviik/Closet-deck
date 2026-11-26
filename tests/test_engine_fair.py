"""Tests for the fair ranking and the thermal note in src/engine.py.

A tiny made-up closet: three tops, two jackets and three bottoms that are all equally
good (same formality, colour, warmth). Every outfit therefore gets the same score, which
is exactly the tie situation the fair ranking is meant to handle.
"""

import pandas as pd

from engine import (build_outfits, rank_outfits, rank_outfits_fair, outfit_parts,
                    thermal_note)


def closet(rows=None):
    rows = rows or [
        ("tee a", "base"), ("tee b", "base"), ("tee c", "base"),
        ("jacket a", "outer"), ("jacket b", "outer"), ("jacket c", "outer"),
        ("blue jeans", "bottom"), ("grey sweatpants", "bottom"), ("black yoga pants", "bottom"),
    ]
    return pd.DataFrame([{"name": n, "slot": s, "daily": 1, "formal": 0, "party": 0, "date": 0,
                          "sport": 0, "formality": 1, "warmth": 2, "color": "black",
                          "season": "all"} for n, s in rows])


def looks(catalogue, skip=0, seed="x"):
    outfits, missing = build_outfits(catalogue, 18, "daily")      # 18 C: top + jacket + bottom
    assert missing is None
    return [o for _, o in rank_outfits_fair(outfits, catalogue, 1, top=3, temp_c=18,
                                            skip=skip, seed=seed)]


def parts_of(catalogue, outfits, key):
    slot_of = dict(zip(catalogue["name"], catalogue["slot"]))
    return [outfit_parts(o, slot_of)[key] for o in outfits]


def test_old_ranking_shows_the_problem():
    # rank_outfits (unchanged) gives every look the first bottom of the catalogue
    cat = closet()
    outfits, _ = build_outfits(cat, 18, "daily")
    best = [o for _, o in rank_outfits(outfits, cat, 1, top=3, temp_c=18)]
    assert len(set(parts_of(cat, best, "bottom"))) == 1


def test_three_looks_differ_by_top_outer_and_bottom():
    cat = closet()
    best = looks(cat)
    for key in ("top", "outer", "bottom"):
        assert len(set(parts_of(cat, best, key))) == 3, key


def test_same_inputs_give_same_looks():
    assert looks(closet()) == looks(closet())


def test_catalogue_row_order_does_not_matter():
    cat = closet()
    reversed_cat = cat.iloc[::-1].reset_index(drop=True)
    # build_outfits lists items in a different order, but the chosen looks are the same
    assert sorted(looks(cat)) == sorted(looks(reversed_cat))


def test_later_rounds_show_new_outfits():
    cat = closet()
    first, second = looks(cat, skip=0), looks(cat, skip=1)
    assert not set(first) & set(second)


def test_better_outfit_still_wins_over_variety():
    cat = closet()
    # At 18 C the target average warmth is 1.8. A lighter tee c (warmth 1) brings its
    # outfits closer to that, so they score a little higher than all the others.
    cat.loc[cat["name"] == "tee c", "warmth"] = 1
    outfits, _ = build_outfits(cat, 18, "daily")
    best = rank_outfits_fair(outfits, cat, 1, top=3, temp_c=18, seed="x")
    assert best[0][1][0] == "tee c"


def test_small_closet_still_gets_three_looks():
    # only one bottom and one jacket: looks cannot all differ, so the rule relaxes
    cat = closet([("tee a", "base"), ("tee b", "base"), ("tee c", "base"),
                  ("jacket a", "outer"), ("blue jeans", "bottom")])
    assert len(looks(cat)) == 3


def test_thermal_note_only_for_pants_below_8_degrees():
    assert thermal_note(("tee a", "blue jeans"), 7) == "Cold day: wear a thermal under your pants."
    assert thermal_note(("tee a", "grey sweat flares"), 2) is not None
    assert thermal_note(("tee a", "blue jeans"), 8) is None                    # 8 C is not cold
    assert thermal_note(("tee a", "black mini skirt", "black leggings"), 3) is None

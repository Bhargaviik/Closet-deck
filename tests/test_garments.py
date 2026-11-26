"""Tests for src/garments.py (adding my own garments) and the suggestion rule in src/suggest.py.

No model is loaded here: suggest.suggested only looks at numbers, so it is fast to test.
tmp_path is an empty folder pytest makes for each test, so nothing real is touched.
"""

import io

import pandas as pd
import pytest
from PIL import Image

import garments
import suggest

CATALOGUE = pd.DataFrame([{"id": "001", "name": "black mini skirt", "slot": "bottom", "daily": 1,
                           "formal": 0, "party": 1, "date": 0, "sport": 0, "formality": 2,
                           "warmth": 1, "color": "black", "season": "all"}])


def row(item_id="u001", name="White Sneakers ", slot="shoes"):
    return garments.make_row(item_id, name, slot, ["daily", "sport"], 1, 2, "white", "all")


# ---- names
def test_names_are_cleaned_like_the_catalogue():
    assert garments.clean_name("  White   Leather Sneakers ") == "white leather sneakers"


def test_duplicate_names_are_refused_whatever_the_capitals():
    assert garments.name_problem("Black Mini  Skirt", CATALOGUE["name"]) is not None
    assert garments.name_problem("black maxi skirt", CATALOGUE["name"]) is None


def test_empty_and_very_long_names_are_refused():
    assert garments.name_problem("   ", []) is not None
    assert garments.name_problem("x" * 61, []) is not None


# ---- rows and ids
def test_row_has_catalogue_columns_and_confirmed_occasions():
    r = row()
    assert list(r) == garments.COLUMNS
    assert (r["daily"], r["formal"], r["sport"], r["name"]) == (1, 0, 1, "white sneakers")


def test_row_needs_a_known_slot_and_an_occasion():
    with pytest.raises(ValueError):
        garments.make_row("u001", "x", "hat", ["daily"], 1, 1, "black", "all")
    with pytest.raises(ValueError):
        garments.make_row("u001", "x", "shoes", [], 1, 1, "black", "all")


def test_ids_count_up_and_never_clash_with_the_catalogue():
    empty = garments.load_user_garments("does/not/exist.csv")
    assert garments.next_id(empty) == "u001"
    assert garments.next_id(pd.DataFrame({"id": ["u001", "u007"]})) == "u008"


def test_saved_garment_merges_with_catalogue_in_memory_only(tmp_path):
    path = tmp_path / "user_garments.csv"
    garments.append_garment(row("u001"), path)
    garments.append_garment(row("u002", "black boots"), path)
    user = garments.load_user_garments(path)
    merged = garments.merge_closet(CATALOGUE, user)
    assert list(merged["id"]) == ["001", "u001", "u002"]
    assert len(CATALOGUE) == 1                         # the catalogue itself is unchanged


# ---- photos
def photo_with_gps():
    """A small JPEG carrying EXIF metadata, including a GPS block, like a phone photo."""
    image = Image.new("RGB", (2000, 1000), "red")
    exif = Image.Exif()
    exif[0x010F] = "PhoneMaker"                        # camera make
    exif[0x8825] = {1: "N", 2: (52.0, 31.0, 0.0)}      # GPS info: latitude in Berlin
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", exif=exif)
    return buffer.getvalue()


def test_photo_metadata_is_removed_and_size_is_limited(tmp_path):
    data = photo_with_gps()
    assert Image.open(io.BytesIO(data)).getexif()      # the test photo really has EXIF
    clean = garments.clean_photo(data)
    path = garments.save_photo(clean, "u001", tmp_path)
    saved = Image.open(path)
    assert len(saved.getexif()) == 0                   # no camera, no GPS
    assert "exif" not in saved.info
    assert max(saved.size) == garments.MAX_SIDE_PX     # 2000 px shrunk to 1024


def test_a_non_picture_is_refused():
    with pytest.raises(Exception):
        garments.clean_photo(b"this is not a photo")


# ---- the suggestion rule
def test_every_occasion_at_half_or_more_is_suggested():
    probs = {"daily": 0.9, "formal": 0.1, "party": 0.5, "date": 0.49, "sport": 0.0}
    assert suggest.suggested(probs) == ["daily", "party"]


def test_at_least_one_occasion_is_always_suggested():
    probs = {"daily": 0.2, "formal": 0.3, "party": 0.1, "date": 0.4, "sport": 0.0}
    assert suggest.suggested(probs) == ["date"]

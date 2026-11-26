"""Garments I add myself through the app (feature switch CD_FEATURE_ADD_GARMENT).

Why a separate file: data/catalogue.csv is the data the classifier was evaluated on.
If new garments went into it, the reported numbers would no longer match the data.
So new garments live in data/user_garments.csv and their photos in data/uploads/.
Both are git-ignored, because they are personal photos. The app joins the two tables
in memory only (merge_closet), so new garments appear in outfits without ever
touching catalogue.csv.

These are small pure functions (no Streamlit, no model), so the tests can check them.
"""

import csv
import io
from pathlib import Path

import pandas as pd
from PIL import Image, ImageOps

USER_FILE = Path("data/user_garments.csv")
UPLOAD_DIR = Path("data/uploads")

# Same columns as catalogue.csv, in the same order, so the two tables fit together.
COLUMNS = ["id", "name", "slot", "daily", "formal", "party", "date", "sport",
           "formality", "warmth", "color", "season"]
OCCASIONS = ["daily", "formal", "party", "date", "sport"]

# The words on screen, and the slot names the outfit engine uses.
SLOTS = {"Top": "base", "Mid layer": "mid", "Jacket": "outer", "Bottom": "bottom",
         "Shoes": "shoes"}
SEASONS = ["all", "winter", "summer"]          # the same three values as the catalogue

MAX_UPLOAD_MB = 15
MAX_SIDE_PX = 1024     # big enough for the model (it uses 224 x 224) and the screen


def load_user_garments(path=USER_FILE):
    """The garments I added, or an empty table with the right columns."""
    path = Path(path)
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    return pd.read_csv(path, dtype={"id": str})


def merge_closet(catalogue, user):
    """Catalogue plus my added garments, in memory only. Nothing is written."""
    if user.empty:
        return catalogue
    return pd.concat([catalogue, user[COLUMNS]], ignore_index=True)


def clean_name(name):
    """Lowercase and single spaces, like the catalogue.

    Lowercase matters: the engine finds skirts, dresses, leggings, rain boots and
    patterns by looking for words like 'skirt' in the name, and that search is
    case-sensitive.
    """
    return " ".join(str(name).lower().split())


def name_problem(name, existing_names):
    """A sentence explaining why a name cannot be used, or None if it is fine.

    Names must be unique because the engine looks garments up by name.
    """
    name = clean_name(name)
    if not name:
        return "Please give the garment a name."
    if len(name) > 60:
        return "Please use a shorter name (60 characters at most)."
    if name in {clean_name(n) for n in existing_names}:
        return f"You already have a garment called '{name}'. Please pick another name."
    return None


def next_id(user):
    """The next free id for an added garment: u001, u002, ...

    The 'u' keeps them apart from the catalogue ids (001 to 084) forever.
    """
    numbers = [int(i[1:]) for i in user["id"] if str(i).startswith("u") and str(i)[1:].isdigit()]
    return f"u{max(numbers, default=0) + 1:03d}"


def make_row(item_id, name, slot, occasions, formality, warmth, color, season):
    """One row for user_garments.csv. occasions is the list of labels I confirmed."""
    if slot not in SLOTS.values():
        raise ValueError(f"unknown slot {slot}")
    if not occasions:
        raise ValueError("pick at least one occasion")
    row = {"id": item_id, "name": clean_name(name), "slot": slot}
    for occasion in OCCASIONS:
        row[occasion] = 1 if occasion in occasions else 0
    row.update({"formality": int(formality), "warmth": int(warmth), "color": color,
                "season": season})
    return row


def append_garment(row, path=USER_FILE):
    path = Path(path)
    is_new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=COLUMNS)
        if is_new:
            writer.writeheader()
        writer.writerow(row)


def clean_photo(data):
    """Open uploaded bytes and return a clean RGB picture with no metadata.

    Phone photos carry hidden metadata (EXIF): camera, date and often the GPS
    location. We copy only the pixels into a brand-new picture, so none of that
    is kept. exif_transpose first turns the photo upright, using the one piece of
    metadata we do need (which way the phone was held). The same step is used in
    embed.py, so the model sees the photo the same way as during the evaluation.
    """
    image = Image.open(io.BytesIO(data))
    image = ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((MAX_SIDE_PX, MAX_SIDE_PX))          # shrink only, keeps proportions
    clean = Image.new("RGB", image.size)
    clean.paste(image)
    return clean


def save_photo(image, item_id, folder=UPLOAD_DIR):
    """Save the clean picture as data/uploads/<id>.jpeg and return the path."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{item_id}.jpeg"
    image.save(path, "JPEG", quality=90)                 # no exif= argument: nothing extra saved
    return path

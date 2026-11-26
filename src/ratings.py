"""Everything about saving and summarising outfit ratings (data/ratings.csv).

Why this file exists:
  The app first used a 1 to 5 rating. The "top 3" feature uses a 1 to 3 rating
  (3 awesome, 2 meh, 1 bad). Both kinds of rows live in the same file, so every
  row now carries a `scale` column saying which scale it was given on (5 or 3).
  A 3 out of 3 and a 3 out of 5 mean very different things, so the two scales
  are ALWAYS summarised separately and never averaged together.

These are small pure functions (no Streamlit), so the tests can check them.
"""

import csv
from datetime import datetime
from pathlib import Path

# Column order of data/ratings.csv. `scale` was added at the end, so the old
# columns keep their positions.
HEADER = ["time", "temp_c", "raining", "occasion", "style", "layers",
          "colour", "round", "outfit", "score", "scale"]

# The words shown next to each score. Only the 3-point scale has words.
SCALES = {
    5: {1: "1", 2: "2", 3: "3", 4: "4", 5: "5"},
    3: {1: "bad", 2: "meh", 3: "awesome"},
}

OLD_SCALE = 5        # every row written before the `scale` column existed was out of 5


def label(score, scale):
    """The word for a score, for example label(3, 3) -> 'awesome'."""
    return SCALES[scale][score]


def make_row(score, scale, outfit, context, now=None):
    """Build one CSV row (a list, in HEADER order). Refuses impossible scores."""
    if scale not in SCALES or score not in SCALES[scale]:
        raise ValueError(f"score {score} is not valid on a 1 to {scale} scale")
    now = now or datetime.now()
    return [now.isoformat(timespec="seconds"), context["temp_c"], context["raining"],
            context["occasion"], context["style"], context["layers"], context["colour"],
            context["round"], " | ".join(outfit), score, scale]


def read_header(path):
    """The first line of the CSV as a list, or None if the file does not exist."""
    path = Path(path)
    if not path.exists():
        return None
    with open(path, newline="", encoding="utf-8") as file:
        return next(csv.reader(file), None)


def append_row(path, row):
    """Add one row. Writes the header first if the file is new.

    If the file is in the old format (no `scale` column) we stop with an error
    instead of guessing: mixing old and new rows silently would spoil the data.
    The fix is to run `python src/add_scale_column.py` once.
    """
    path = Path(path)
    header = read_header(path)
    if header is not None and header != HEADER:
        raise ValueError(f"{path} has an old header; run: python src/add_scale_column.py")
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        if header is None:
            writer.writerow(HEADER)
        writer.writerow(row)


def add_scale_column(path):
    """One-time upgrade: add `scale` = 5 to every old row. Scores are not changed.

    Returns how many rows were marked. Safe to run twice: the second time it sees
    the column is already there and changes nothing (returns 0).
    """
    path = Path(path)
    with open(path, newline="", encoding="utf-8") as file:
        rows = list(csv.reader(file))
    if not rows or rows[0] == HEADER:
        return 0
    if rows[0] != HEADER[:-1]:
        raise ValueError(f"unexpected header in {path}: {rows[0]}")
    upgraded = [HEADER] + [row + [str(OLD_SCALE)] for row in rows[1:]]
    with open(path, "w", newline="", encoding="utf-8") as file:
        csv.writer(file).writerows(upgraded)
    return len(rows) - 1


def summarise(ratings):
    """Per-scale summary of a ratings table (a pandas DataFrame).

    Returns {scale: {"count": n, "mean": average score}}, one entry per scale.
    There is deliberately no overall average across scales.
    """
    result = {}
    for scale, group in ratings.groupby("scale"):
        result[int(scale)] = {"count": len(group), "mean": round(group["score"].mean(), 2)}
    return result

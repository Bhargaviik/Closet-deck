"""One-time upgrade of data/ratings.csv: add a `scale` column.

Every existing row was rated on the old 1 to 5 scale, so it gets scale = 5.
No score is changed and no row is deleted. Running it a second time does nothing.

Run it from the project folder:  python src/add_scale_column.py
"""

from ratings import add_scale_column

count = add_scale_column("data/ratings.csv")
if count:
    print(f"Added scale = 5 to {count} old rows. Scores are unchanged.")
else:
    print("Nothing to do: data/ratings.csv already has a scale column.")

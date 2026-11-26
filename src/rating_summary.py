"""Prints rating summaries from data/ratings.csv, one block per rating scale.

Ratings out of 5 (the old scale) and out of 3 (the top 3 feature) are reported
separately and never averaged together, because "3" means something different
on each scale.

Run it from the project folder:  python src/rating_summary.py
"""

import pandas as pd

from ratings import summarise

ratings = pd.read_csv("data/ratings.csv")
if "scale" not in ratings.columns:
    raise SystemExit("ratings.csv has no scale column yet; run: python src/add_scale_column.py")

for scale, stats in sorted(summarise(ratings).items(), reverse=True):
    part = ratings[ratings["scale"] == scale].copy()
    print(f"===== Scale 1 to {scale}: {stats['count']} ratings, "
          f"average {stats['mean']:.2f} out of {scale} =====")
    print()
    print("By occasion:")
    print(part.groupby("occasion")["score"].agg(["count", "mean"]).round(2))
    print()
    print("Cold (below 16 C) vs not cold:")
    part["cold"] = part["temp_c"] < 16
    print(part.groupby("cold")["score"].agg(["count", "mean"]).round(2))
    print()
    print("Worst rated looks:")
    print(part.sort_values("score").head(5)[["temp_c", "occasion", "outfit", "score"]]
          .to_string(index=False))
    print()

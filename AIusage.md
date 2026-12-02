# AI usage

I used Claude (Anthropic) as a coding and writing assistant during this case study.

**What Claude helped with**
- Designed the weather and layer rules (temperature bands, layers per weather, rain boots) and the 5-question flow.
- Wrote the first versions of the CLIP embedding, zero-shot and classifier scripts. I ran them on my own photos and labels.
- Wrote the outfit engine (`engine.py`) and the Streamlit website (`app.py`, `themes.py`, `layout.py`). The outfit engine is plain rules, not AI.
- Wrote `rating_summary.py`, which summarises the saved ratings separately for each rating scale. Ratings are saved by `ratings.py`.
- Explained CLIP and FashionCLIP, evaluation and overfitting, and helped plan the documentation.

Later, Claude Code built these features (each behind its own switch, off by default):
- The 1 to 3 rating (bad, meh, awesome) with a `scale` column in `ratings.csv`, and `add_scale_column.py`, which marked the existing ratings as scale 5 without changing any score.
- The fair-looks ranking (`rank_outfits_fair` in `engine.py`): equal scores are no longer decided by catalogue order, and the three looks differ by top, jacket and bottom.
- The cold-day thermal note for looks with pants below 8 °C.
- The add-a-garment page (`garments.py`, `suggest.py`, `add_garment_page.py`): FashionCLIP suggests occasions for a new photo, and new garments are stored outside `catalogue.csv`.
- The automated tests for these features.

**What I did myself**
- Photographed the 84 garments and wrote the labels in `catalogue.csv`.
- Ran all scripts, rated outfits, and decided which results to report.
- Chose what each new feature should do, tested the features in the browser, found the problem that cold-weather looks kept repeating the same bottom, and approved the fix.
- Confirm or correct the occasions of every garment I add; the model only suggests them.

**AI models used inside the project (not AI assistants)**
- CLIP `openai/clip-vit-base-patch32` (Radford et al., 2021) and FashionCLIP `patrickjohncyh/fashion-clip` (Chia et al., 2022, MIT licence, recommended by my professor). Both are used frozen, only to turn photos and text into numbers. Only the small logistic-regression classifier on top is trained, on my own photos.

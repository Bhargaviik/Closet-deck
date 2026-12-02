# Closet Deck

A closet website for my own wardrobe. It sorts my 84 garments by occasion with pretrained image models (CLIP and FashionCLIP) and suggests outfits from the weather using plain, readable rules. Built with Python and Streamlit.

This is my individual case study for *Emerging Technologies and AI* (MSc Project Management & Data Science, HTW Berlin).

![Landing page](docs/landing.jpg)

## What it does

- **Closet:** 84 garments, each photographed and labelled by me with one or more occasions (daily, formal, party, date, sport).
- **Outfits:** you enter the temperature, rain, occasion and style, and the app builds looks from the closet. Rain triggers a raincoat reminder and colder weather adds layers. These are hand-written rules in `src/engine.py`, not AI.
- **Ratings:** every look can be rated and the rating is saved to `data/ratings.csv`. With `CD_FEATURE_TOP3` on, the scale is 1 to 3 (1 bad, 2 meh, 3 awesome); older ratings used 1 to 5. Each rating stores its scale in a `scale` column, and `src/rating_summary.py` reports each scale separately: scales are never averaged together.
- **Vibes:** eight colour themes change how the site looks.

### Optional features (all switched OFF by default)

Each new feature sits behind its own switch, so the app stays exactly as described above until a switch is turned on. Set a switch to `"1"` in `.streamlit/secrets.toml` or as an environment variable.

| Switch | What it turns on |
| --- | --- |
| `CD_FEATURE_TOP3` | Rate each of the top 3 looks on 1 to 3 (bad, meh, awesome) instead of 1 to 5. |
| `CD_FEATURE_FAIR_LOOKS` | Fairer ranking: equal scores are not decided by catalogue order, and the three looks differ by top, jacket and bottom where the closet allows. Repeatable: the same answers give the same looks. |
| `CD_FEATURE_THERMAL_NOTE` | Below 8 °C, a look with pants shows: "Cold day: wear a thermal under your pants." |
| `CD_FEATURE_ADD_GARMENT` | **Add a garment** (designed to run locally; needs `requirements-ml.txt`). Upload a photo into a section (top, mid layer, jacket, bottom, shoes); FashionCLIP and logistic regressions fitted on the 84 catalogue garments *suggest* occasions, and I confirm or correct them. New garments go into `data/user_garments.csv` and their photos into `data/uploads/` (both git-ignored, photo metadata removed), never into `catalogue.csv`. A warning says the classifier has never seen shoes. |

These features do not change the model results below, which cover the classifier only. The consent banner and Google Analytics have their own switches, described in [docs/tracking-plan.md](docs/tracking-plan.md).

![Outfit page](docs/outfits.jpg)

## The AI question

Can a pretrained image model sort photos of my garments into occasions, and does a classifier trained on my labels beat zero-shot use and trivial baselines?

| Method | Hit rate |
| --- | --- |
| Random guess | 37.1% |
| Always predict "daily" | 70.2% |
| CLIP, zero-shot / trained | 61.9% / 65.5% |
| FashionCLIP, zero-shot / trained | 69.0% / 77.4% |

A hit means the predicted occasion is one of the garment's true labels (5-fold cross-validation). Averaged over 10 random splits, trained FashionCLIP reaches 72.5% ± 4.3, so the gain over the "always daily" baseline is modest, not proven. With only 84 garments, differences of a few points are within the noise. The full discussion is in the written documentation.

## Run it

```
pip install -r requirements.txt
streamlit run src/app.py
```

To repeat the model results, or to use "Add a garment", also install the machine-learning packages (`torch`, `transformers`, `scikit-learn`, `pillow`):

```
pip install -r requirements-ml.txt
python src/embed.py fashionclip
python src/zero_shot.py fashionclip
python src/classifier.py fashionclip
python src/seed_check.py fashionclip
```

Use `clip` instead of `fashionclip` for the CLIP results. The first run downloads the model from Hugging Face.

## Project layout

| Path | What it is |
| --- | --- |
| `src/app.py` | The Streamlit website |
| `src/engine.py` | The outfit rules and scoring (`rank_outfits`, and `rank_outfits_fair` for the fair-looks switch) |
| `src/embed.py`, `zero_shot.py`, `classifier.py`, `seed_check.py` | The model experiments |
| `src/ratings.py`, `src/rating_summary.py`, `src/add_scale_column.py` | Saving ratings with their scale, summarising them per scale, and the one-time upgrade that marked old ratings as scale 5 |
| `src/garments.py`, `src/suggest.py`, `src/add_garment_page.py` | Add a garment: storage, FashionCLIP suggestion, and the page |
| `src/config.py` | All switches (default OFF) |
| `src/consent.py`, `src/analytics.py`, `src/privacy_page.py`, `src/footer.py` | Cookie consent, Google Analytics 4 events, privacy page |
| `src/themes.py`, `src/layout.py` | Colours, fonts and drawn graphics |
| `data/catalogue.csv` | The 84 garments and their labels (the evaluated data; never changed by the app) |
| `data/Photos/` | My garment photos |
| `data/ratings.csv` | My outfit ratings, with a `scale` column |
| `data/user_garments.csv`, `data/uploads/` | Garments added in the app (git-ignored, not in this repository) |
| `tests/` | Automated tests (`python -m pytest`) |

## AI usage

I used Claude (Anthropic) as a coding and writing assistant. The details are in [AIusage.md](AIusage.md).

## Credits and licences

- CLIP: Radford et al. (2021), [openai/clip-vit-base-patch32](https://huggingface.co/openai/clip-vit-base-patch32)
- FashionCLIP: Chia et al. (2022), [patrickjohncyh/fashion-clip](https://huggingface.co/patrickjohncyh/fashion-clip), MIT licence
- Fonts: Fraunces, Jost and Caprasimo (Google Fonts, SIL Open Font Licence)
- Garment photos and labels: my own

The code in this repository is released under the [MIT licence](LICENSE). The garment photos in `data/Photos/` are not covered by it: they are my personal photos, all rights reserved, and may not be reused.

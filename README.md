# Closet Deck

A closet website for my own wardrobe. It sorts my 84 garments by occasion with pretrained image models (CLIP and FashionCLIP) and suggests outfits from the weather using plain, readable rules. Built with Python and Streamlit.

This is my individual case study for *Emerging Technologies and AI* (MSc Project Management & Data Science, HTW Berlin).

![Landing page](docs/landing.jpg)

## What it does

- **Closet:** 84 garments, each photographed and labelled by me with one or more occasions (daily, formal, party, date, sport).
- **Outfits:** you enter the temperature, rain, occasion and style, and the app builds looks from the closet. Rain triggers a raincoat reminder and colder weather adds layers. These are hand-written rules in `src/engine.py`, not AI.
- **Ratings:** every look can be rated from 1 to 5, and the rating is saved to `data/ratings.csv`.
- **Vibes:** eight colour themes change how the site looks.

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

To repeat the model results you also need `torch`, `transformers`, `scikit-learn` and `pillow`:

```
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
| `src/engine.py` | The outfit rules and scoring |
| `src/embed.py`, `zero_shot.py`, `classifier.py`, `seed_check.py` | The model experiments |
| `src/themes.py`, `src/layout.py` | Colours, fonts and drawn graphics |
| `data/catalogue.csv` | The 84 garments and their labels |
| `data/Photos/` | My garment photos |
| `data/ratings.csv` | My outfit ratings |

## AI usage

I used Claude (Anthropic) as a coding and writing assistant. The details are in [AIusage.md](AIusage.md).

## Credits and licences

- CLIP: Radford et al. (2021), [openai/clip-vit-base-patch32](https://huggingface.co/openai/clip-vit-base-patch32)
- FashionCLIP: Chia et al. (2022), [patrickjohncyh/fashion-clip](https://huggingface.co/patrickjohncyh/fashion-clip), MIT licence
- Fonts: Fraunces, Jost and Caprasimo (Google Fonts, SIL Open Font Licence)
- Garment photos and labels: my own

The code in this repository is released under the [MIT licence](LICENSE). The garment photos in `data/Photos/` are not covered by it: they are my personal photos, all rights reserved, and may not be reused.

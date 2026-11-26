from pathlib import Path

import pandas as pd
import streamlit as st

from engine import build_outfits, rank_outfits, rank_outfits_fair, thermal_note
from layout import collage_svg, nav_html
import add_garment_page
import analytics
import config
import consent
import footer
import garments
import privacy_page
import ratings
from themes import THEMES, WELCOME, apply_theme, landing_css

st.set_page_config(page_title="Closet Deck", page_icon="🪞", layout="wide")

PHOTO_FOLDER = Path("data/Photos")
RATINGS_FILE = Path("data/ratings.csv")
OCCASIONS = ["daily", "formal", "party", "date", "sport"]
COLOURS = ["no preference", "black", "white", "grey", "beige", "navy", "denim",
           "brown", "maroon", "red", "pink", "yellow", "orange", "green",
           "blue", "purple"]
SLOT_TITLES = {
    "base": "Tops",
    "mid": "Mid layers",
    "outer": "Jackets and coats",
    "bottom": "Bottoms",
    "accessory": "Accessories",
    "shoes": "Shoes",          # tab only appears once a pair of shoes has been added
}
LAYER_CHOICES = {"Let the weather decide": None, "Just a top": 1, "Top + mid layer": 2}

# Streamlit re-runs this whole file after every click, so anything that has to
# survive a click (which page we are on, which vibe was picked) lives here.
if "page" not in st.session_state:
    st.session_state.page = "vibe"
if "theme" not in st.session_state:
    st.session_state.theme = "gingham"
consent.init()      # read the visitor's saved cookie choice (does nothing if the switch is off)


def go(page):
    st.session_state.page = page


def rating_scale():
    """3 when the top 3 feature is switched on (bad, meh, awesome), otherwise the old 5."""
    return 3 if config.feature_top3() else 5


def save_rating(score, scale, outfit, context):
    """Add one line to data/ratings.csv. This only logs; it does not change the engine.

    `scale` (3 or 5) is saved with the score, so the two kinds of rating are never mixed up.
    """
    ratings.append_row(RATINGS_FILE, ratings.make_row(score, scale, outfit, context))
    word = f" ({ratings.label(score, scale)})" if scale == 3 else ""
    st.session_state.saved_msg = f"Saved: {score} out of {scale}{word}"
    analytics.track("rating_submitted", score=score, scale_max=scale, look_position=context["look"],
                    occasion=context["occasion"], style=context["style"],
                    temp_band=analytics.temp_band(context["temp_c"]), raining=context["raining"])


def next_round():
    st.session_state.round = st.session_state.get("round", 0) + 1
    analytics.track("looks_refreshed", round=st.session_state.round)


def choose_theme(key):
    st.session_state.theme = key
    st.session_state.page = "closet"
    analytics.track("select_content", content_type="vibe", item_id=key)


def request_outfit():
    st.session_state.page = "questions"
    analytics.track("outfit_requested", vibe=st.session_state.theme)


@st.cache_data
def load_catalogue():
    return pd.read_csv("data/catalogue.csv", dtype={"id": str})


def load_closet():
    """The catalogue, plus the garments I added myself if that feature is switched on.

    The two are joined in memory only; catalogue.csv is never changed. The added
    garments are read fresh every time (not cached), so a new one shows up at once.
    """
    catalogue = load_catalogue()
    if not config.feature_add_garment():
        return catalogue
    return garments.merge_closet(catalogue, garments.load_user_garments())


def photo_of(item_id):
    """Path of an item's photo, or None if the file is missing."""
    # Added garments (ids like u001) keep their photos in data/uploads/
    folder = garments.UPLOAD_DIR if str(item_id).startswith("u") else PHOTO_FOLDER
    for extension in (".jpeg", ".jpg"):
        path = folder / f"{item_id}{extension}"
        if path.exists():
            return str(path)
    return None


# ---------------------------------------------------------------- page 1
def vibe_page():
    with st.container(key="landing-top"):
        st.markdown(nav_html(1), unsafe_allow_html=True)
        st.markdown('<p class="eyebrow">Your closet, mixed for today</p>', unsafe_allow_html=True)
        st.markdown('<h1 class="mega">Closet Deck<span class="dot">.</span></h1>', unsafe_allow_html=True)
        st.markdown('<p class="lede">Tell it the weather and the plan. It builds the outfit '
                    'from clothes you already own. Start by picking a vibe: it only changes '
                    'the colours.</p>', unsafe_allow_html=True)

    with st.container(key="vibes"):
        st.markdown('<h2 class="section-title">Pick your vibe</h2>', unsafe_allow_html=True)
        keys = list(THEMES)
        for start in range(0, len(keys), 4):
            columns = st.columns(4, gap="medium")
            for column, key in zip(columns, keys[start:start + 4]):
                theme = THEMES[key]
                with column:
                    with st.container(key=f"vibe-{key}"):
                        mini = collage_svg(theme["collage"], width=500, height=190,
                                           seed=len(key), small=True)
                        st.markdown(f'<div class="mini">{mini}</div>', unsafe_allow_html=True)
                        st.markdown(
                            f'<div class="vibe-text"><b>{theme["label"]}</b>'
                            f'<small>{theme["tagline"]}</small></div>',
                            unsafe_allow_html=True)
                        st.button("Choose", key=f"choose_{key}", on_click=choose_theme, args=(key,))


# ---------------------------------------------------------------- page 2
def closet_page():
    catalogue = load_closet()
    theme = THEMES[st.session_state.theme]
    st.markdown(nav_html(2), unsafe_allow_html=True)
    with st.container(key="hero-small"):
        st.markdown(collage_svg(theme["collage"], width=600, height=420, small=True), unsafe_allow_html=True)
        st.markdown(f'<p class="eyebrow">{len(catalogue)} pieces</p>', unsafe_allow_html=True)
        st.markdown('<h1 class="mega">Your closet</h1>', unsafe_allow_html=True)
        if config.feature_add_garment():
            left, right, extra, _ = st.columns([1.4, 1.4, 1.4, 2.6])
            extra.button("Add a garment", on_click=go, args=("add",))
        else:
            left, right, _ = st.columns([1.4, 1.4, 4])          # the original layout
        left.button("Change vibe", on_click=go, args=("vibe",))
        right.button("Get my outfit", on_click=request_outfit)
    st.markdown(f'<div class="ribbon"></div>', unsafe_allow_html=True)

    with st.container(key="closet-grid"):
        slots = [slot for slot in SLOT_TITLES if slot in catalogue["slot"].values]
        tabs = st.tabs([SLOT_TITLES[slot] for slot in slots])
        for tab, slot in zip(tabs, slots):
            with tab:
                items = catalogue[catalogue["slot"] == slot]
                for start in range(0, len(items), 5):
                    row = items.iloc[start:start + 5]
                    columns = st.columns(5)
                    for column, (_, item) in zip(columns, row.iterrows()):
                        path = photo_of(item["id"])
                        if path:
                            column.image(path, caption=item["name"])


# ---------------------------------------------------------------- page 3
def questions_page():
    catalogue = load_closet()
    st.markdown(nav_html(3), unsafe_allow_html=True)
    with st.container(key="questions-wrap"):
        st.markdown('<h1 class="mega" style="margin-top:1.5rem">What are we wearing?</h1>',
                    unsafe_allow_html=True)
        ask_col, look_col = st.columns([1, 2], gap="large")

        with ask_col:
            with st.container(key="ask"):
                st.markdown('<span class="tab">Today\'s questions</span>', unsafe_allow_html=True)
                temp_c = st.slider("Temperature today (°C)", -5, 40, 18)
                is_raining = st.checkbox("It's raining")
                occasion = st.selectbox("Occasion", OCCASIONS)
                style = st.slider("Style: 1 = comfy, 3 = formal", 1, 3, 2)
                layer_choice = st.radio("Layers under my coat", list(LAYER_CHOICES), horizontal=True)
                colour = st.selectbox("Preferred colour", COLOURS)
            st.button("Back to my closet", on_click=go, args=("closet",))

        with look_col:
            photo_lookup = dict(zip(catalogue["name"], catalogue["id"]))
            notes = []
            outfits, missing_slot = build_outfits(
                catalogue, temp_c, occasion, is_raining,
                upper_layers=LAYER_CHOICES[layer_choice], notes=notes)

            if is_raining:
                st.info("It's raining: wear your raincoat over any outfit.")
            for note in dict.fromkeys(notes):
                st.info(note)
            if missing_slot:
                st.warning(f"No items found for: {missing_slot}")
                return

            preferred = None if colour == "no preference" else colour
            if "round" not in st.session_state:
                st.session_state.round = 0
            if config.feature_fair_looks():
                # Fair ranking. The seed is today's answers, so the same answers always
                # give the same looks, but different answers break ties differently.
                seed = f"{temp_c}|{is_raining}|{occasion}|{style}|{layer_choice}|{colour}"
                def rank(skip):
                    return rank_outfits_fair(outfits, catalogue, style, preferred, top=3,
                                             temp_c=temp_c, skip=skip, seed=seed)
            else:
                def rank(skip):
                    return rank_outfits(outfits, catalogue, style, preferred, top=3,
                                        temp_c=temp_c, skip=skip)
            best = rank(st.session_state.round)
            if not best:
                st.session_state.round = 0          # no more new looks: start again
                best = rank(0)
            for number, (score, outfit) in enumerate(best, start=1):
                with st.container(key=f"look-{number}"):
                    st.markdown(f'<span class="tab">Look 0{number}</span>', unsafe_allow_html=True)
                    columns = st.columns(len(outfit))
                    for column, name in zip(columns, outfit):
                        path = photo_of(photo_lookup[name])
                        if path:
                            column.image(path, caption=name)
                    note = thermal_note(outfit, temp_c) if config.feature_thermal_note() else None
                    if note:
                        st.caption(note)
                    context = {"temp_c": temp_c, "raining": is_raining, "occasion": occasion,
                               "style": style, "layers": layer_choice, "colour": colour,
                               "round": st.session_state.round, "look": number}
                    scale = rating_scale()
                    if scale == 3:
                        # Top 3 feature: three buttons with words, 1 = bad, 2 = meh, 3 = awesome
                        st.caption("Rate this look: 1 = bad, 2 = meh, 3 = awesome")
                        buttons = st.columns([1.3, 1.3, 1.6, 5])
                        for score, button in zip((1, 2, 3), buttons):
                            button.button(f"{score} · {ratings.label(score, 3)}",
                                          key=f"rate-{number}-{score}", on_click=save_rating,
                                          args=(score, 3, outfit, context))
                    else:
                        # Old behaviour, unchanged: five numbered buttons
                        st.caption("Rate this look (1 = no way, 5 = perfect)")
                        stars = st.columns([1, 1, 1, 1, 1, 6])
                        for score, star in enumerate(stars[:5], start=1):
                            star.button(str(score), key=f"rate-{number}-{score}",
                                        on_click=save_rating, args=(score, 5, outfit, context))
            if "saved_msg" in st.session_state:
                st.success(st.session_state.pop("saved_msg"))
            st.button("Show me different looks", on_click=next_round)


# ---------------------------------------------------------------- main
page = st.session_state.page
analytics.capture_utm()
if page != "privacy":
    analytics.track_step({"vibe": "vibe", "closet": "closet", "add": "add_garment"}.get(page, "looks"))
if page == "vibe":
    apply_theme(WELCOME, previews=THEMES)
    st.markdown(landing_css(), unsafe_allow_html=True)
    vibe_page()
else:
    apply_theme(THEMES[st.session_state.theme])
    if page == "closet":
        closet_page()
    elif page == "privacy":
        privacy_page.render()
    elif page == "add" and config.feature_add_garment():
        add_garment_page.render(load_closet(), garments.load_user_garments(),
                                [c for c in COLOURS if c != "no preference"], go)
    else:
        questions_page()

# Consent and analytics. All of these do nothing unless their switches are on
# (CD_CONSENT_ENABLED, CD_GA4_ENABLED) and the visitor accepted analytics.
footer.render((WELCOME if page == "vibe" else THEMES[st.session_state.theme])["text"])
consent.render()
analytics.flush()

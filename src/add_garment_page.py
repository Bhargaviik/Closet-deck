"""The 'Add a garment' page (feature switch CD_FEATURE_ADD_GARMENT, runs locally only).

Steps on the page:
  1. Pick the section (top, mid layer, jacket, bottom, shoes) and upload a photo.
  2. The photo is cleaned (metadata removed) and FashionCLIP suggests occasions.
  3. I fill in what the outfit engine needs (name, formality, warmth, colour, season)
     and confirm or correct the suggested occasions. Only then is anything saved.
"""

import pandas as pd
import streamlit as st

import analytics
import garments
from layout import nav_html

SHOES_WARNING = ("The classifier has never seen shoes: none of the 84 garments it learned "
                 "from is a shoe. Treat this suggestion as unreliable and check every label.")


# st.cache_resource keeps ONE copy for the whole time the app runs, so the slow
# model loading (about 20 s, 1.2 GB) happens once, not on every click.
@st.cache_resource(show_spinner=False)
def _model():
    import suggest                     # imported here so the normal app never loads torch
    return suggest.load_model()


@st.cache_resource(show_spinner=False)
def _classifiers():
    import suggest
    catalogue = pd.read_csv("data/catalogue.csv", dtype={"id": str})     # read only
    embeddings = suggest.load_embeddings()                               # read only
    if len(embeddings) != len(catalogue):
        raise ValueError("embeddings and catalogue have different lengths")
    return suggest.fit_classifiers(catalogue, embeddings)


def _probabilities(file_id, image):
    """Suggestion for this upload. Remembered per upload, so reruns do not recompute it."""
    import suggest
    memory = st.session_state.setdefault("cd_suggestions", {})
    if file_id not in memory:
        model, processor = _model()
        vector = suggest.embed(image, model, processor)
        memory[file_id] = suggest.probabilities(vector, _classifiers())
    return memory[file_id]


def render(closet, user, colours, go):
    """closet = catalogue + added garments (for the name check); user = added garments only."""
    import suggest

    st.markdown(nav_html(2), unsafe_allow_html=True)
    st.markdown('<h1 class="mega" style="margin-top:1.5rem">Add a garment</h1>',
                unsafe_allow_html=True)
    st.button("Back to my closet", on_click=go, args=("closet",))
    if "cd_added_msg" in st.session_state:
        st.success(st.session_state.pop("cd_added_msg"))

    section = st.radio("Section", list(garments.SLOTS), horizontal=True)
    slot = garments.SLOTS[section]
    # A new uploader key after each save empties the uploader for the next garment.
    upload_key = f"cd-upload-{st.session_state.get('cd_upload_round', 0)}"
    uploaded = st.file_uploader("Photo of the garment (JPG or PNG)",
                                type=["jpg", "jpeg", "png"], key=upload_key)
    if uploaded is None:
        st.caption("The photo stays on this computer, in data/uploads/.")
        return
    if uploaded.size > garments.MAX_UPLOAD_MB * 1_000_000:
        st.error(f"That file is larger than {garments.MAX_UPLOAD_MB} MB. Please use a smaller photo.")
        return
    try:
        image = garments.clean_photo(uploaded.getvalue())
    except Exception:
        st.error("This file could not be opened as a picture.")
        return

    photo_col, form_col = st.columns([1, 2], gap="large")
    with photo_col:
        st.image(image, caption="Photo as it will be saved (no metadata)")

    with form_col:
        with st.spinner("FashionCLIP is looking at the photo (the first time takes about 20 seconds)..."):
            probs = _probabilities(uploaded.file_id, image)
        picks = suggest.suggested(probs)

        st.markdown("**Suggestion from the model** (you decide):")
        st.caption(" · ".join(f"{o} {probs[o]:.0%}" for o in suggest.OCCASIONS))
        if slot == "shoes":
            st.warning(SHOES_WARNING)

        with st.form(key=f"add-form-{uploaded.file_id}"):
            name = st.text_input("Name", placeholder="for example: white leather sneakers",
                                 help="Words in the name matter to the outfit rules: "
                                      "'skirt', 'dress', 'leggings', 'tights', 'rain boots', "
                                      "and pattern words like 'floral' or 'striped'.")
            occasions = st.multiselect("Occasions (suggestion pre-filled: correct it if needed)",
                                       suggest.OCCASIONS, default=picks)
            formality = st.slider("Formality: 1 = comfy, 3 = formal", 1, 3, 2)
            warmth = st.slider("Warmth: 1 = light, 3 = very warm", 1, 3, 2)
            colour = st.selectbox("Main colour", colours)
            season = st.selectbox("Season", garments.SEASONS,
                                  help="all = any weather, winter = cold days only, "
                                       "summer = warm days only")
            submitted = st.form_submit_button("Save garment")

        if submitted:
            problem = garments.name_problem(name, closet["name"])
            if problem is None and not occasions:
                problem = "Please keep at least one occasion."
            if problem:
                st.error(problem)
                return
            item_id = garments.next_id(user)
            garments.save_photo(image, item_id)
            garments.append_garment(garments.make_row(item_id, name, slot, occasions,
                                                      formality, warmth, colour, season))
            analytics.track("closet_item_added", slot=slot)     # only the slot, never name or photo
            st.session_state.cd_added_msg = (f"Saved '{garments.clean_name(name)}' to "
                                             f"{section.lower()}. It can now appear in outfits that fit "
                                             f"its occasions and season.")
            st.session_state.cd_upload_round = st.session_state.get("cd_upload_round", 0) + 1
            st.rerun()

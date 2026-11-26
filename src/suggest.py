"""Suggest occasions for a NEW garment photo, using FashionCLIP (feature CD_FEATURE_ADD_GARMENT).

This is the model from the case study at work on a garment it has never seen:
  1. FashionCLIP turns the photo into 512 numbers (an embedding), exactly like embed.py.
  2. For each occasion, a logistic regression decides how likely the garment fits it.
     The regressions are fitted on the saved embeddings of all 84 catalogue garments
     with the same settings as classifier.py (class_weight="balanced").
  3. The result is only a SUGGESTION. I confirm or correct the labels before saving.

This does not change the evaluation: classifier.py measured accuracy with cross-
validation, and nothing here is fed back into those numbers. Fitting on all 84 is
the normal last step once the evaluation is done: use every example you have.

torch and transformers are imported inside the functions, not at the top, so the
normal app never loads them (they are big and only listed in requirements-ml.txt).
"""

import numpy as np

MODEL_NAME = "patrickjohncyh/fashion-clip"
EMBEDDINGS_FILE = "data/embeddings_fashionclip.npy"     # read only, never written here
OCCASIONS = ["daily", "formal", "party", "date", "sport"]
THRESHOLD = 0.5      # the same cut-off classifier.py uses for precision and recall


def load_model():
    """Load FashionCLIP once (about 20 s and 1.2 GB of memory on my laptop)."""
    from transformers import CLIPModel, CLIPProcessor
    model = CLIPModel.from_pretrained(MODEL_NAME)
    model.eval()                      # evaluation mode: we only use it, never train it
    processor = CLIPProcessor.from_pretrained(MODEL_NAME)
    return model, processor


def embed(image, model, processor):
    """512 numbers for one RGB picture, scaled to length 1 like in embed.py."""
    import torch
    from settings import as_tensor
    inputs = processor(images=image, return_tensors="pt")
    with torch.no_grad():                                # no training, so no gradients
        features = as_tensor(model.get_image_features(**inputs))
    features = features / features.norm(dim=-1, keepdim=True)
    return features[0].numpy()


def fit_classifiers(catalogue, embeddings):
    """One logistic regression per occasion, fitted on all 84 catalogue garments."""
    from sklearn.linear_model import LogisticRegression
    models = {}
    for occasion in OCCASIONS:
        model = LogisticRegression(max_iter=1000, class_weight="balanced")
        models[occasion] = model.fit(embeddings, catalogue[occasion].values)
    return models


def probabilities(vector, models):
    """How likely the garment fits each occasion, from 0 to 1."""
    return {occasion: float(model.predict_proba(vector.reshape(1, -1))[0, 1])
            for occasion, model in models.items()}


def suggested(probs):
    """The occasions to pre-tick: every one at 0.5 or more.

    If none reaches 0.5, we still pre-tick the single most likely one, because
    every garment needs at least one occasion. I can untick it.
    """
    picks = [o for o in OCCASIONS if probs[o] >= THRESHOLD]
    return picks or [max(OCCASIONS, key=lambda o: probs[o])]


def load_embeddings():
    return np.load(EMBEDDINGS_FILE)

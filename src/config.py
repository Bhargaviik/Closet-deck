"""Settings for the measurement features.

Every measurement feature sits behind a switch, so you can turn it off without
touching the code. A switch is read from two places, in this order:
  1. an environment variable (handy on your own laptop), then
  2. Streamlit secrets (how you set it on Streamlit Community Cloud).
If a switch is not set anywhere, it is OFF. That keeps the app exactly as it was.

Local example (PowerShell):   $env:CD_CONSENT_ENABLED = "1"
Cloud: App settings > Secrets, then add the line:  CD_CONSENT_ENABLED = "1"
"""

import os
import re

# GA4 measurement IDs look like G-ABC123XYZ9. We check the shape before we ever
# put the value into a web page, so a typo (or a bad value) can never become code.
GA4_ID_PATTERN = re.compile(r"^G-[A-Z0-9]{4,20}$")


def _from_streamlit_secrets(name):
    """Read a value from .streamlit/secrets.toml. Returns None if there is none."""
    try:
        import streamlit as st
        return st.secrets.get(name)
    except Exception:
        # No secrets file, or Streamlit is not running (for example in a test).
        return None


def get_setting(name, default=""):
    value = os.environ.get(name)
    if value is None:
        value = _from_streamlit_secrets(name)
    return default if value is None else str(value).strip()


def is_on(name):
    """True for 1, true, yes or on (any capital letters). Everything else is False."""
    return get_setting(name).lower() in ("1", "true", "yes", "on")


def consent_enabled():
    """Switch for the consent banner, the privacy page and the footer links."""
    return is_on("CD_CONSENT_ENABLED")


def ga4_measurement_id():
    """The GA4 ID from the environment, or None if it is missing or malformed."""
    value = get_setting("GA4_MEASUREMENT_ID")
    return value if GA4_ID_PATTERN.match(value) else None


def ga4_enabled():
    """Switch for Google Analytics 4. Needs the consent switch too, and a valid ID."""
    return is_on("CD_GA4_ENABLED")


def ga4_debug():
    """Switch for GA4 DebugView. Events then show up live in Google's DebugView screen."""
    return is_on("CD_GA4_DEBUG")


# ------------------------------------------------------------- feature switches
# Each new app feature has its own switch, so a broken feature can be turned off
# before the presentation without touching the code.

def feature_top3():
    """Top 3 feature: rate each look on 1 to 3 (bad, meh, awesome) instead of 1 to 5."""
    return is_on("CD_FEATURE_TOP3")


def feature_fair_looks():
    """Fair ranking: equal scores are not decided by catalogue order, and the three
    looks differ by top, outer layer and bottom (engine.rank_outfits_fair)."""
    return is_on("CD_FEATURE_FAIR_LOOKS")


def feature_add_garment():
    """Add a garment from a photo; FashionCLIP suggests occasions. Local only: it needs
    the packages in requirements-ml.txt and about 1.2 GB of memory."""
    return is_on("CD_FEATURE_ADD_GARMENT")


def feature_thermal_note():
    """Below 8 C, a look with pants shows: 'Cold day: wear a thermal under your pants.'"""
    return is_on("CD_FEATURE_THERMAL_NOTE")

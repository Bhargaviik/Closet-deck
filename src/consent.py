"""Cookie consent for visitors in Germany and the EU.

What this file does, in plain words:
  1. Before anything else, it tells Google's code that ALL tracking is denied
     (Google Consent Mode v2 "default" step).
  2. It shows a banner with three equal choices: Accept all, Reject all, Settings.
  3. When the visitor chooses, it tells Google the choice (Consent Mode "update"
     step) and saves the choice in a first-party cookie so we can remember it.
  4. A footer link lets the visitor change or withdraw the choice at any time.

Step 1 does not load Google Analytics yet. That arrives in Step 2. Until then the
choice is only stored and announced, which is the correct order: consent first.

Two kinds of code live here:
  - small PURE functions (encode_choice, decode_choice, consent_mode_signals).
    They only turn values into other values, so they are easy to test.
  - Streamlit code (render, banner) that draws the banner and reacts to clicks.
"""

import json
from urllib.parse import unquote

import streamlit as st

import config

COOKIE_NAME = "closetdeck_consent"
COOKIE_DAYS = 180          # ask again after about six months
CONSENT_VERSION = 1        # raise this number if the banner wording or purposes change
                           # in a way that needs fresh consent: old cookies are then ignored


# ----------------------------------------------------------------- pure helpers
def encode_choice(analytics):
    """The text we store in the cookie, for example 'v1:analytics=1'."""
    return f"v{CONSENT_VERSION}:analytics={1 if analytics else 0}"


def decode_choice(raw):
    """Read a cookie value back.

    Returns True (analytics accepted), False (analytics rejected) or None
    (no choice yet, or the cookie is missing, damaged or from an older version).
    None means 'ask the visitor again'.
    """
    if not raw or not isinstance(raw, str):
        return None
    # The browser stores ':' and '=' as %3A and %3D, so turn them back first.
    raw = unquote(raw)
    prefix = f"v{CONSENT_VERSION}:analytics="
    if not raw.startswith(prefix):
        return None
    flag = raw[len(prefix):]
    if flag == "1":
        return True
    if flag == "0":
        return False
    return None


def consent_mode_signals(analytics):
    """The four Google Consent Mode v2 signals for a given choice.

    Only analytics_storage can ever be 'granted'. Closet Deck shows no ads and
    shares nothing for advertising, so the three ad signals are always 'denied'.
    """
    return {
        "ad_storage": "denied",
        "analytics_storage": "granted" if analytics else "denied",
        "ad_user_data": "denied",
        "ad_personalization": "denied",
    }


# ------------------------------------------------------------ running JavaScript
def run_js(body, slot):
    """Run a bit of JavaScript in the visitor's browser.

    Streamlit does not allow <script> inside st.markdown, so there are two ways:
      - st.html(..., unsafe_allow_javascript=True) on newer Streamlit: the code
        runs in the app page itself.
      - st.components.v1.html on older Streamlit: the code runs in a small hidden
        frame, and reaches the app page through window.parent.
    `slot` is a short unique name: Streamlit needs a different key for each element.
    `body` is written as a function of one argument, w, which is the app page's
    window. We hand it window (new) or window.parent (old).
    """
    new_style = f"<script>(function(w){{{body}}})(window);</script>"
    old_style = f"<script>(function(w){{{body}}})(window.parent);</script>"
    with st.container(key=f"cd-js-{slot}"):
        try:
            st.html(new_style, unsafe_allow_javascript=True)
        except TypeError:
            import streamlit.components.v1 as components
            components.html(old_style, height=0)


def defaults_js():
    """Step 1 of Consent Mode: everything denied. Must run before any Google tag."""
    return (
        "if (w.__cdConsentDefaults) return;"          # run only once per page
        "w.__cdConsentDefaults = true;"
        "w.dataLayer = w.dataLayer || [];"
        "w.gtag = w.gtag || function(){ w.dataLayer.push(arguments); };"
        f"w.gtag('consent', 'default', {json.dumps(consent_mode_signals(False))});"
    )


def choice_js(analytics, save_cookie):
    """Step 2 of Consent Mode: tell Google the visitor's choice.

    If save_cookie is True we also write the first-party cookie. We only do that
    straight after the visitor clicks, not on every rerun.
    """
    signals = json.dumps(consent_mode_signals(analytics))
    cookie_line = ""
    if save_cookie:
        cookie_line = (
            "var secure = w.location.protocol === 'https:' ? '; Secure' : '';"
            f"w.document.cookie = {json.dumps(COOKIE_NAME)} + '=' + "
            f"encodeURIComponent({json.dumps(encode_choice(analytics))}) + "
            f"'; Max-Age={COOKIE_DAYS * 86400}; Path=/; SameSite=Lax' + secure;"
        )
    return (
        "w.dataLayer = w.dataLayer || [];"
        "w.gtag = w.gtag || function(){ w.dataLayer.push(arguments); };"
        f"w.gtag('consent', 'update', {signals});"
        f"{cookie_line}"
    )


# -------------------------------------------------------------- remembered choice
def _start_state():
    """On the first run of a visit, read the saved cookie (if any)."""
    if "consent_ready" in st.session_state:
        return
    try:
        raw = st.context.cookies.get(COOKIE_NAME)
    except Exception:
        raw = None                      # old Streamlit without st.context.cookies
    st.session_state.consent = decode_choice(raw)   # True, False or None
    st.session_state.consent_settings_open = False
    st.session_state.consent_banner_open = False
    st.session_state.consent_save_cookie = False
    st.session_state.consent_ready = True


def init():
    """Call near the top of app.py, so the saved choice is known before anything else runs.

    Without this, a returning visitor's saved choice would only be read at the END of the
    first run, and the first events (and the UTM tags) of that visit would be missed.
    """
    if config.consent_enabled():
        _start_state()


def analytics_allowed():
    """Other code asks this before it records anything. True only after Accept."""
    return config.consent_enabled() and st.session_state.get("consent") is True


def _choose(analytics):
    st.session_state.consent = analytics
    st.session_state.consent_banner_open = False
    st.session_state.consent_settings_open = False
    st.session_state.consent_save_cookie = True     # write the cookie on the next draw


def accept_all():
    _choose(True)


def reject_all():
    _choose(False)


def save_settings():
    _choose(bool(st.session_state.get("consent_toggle_analytics", False)))


def open_settings():
    """Used by the footer link: show the banner again, with the settings open."""
    st.session_state.consent_toggle_analytics = bool(st.session_state.get("consent"))
    st.session_state.consent_banner_open = True
    st.session_state.consent_settings_open = True


def show_settings_panel():
    st.session_state.consent_settings_open = True
    st.session_state.consent_toggle_analytics = bool(st.session_state.get("consent"))


# --------------------------------------------------------------------- drawing
BANNER_CSS = """
<style>
.st-key-consent-banner {
    position: fixed; left: 50%; bottom: 1rem; transform: translateX(-50%);
    width: min(48rem, 94vw); z-index: 1000000;
    background: #ffffff; color: #1b1b1b !important;
    border: 2px solid #1b1b1b; border-radius: 14px;
    padding: 1.1rem 1.3rem 1.2rem 1.3rem;
    box-shadow: 0 10px 40px rgba(0,0,0,0.28);
}
.st-key-consent-banner p, .st-key-consent-banner label, .st-key-consent-banner span,
.st-key-consent-banner small { color: #1b1b1b !important; font-family: sans-serif !important;
    letter-spacing: normal !important; text-transform: none !important; }
.st-key-consent-banner h3 { color: #1b1b1b !important; font-family: sans-serif !important;
    font-size: 1.15rem !important; margin: 0 0 0.4rem 0 !important; padding: 0 !important;
    text-transform: none !important; letter-spacing: normal !important; }
/* Accept all and Reject all get exactly the same style on purpose */
.st-key-consent-accept button, .st-key-consent-reject button, .st-key-consent-save button {
    background: #1b1b1b !important; color: #ffffff !important; border: 2px solid #1b1b1b !important;
    border-radius: 10px !important; box-shadow: none !important; width: 100%;
    padding: 0.55rem 1rem !important; }
.st-key-consent-accept button p, .st-key-consent-reject button p, .st-key-consent-save button p {
    color: #ffffff !important; font-weight: 700 !important; }
.st-key-consent-settings button { background: transparent !important; border: none !important;
    box-shadow: none !important; text-decoration: underline; width: 100%; }
.st-key-consent-settings button p { color: #1b1b1b !important; }
.stApp .block-container { padding-bottom: 16rem !important; }
</style>
"""

JS_HIDE_CSS = "<style>[class*=\"st-key-cd-js\"] { display: none; }</style>"


def _banner():
    st.markdown(BANNER_CSS, unsafe_allow_html=True)
    with st.container(key="consent-banner"):
        st.markdown("### Cookies and analytics")
        st.markdown(
            "Closet Deck works without any tracking. With your OK, I would also like to "
            "count anonymous visits and clicks (Google Analytics) to learn which parts "
            "of the site people use. You can say no and still use everything. "
            "You can change your mind at any time with the link at the bottom of the page. "
            "Details are in the privacy notice.")
        if st.session_state.consent_settings_open:
            st.markdown("**Necessary:** remembers this choice. Always on.")
            st.toggle("Analytics: anonymous visit and click statistics",
                      key="consent_toggle_analytics")      # starts switched off
            with st.container(key="consent-save"):
                st.button("Save my choice", on_click=save_settings, use_container_width=True)
        else:
            left, middle, right = st.columns(3)
            with left:
                with st.container(key="consent-accept"):
                    st.button("Accept all", on_click=accept_all, use_container_width=True)
            with middle:
                with st.container(key="consent-reject"):
                    st.button("Reject all", on_click=reject_all, use_container_width=True)
            with right:
                with st.container(key="consent-settings"):
                    st.button("Settings", on_click=show_settings_panel, use_container_width=True)


def render():
    """Call once per run, at the end of app.py. Does nothing if the switch is off."""
    if not config.consent_enabled():
        return
    _start_state()
    st.markdown(JS_HIDE_CSS, unsafe_allow_html=True)

    # 1. Always first: tell Google everything is denied.
    run_js(defaults_js(), slot="defaults")

    # 2. If the visitor has chosen (now or on an earlier visit), announce it.
    choice = st.session_state.consent
    if choice is not None:
        save_cookie = st.session_state.consent_save_cookie
        run_js(choice_js(choice, save_cookie), slot="choice")
        st.session_state.consent_save_cookie = False

    # 3. Ask, if there is no choice yet, or if the visitor reopened the settings.
    if choice is None or st.session_state.consent_banner_open:
        _banner()

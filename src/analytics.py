"""Google Analytics 4 (GA4) for Closet Deck.

The rules this file follows, in plain words:
  1. NOTHING is sent unless ALL of these are true: the consent switch is on, the GA4
     switch is on, a valid GA4 ID is set, AND the visitor pressed Accept for analytics.
  2. Every event has a fixed list of allowed parameters, and every parameter has a
     fixed list of allowed values. Anything else is dropped. So free text, names or
     emails can never be sent by accident.
  3. The Google script is only added to the page after the visitor accepts.

How events travel:
  Python code calls track("rating_submitted", score=4, ...). That only puts the event
  in a waiting list (a queue). At the end of the run, flush() turns the waiting list
  into one small piece of JavaScript that calls gtag('event', ...) in the browser.
  The plan for every event is in docs/tracking-plan.md.
"""

import json
import re
import uuid

import streamlit as st

import config
import consent

GA_SCRIPT_URL = "https://www.googletagmanager.com/gtag/js?id="

# ------------------------------------------------------------------ allowed values
_BAD = object()          # marks "this value is not allowed"
SLUG = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
UTM_VALUE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,59}$")
UTM_KEYS = ("utm_source", "utm_medium", "utm_campaign", "utm_content")


def _choice(*allowed):
    return lambda value: value if isinstance(value, str) and value in allowed else _BAD


def _int_range(low, high):
    def check(value):
        ok = isinstance(value, int) and not isinstance(value, bool) and low <= value <= high
        return value if ok else _BAD
    return check


def _int_choice(*allowed):
    def check(value):
        ok = isinstance(value, int) and not isinstance(value, bool) and value in allowed
        return value if ok else _BAD
    return check


def _slug(value):
    return value if isinstance(value, str) and SLUG.match(value) else _BAD


def _bool(value):
    return value if isinstance(value, bool) else _BAD


# Every parameter name that may ever be sent, and what its value must look like.
PARAM_RULES = {
    "step": _choice("vibe", "closet", "looks", "add_garment"),
    "slot": _choice("base", "mid", "outer", "bottom", "shoes"),
    "content_type": _choice("vibe"),
    "item_id": _slug,
    "vibe": _slug,
    "round": _int_range(0, 99),
    # Ratings are 1 to 3 (top 3 feature) or 1 to 5 (old scale, used while the
    # CD_FEATURE_TOP3 switch is off). clean_params also checks score <= scale_max.
    "score": _int_range(1, 5),
    "scale_max": _int_choice(3, 5),
    "look_position": _int_range(1, 3),
    "occasion": _choice("daily", "formal", "party", "date", "sport"),
    "style": _int_range(1, 3),
    "temp_band": _choice("below_5", "5_to_14", "15_to_24", "25_plus"),
    "raining": _bool,
    "experiment_id": _slug,
    "variant": _slug,
}

# Every event, and the parameters it may carry. Anything not listed here is never sent.
EVENTS = {
    "step_view": ("step",),
    "select_content": ("content_type", "item_id"),
    "outfit_requested": ("vibe",),
    "looks_refreshed": ("round",),
    "rating_submitted": ("score", "scale_max", "look_position", "occasion", "style",
                         "temp_band", "raining"),
    "experiment_exposure": ("experiment_id", "variant"),        # used from Step 5
    "closet_item_added": ("slot",),        # only the section; never the name, file or photo
}

# Marking an event as a "key event" is done in the GA4 screen (Admin > Events), not in
# code. This list documents which one we mark, and a test checks it matches the plan.
KEY_EVENTS = ("rating_submitted",)


# ------------------------------------------------------------------- pure helpers
def temp_band(temp_c):
    """Turn a temperature into a coarse band, so we never send the exact slider value."""
    if temp_c < 5:
        return "below_5"
    if temp_c < 15:
        return "5_to_14"
    if temp_c < 25:
        return "15_to_24"
    return "25_plus"


def clean_params(event, params):
    """Keep only allowed parameters with allowed values. Returns None for unknown events."""
    if event not in EVENTS:
        return None
    cleaned = {}
    for name, value in params.items():
        if name not in EVENTS[event]:
            continue                                   # not allowed for this event: drop
        checked = PARAM_RULES[name](value)
        if checked is not _BAD:
            cleaned[name] = checked                    # invalid value: dropped too
    # A score only makes sense together with its scale: 4 is fine out of 5 but
    # impossible out of 3. Without a valid scale we cannot read the score, so drop it.
    if "score" in cleaned and cleaned["score"] > cleaned.get("scale_max", 0):
        del cleaned["score"]
    return cleaned


def clean_utm_value(value):
    """A UTM value is kept only if it is short, lowercase letters, digits, - _ or ."""
    if not isinstance(value, str):
        return None
    value = value.strip().lower()
    return value if UTM_VALUE.match(value) else None


def _js_safe(data):
    """JSON text that is safe inside a <script> tag."""
    return json.dumps(data).replace("</", "<\\/")


def loader_js(ga_id, debug):
    """Add the Google script (once) and start GA4. Only used after analytics consent."""
    settings = {"debug_mode": True} if debug else {}
    return (
        "w.dataLayer = w.dataLayer || [];"
        "w.gtag = w.gtag || function(){ w.dataLayer.push(arguments); };"
        f"var id = {_js_safe(ga_id)};"
        "w['ga-disable-' + id] = false;"
        "if (!w.__cdGaLoaded) {"
        "  w.__cdGaLoaded = true;"
        "  var s = w.document.createElement('script');"
        "  s.async = true;"
        f"  s.src = {_js_safe(GA_SCRIPT_URL)} + id;"
        "  w.document.head.appendChild(s);"
        "  w.gtag('js', new Date());"
        f"  w.gtag('config', id, {_js_safe(settings)});"
        "}"
    )


def events_js(events):
    """Send the waiting events. Each event has a unique id, so none can be sent twice."""
    return (
        "w.dataLayer = w.dataLayer || [];"
        "w.gtag = w.gtag || function(){ w.dataLayer.push(arguments); };"
        "w.__cdSent = w.__cdSent || {};"
        f"var events = {_js_safe(events)};"
        "events.forEach(function(e){"
        "  if (w.__cdSent[e.id]) { return; }"
        "  w.__cdSent[e.id] = true;"
        "  w.gtag('event', e.name, e.params);"
        "});"
    )


def off_js(ga_id):
    """Switch Google's script off and remove its cookies (used after Reject or withdrawal)."""
    return (
        f"w['ga-disable-' + {_js_safe(ga_id)}] = true;"
        "var names = w.document.cookie.split(';').map(function(c){ return c.split('=')[0].trim(); })"
        "  .filter(function(n){ return n === '_ga' || n === '_gid' || n.indexOf('_ga_') === 0; });"
        "var host = w.location.hostname;"
        "var parts = host.split('.');"
        "names.forEach(function(n){"
        "  var base = n + '=; Max-Age=0; Path=/';"
        "  w.document.cookie = base;"
        "  w.document.cookie = base + '; Domain=' + host;"
        "  if (parts.length > 2) { w.document.cookie = base + '; Domain=.' + parts.slice(-2).join('.'); }"
        "});"
    )


# -------------------------------------------------------------- Streamlit side
def enabled():
    """True only when it is allowed to record. This is the one gate for everything."""
    return (config.consent_enabled()
            and config.ga4_enabled()
            and config.ga4_measurement_id() is not None
            and consent.analytics_allowed())


def capture_utm():
    """Remember the UTM tags from the landing link, but only after analytics consent."""
    if not enabled() or "cd_utm" in st.session_state:
        return
    found = {}
    for key in UTM_KEYS:
        value = clean_utm_value(st.query_params.get(key))
        if value:
            found[key] = value
    st.session_state.cd_utm = found          # may be empty: it means "looked, none there"


def track(event, **params):
    """Queue one event. Returns True if it was queued, False if analytics is not allowed."""
    if not enabled():
        return False
    cleaned = clean_params(event, params)
    if cleaned is None:
        return False
    cleaned.update(st.session_state.get("cd_utm", {}))      # channel tags ride along
    queue = st.session_state.setdefault("cd_ga_queue", [])
    queue.append({"id": uuid.uuid4().hex, "name": event, "params": cleaned})
    return True


def track_step(step):
    """Record a step_view when the visitor arrives on a new screen (not on every rerun)."""
    if st.session_state.get("cd_last_step") == step:
        return
    if track("step_view", step=step):
        st.session_state.cd_last_step = step


def flush():
    """Call at the very end of app.py, after consent.render()."""
    ga_id = config.ga4_measurement_id()
    if not (config.consent_enabled() and config.ga4_enabled() and ga_id):
        return
    if consent.analytics_allowed():
        consent.run_js(loader_js(ga_id, config.ga4_debug()), slot="ga-load")
        events = st.session_state.get("cd_ga_queue", [])
        if events:
            count = st.session_state.get("cd_flush_count", 0) + 1
            st.session_state.cd_flush_count = count
            consent.run_js(events_js(events), slot=f"ga-events-{count}")
            st.session_state.cd_ga_queue = []
    elif st.session_state.get("consent") is False:
        consent.run_js(off_js(ga_id), slot="ga-off")

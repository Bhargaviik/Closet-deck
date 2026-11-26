"""Tests for the pure parts of src/analytics.py and the gate that decides what may be sent."""

import json
import re

import analytics
import config
import consent


class FakeState(dict):
    """A stand-in for st.session_state (a dict that also allows state.name access)."""
    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name)

    def __setattr__(self, name, value):
        self[name] = value


class FakeStreamlit:
    def __init__(self):
        self.session_state = FakeState()
        self.query_params = {}


def allow_everything(monkeypatch):
    fake = FakeStreamlit()
    monkeypatch.setattr(analytics, "st", fake)
    monkeypatch.setenv("CD_CONSENT_ENABLED", "1")
    monkeypatch.setenv("CD_GA4_ENABLED", "1")
    monkeypatch.setenv("GA4_MEASUREMENT_ID", "G-TEST123456")
    monkeypatch.setattr(consent, "analytics_allowed", lambda: True)
    return fake


# ---- the schema
def test_every_event_only_lists_known_parameters():
    for event, names in analytics.EVENTS.items():
        for name in names:
            assert name in analytics.PARAM_RULES, (event, name)


def test_events_match_the_approved_plan():
    assert set(analytics.EVENTS) == {"step_view", "select_content", "outfit_requested",
                                     "looks_refreshed", "rating_submitted", "experiment_exposure",
                                     "closet_item_added"}
    assert analytics.KEY_EVENTS == ("rating_submitted",)


def test_closet_item_added_sends_only_a_known_slot():
    assert analytics.clean_params("closet_item_added", {"slot": "shoes"}) == {"slot": "shoes"}
    # a name, a file name or an unknown slot never get through
    assert analytics.clean_params("closet_item_added", dict(
        slot="hat", name="white sneakers", file="IMG_0042.jpg")) == {}


# ---- cleaning parameters (this is what keeps personal data out)
def test_valid_params_pass():
    cleaned = analytics.clean_params("rating_submitted", dict(
        score=4, scale_max=5, look_position=2, occasion="party", style=3,
        temp_band="15_to_24", raining=False))
    assert cleaned["score"] == 4 and cleaned["raining"] is False and len(cleaned) == 7


def test_three_point_rating_passes():
    cleaned = analytics.clean_params("rating_submitted", dict(score=3, scale_max=3))
    assert cleaned == {"score": 3, "scale_max": 3}


def test_score_above_its_scale_is_dropped():
    # 4 is a valid score out of 5 but impossible out of 3
    assert analytics.clean_params("rating_submitted", dict(score=4, scale_max=3)) == {"scale_max": 3}


def test_score_without_a_valid_scale_is_dropped():
    assert analytics.clean_params("rating_submitted", dict(score=2)) == {}
    assert analytics.clean_params("rating_submitted", dict(score=2, scale_max=4)) == {}


def test_top3_switch_is_off_by_default(monkeypatch):
    monkeypatch.delenv("CD_FEATURE_TOP3", raising=False)
    assert config.feature_top3() is False
    monkeypatch.setenv("CD_FEATURE_TOP3", "1")
    assert config.feature_top3() is True


def test_free_text_is_dropped():
    assert analytics.clean_params("rating_submitted", {"occasion": "my email is a@b.de"}) == {}
    assert analytics.clean_params("step_view", {"step": "Anna's closet"}) == {}


def test_unknown_parameter_is_dropped():
    assert analytics.clean_params("step_view", {"step": "vibe", "email": "a@b.de"}) == {"step": "vibe"}


def test_parameter_from_another_event_is_dropped():
    assert analytics.clean_params("step_view", {"score": 3}) == {}


def test_out_of_range_numbers_and_wrong_types_are_dropped():
    cleaned = analytics.clean_params("rating_submitted", dict(
        score=99, look_position=0, style="2", raining="yes", scale_max=True))
    assert cleaned == {}


def test_unknown_event_is_refused():
    assert analytics.clean_params("purchase", {"score": 1}) is None


def test_temperature_is_bucketed():
    assert [analytics.temp_band(t) for t in (-5, 4, 5, 14, 15, 24, 25, 40)] == [
        "below_5", "below_5", "5_to_14", "5_to_14", "15_to_24", "15_to_24", "25_plus", "25_plus"]


# ---- UTM values
def test_utm_values_are_checked():
    assert analytics.clean_utm_value("LinkedIn ") == "linkedin"
    assert analytics.clean_utm_value("2026-12-launch") == "2026-12-launch"
    for bad in ("", "a b", "<script>", "x" * 61, None, 5, "-start"):
        assert analytics.clean_utm_value(bad) is None


# ---- the generated JavaScript
def test_script_text_cannot_break_out_of_script_tag():
    js = analytics.events_js([{"id": "1", "name": "x", "params": {"a": "</script><b>"}}])
    assert "</script" not in js.lower()


def test_loader_adds_google_script_only_inside_the_loader():
    js = analytics.loader_js("G-TEST123456", debug=False)
    assert "googletagmanager.com/gtag/js" in js and "G-TEST123456" in js
    assert "debug_mode" not in js
    assert "debug_mode" in analytics.loader_js("G-TEST123456", debug=True)


def test_events_script_guards_against_duplicates():
    js = analytics.events_js([{"id": "abc", "name": "step_view", "params": {"step": "vibe"}}])
    assert "__cdSent" in js and "gtag('event'" in js


def test_off_script_disables_and_clears_cookies():
    js = analytics.off_js("G-TEST123456")
    assert "ga-disable-" in js and "Max-Age=0" in js


# ---- the gate: nothing is queued unless every condition holds
def test_nothing_queued_when_analytics_not_accepted(monkeypatch):
    fake = allow_everything(monkeypatch)
    monkeypatch.setattr(consent, "analytics_allowed", lambda: False)
    assert analytics.track("step_view", step="vibe") is False
    assert fake.session_state.get("cd_ga_queue") is None


def test_nothing_queued_when_ga4_switch_off(monkeypatch):
    fake = allow_everything(monkeypatch)
    monkeypatch.delenv("CD_GA4_ENABLED")
    assert analytics.track("step_view", step="vibe") is False


def test_nothing_queued_without_valid_id(monkeypatch):
    allow_everything(monkeypatch)
    monkeypatch.setenv("GA4_MEASUREMENT_ID", "not-an-id")
    assert analytics.track("step_view", step="vibe") is False


def test_nothing_queued_when_consent_switch_off(monkeypatch):
    allow_everything(monkeypatch)
    monkeypatch.delenv("CD_CONSENT_ENABLED")
    assert analytics.track("step_view", step="vibe") is False


def test_event_is_queued_with_unique_id_and_utm(monkeypatch):
    fake = allow_everything(monkeypatch)
    fake.session_state.cd_utm = {"utm_source": "linkedin", "utm_campaign": "2026-12-launch"}
    assert analytics.track("step_view", step="vibe") is True
    assert analytics.track("step_view", step="closet") is True
    queue = fake.session_state.cd_ga_queue
    assert queue[0]["id"] != queue[1]["id"]
    assert queue[0]["params"] == {"step": "vibe", "utm_source": "linkedin",
                                  "utm_campaign": "2026-12-launch"}


def test_step_view_is_sent_once_per_step_and_retried_after_consent(monkeypatch):
    fake = allow_everything(monkeypatch)
    monkeypatch.setattr(consent, "analytics_allowed", lambda: False)
    analytics.track_step("vibe")                     # no consent yet: not sent, not remembered
    assert "cd_last_step" not in fake.session_state
    monkeypatch.setattr(consent, "analytics_allowed", lambda: True)
    analytics.track_step("vibe")                     # consent arrived: now it is sent
    analytics.track_step("vibe")                     # same step again: not sent twice
    assert len(fake.session_state.cd_ga_queue) == 1


def test_utm_is_only_captured_with_consent(monkeypatch):
    fake = allow_everything(monkeypatch)
    fake.query_params = {"utm_source": "Instagram", "utm_medium": "bad value!", "other": "x"}
    monkeypatch.setattr(consent, "analytics_allowed", lambda: False)
    analytics.capture_utm()
    assert "cd_utm" not in fake.session_state
    monkeypatch.setattr(consent, "analytics_allowed", lambda: True)
    analytics.capture_utm()
    assert fake.session_state.cd_utm == {"utm_source": "instagram"}

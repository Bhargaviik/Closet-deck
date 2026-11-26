"""Tests for the pure (no browser, no Streamlit page) parts of the consent code."""

import config
import consent


# ---- cookie value: encode and decode
def test_roundtrip_accept_and_reject():
    assert consent.decode_choice(consent.encode_choice(True)) is True
    assert consent.decode_choice(consent.encode_choice(False)) is False


def test_cookie_as_the_browser_stores_it_is_understood():
    assert consent.decode_choice("v1%3Aanalytics%3D1") is True
    assert consent.decode_choice("v1%3Aanalytics%3D0") is False


def test_missing_or_damaged_cookie_means_ask_again():
    for bad in (None, "", "garbage", "v1:analytics=2", "v1:analytics=", "analytics=1", 5):
        assert consent.decode_choice(bad) is None


def test_old_version_cookie_is_ignored():
    assert consent.decode_choice("v0:analytics=1") is None
    assert consent.decode_choice("v999:analytics=1") is None


# ---- Google Consent Mode v2 signals
def test_all_four_signals_are_present():
    assert set(consent.consent_mode_signals(False)) == {
        "ad_storage", "analytics_storage", "ad_user_data", "ad_personalization"}


def test_reject_denies_everything():
    assert set(consent.consent_mode_signals(False).values()) == {"denied"}


def test_accept_only_grants_analytics():
    signals = consent.consent_mode_signals(True)
    assert signals["analytics_storage"] == "granted"
    assert signals["ad_storage"] == "denied"
    assert signals["ad_user_data"] == "denied"
    assert signals["ad_personalization"] == "denied"


# ---- the JavaScript text we generate
def test_defaults_script_denies_before_anything_else():
    js = consent.defaults_js()
    assert "'consent', 'default'" in js
    assert '"analytics_storage": "denied"' in js
    assert "granted" not in js


def test_choice_script_writes_cookie_only_when_asked():
    assert "document.cookie" in consent.choice_js(True, save_cookie=True)
    assert "document.cookie" not in consent.choice_js(True, save_cookie=False)


def test_cookie_is_first_party_with_expiry_and_samesite():
    js = consent.choice_js(False, save_cookie=True)
    assert "SameSite=Lax" in js
    assert f"Max-Age={consent.COOKIE_DAYS * 86400}" in js
    assert "Domain=" not in js            # no Domain attribute = stays on this site only


# ---- settings switches
def test_switch_is_off_by_default(monkeypatch):
    monkeypatch.delenv("CD_CONSENT_ENABLED", raising=False)
    assert config.consent_enabled() is False


def test_switch_reads_environment(monkeypatch):
    for value in ("1", "true", "YES", " on "):
        monkeypatch.setenv("CD_CONSENT_ENABLED", value)
        assert config.consent_enabled() is True
    monkeypatch.setenv("CD_CONSENT_ENABLED", "0")
    assert config.consent_enabled() is False


def test_ga4_id_must_have_the_right_shape(monkeypatch):
    monkeypatch.setenv("GA4_MEASUREMENT_ID", "G-ABC123XYZ9")
    assert config.ga4_measurement_id() == "G-ABC123XYZ9"
    for bad in ("", "UA-123456-1", "G-", "g-abc123xyz9", "G-ABC'; alert(1)//"):
        monkeypatch.setenv("GA4_MEASUREMENT_ID", bad)
        assert config.ga4_measurement_id() is None


# ---- init() must read the saved choice before the page runs
def test_init_does_nothing_when_switch_is_off(monkeypatch):
    class Fake:
        session_state = {}
    monkeypatch.setattr(consent, "st", Fake())
    monkeypatch.delenv("CD_CONSENT_ENABLED", raising=False)
    consent.init()
    assert Fake.session_state == {}

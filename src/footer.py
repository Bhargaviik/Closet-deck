"""The small links at the bottom of every page: privacy notice and cookie settings."""

import streamlit as st

import config
import consent

def footer_css(text_colour):
    """The footer links take the current vibe's text colour, so they are readable on every theme."""
    return f"""
<style>
.st-key-site-footer {{ padding: 2.5rem 6vw 1rem 6vw; }}
.st-key-site-footer button {{ background: transparent !important; border: none !important;
    box-shadow: none !important; text-decoration: underline; padding: 0 !important;
    min-height: 0 !important; }}
.st-key-site-footer button p {{ font-size: 0.85rem !important; color: {text_colour} !important; }}
</style>
"""


def open_privacy():
    if st.session_state.page != "privacy":
        st.session_state.page_before_privacy = st.session_state.page
    st.session_state.page = "privacy"


def render(text_colour):
    if not config.consent_enabled():
        return
    st.markdown(footer_css(text_colour), unsafe_allow_html=True)
    with st.container(key="site-footer"):
        left, right, _ = st.columns([1, 1.3, 6])
        left.button("Privacy notice", key="footer-privacy", on_click=open_privacy)
        right.button("Cookie settings", key="footer-cookies", on_click=consent.open_settings)

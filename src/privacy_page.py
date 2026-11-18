"""The privacy notice page.

THIS IS A PLACEHOLDER. Edit the wording, and fill in every [BRACKET].
A public website in Germany also needs an Impressum (legal notice). Check the
current rules with a primary source before you publish (see docs/consent-note.md).
"""

import streamlit as st

import config

NOTICE = """
# Privacy notice

*Draft text. Last changed: [DATE]. [EDIT THIS PAGE BEFORE SHARING THE SITE WIDELY.]*

## Who is responsible
[YOUR FULL NAME], [YOUR ADDRESS], [YOUR EMAIL]. Closet Deck is a personal project.

## What is stored on your device
| What | Why | How long |
| --- | --- | --- |
| A cookie called `closetdeck_consent` | Remembers whether you accepted or rejected analytics, so the banner does not ask again on every visit. It is needed for your choice to work, so it is set without asking. | 180 days |

## What is stored on the server
When you rate a look, one line is added to a file on the server: the time, the
temperature and weather you chose, the occasion, style, layers and colour you chose,
the outfit shown and the score you gave it. It contains no name, email address or
IP address.

## Analytics (only if you accept)
[DRAFT. This applies once Google Analytics is switched on in a later step.]
If you accept, Google Analytics 4 records anonymous events such as "outfit requested"
and "look rated", and where the visit came from (for example a link on LinkedIn).
Google sets cookies named `_ga` and `_ga_` followed by letters and numbers.
The purpose is to learn which parts of the site are used. If you reject, none of this
is recorded and nothing is set. Google LLC / Google Ireland Limited provides the tool:
[ADD LINK TO GOOGLE'S PRIVACY TERMS AND STATE WHERE DATA IS PROCESSED AFTER CHECKING].

## Hosting
The site is hosted on Streamlit Community Cloud. The host processes technical
connection data, such as your IP address, to deliver the page.
[CHECK THE HOST'S CURRENT PRIVACY TERMS AND LINK THEM HERE.]

## Your choices and rights
You can change or withdraw your choice at any time with "Cookie settings" at the bottom
of every page. [ADD YOUR RIGHTS UNDER THE GDPR (access, deletion, objection, complaint to a
data protection authority) AFTER CHECKING THE CURRENT TEXT.]
"""


def go_back():
    st.session_state.page = st.session_state.get("page_before_privacy", "vibe")


def render():
    with st.container(key="privacy-wrap"):
        st.button("Back", key="privacy-back", on_click=go_back)
        st.markdown(NOTICE)

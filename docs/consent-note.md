# Consent note (Step 1)

This note explains what the consent banner does, which signals it sets, and what
you must check against current sources. **It is not legal advice.** I wrote it from
general knowledge and could not look up the live legal texts, so every point under
"Verify" needs a primary source before you rely on it.

## What the banner does

- **Switch:** it only runs when `CD_CONSENT_ENABLED` is `1` (environment variable
  locally, or a Streamlit secret on Cloud). Off means the app behaves exactly as before.
- **First visit:** a banner appears with three choices: *Accept all*, *Reject all* and
  *Settings*. Accept and Reject have the same size, colour and position in the row.
- **Settings:** shows what is always on (the cookie that remembers your choice) and one
  analytics toggle. It starts switched **off**. Nothing is pre-ticked.
- **Remembering:** the choice is stored in one first-party cookie, `closetdeck_consent`,
  for 180 days. On the next visit the app reads it and does not ask again.
- **Changing your mind:** "Cookie settings" at the bottom of every page reopens the
  banner with the settings open. Saving a new choice overwrites the cookie.
- **Privacy notice:** "Privacy notice" at the bottom opens a placeholder page. It has
  `[BRACKETS]` where you must add your own details.

## Consent signals (Google Consent Mode v2)

| Signal | Before a choice | Accept all | Reject all |
| --- | --- | --- | --- |
| `analytics_storage` | denied | granted | denied |
| `ad_storage` | denied | denied | denied |
| `ad_user_data` | denied | denied | denied |
| `ad_personalization` | denied | denied | denied |

Order of events in the page:
1. `consent default` with all four **denied** runs first, before any Google tag.
2. After a choice, `consent update` announces it (and on later visits, as soon as the
   saved cookie is read).

The three advertising signals stay denied always, because Closet Deck shows no ads.

## What Step 1 does not do yet

- **No Google tag is loaded.** GA4 arrives in Step 2. So right now the banner stores and
  announces the choice, and nothing is sent to Google. The browser test confirmed that
  no request to any Google host is made.
- **Basic mode, not advanced.** In Step 2 the Google script will load only after
  analytics consent, so nothing can be set or sent before that. Google's "advanced"
  mode loads the tag earlier and sends cookieless pings; I chose not to, because your
  brief says nothing may fire before the visitor opts in.
- **The A/B test (Step 5)** reads `consent.analytics_allowed()`. If it is False, the
  visitor sees the control version and no ID is stored.

## How it works in Streamlit (for interviews)

- Streamlit cannot set cookies from Python. So Python draws the banner and tracks the
  choice in `st.session_state`, and a small piece of JavaScript writes the cookie.
- On a new visit, Python reads the cookie back with `st.context.cookies`. That needs a
  fairly recent Streamlit, which is why `requirements.txt` asks for `streamlit>=1.37`.
- The JavaScript runs through `st.html(..., unsafe_allow_javascript=True)` on newer
  Streamlit. On older versions the code falls back to `st.components.v1.html`, which
  reaches the page through `window.parent`.
- Both routes passed the same 21 browser checks in my test. That test ran on one
  Streamlit version in my sandbox, not on Streamlit Community Cloud.

## Things I tested

- 13 unit tests (`python -m pytest`): cookie encode and decode, the four signals, the
  generated JavaScript text, and the settings switches.
- A real-browser run: banner on first visit, default-denied before anything else,
  Accept and Reject equal in size and colour, cookie value after each choice,
  choice remembered after reload, settings reopen from the footer, privacy page and
  Back, the closet page still works, and switch off means no banner, no footer, no cookie.

## Verify against primary sources

I could not confirm these in this session. Please check each one.

1. **TDDDG §25** (Germany): consent is needed before storing or reading information on a
   visitor's device, except where strictly necessary. Check the current text on
   gesetze-im-internet.de.
2. **ePrivacy Directive, Article 5(3)**: the EU rule behind it.
3. **GDPR consent rules** (Articles 4(11) and 7): consent must be freely given,
   specific, informed and as easy to withdraw as to give.
4. **A data protection authority source.** The German DSK publishes guidance for
   telemedia and cookie banners. Check the latest version, especially on whether
   "Reject all" must be on the first layer, and on wording. Also see your state's
   authority (Berlin: the Berliner Beauftragte für Datenschutz und Informationsfreiheit).
5. **Whether the consent cookie itself needs consent.** My understanding is that a cookie
   storing only the consent choice is strictly necessary, but confirm.
6. **Impressum.** A public website in Germany usually needs a legal notice. Check the
   current rule (the DDG, which replaced the TMG) and add one.
7. **Google's current Consent Mode requirements** on Google's own documentation pages.
8. **Hosting provider terms.** Check what Streamlit Community Cloud processes and add
   the correct link to the privacy notice.
9. **Cookie lifetime.** I used 180 days. Check whether current guidance suggests a
   shorter period before asking again.

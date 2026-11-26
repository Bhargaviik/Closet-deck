# Tracking plan: Closet Deck

What the app measures, why, and how to check each event. Nothing is sent unless the visitor accepted analytics in the consent banner.

## Switches (all default OFF)

| Setting | Meaning |
|---|---|
| `CD_CONSENT_ENABLED=1` | Show the consent banner and footer links |
| `CD_GA4_ENABLED=1` | Allow GA4 (still needs consent + a valid ID) |
| `GA4_MEASUREMENT_ID=G-XXXXXXXXXX` | Your GA4 web stream ID |
| `CD_GA4_DEBUG=1` | Mark events for GA4 DebugView (use locally only) |
| `CD_FEATURE_TOP3=1` | Rate looks on 1 to 3 instead of 1 to 5 (changes `rating_submitted`) |
| `CD_FEATURE_ADD_GARMENT=1` | "Add a garment" page (local only; adds `closet_item_added` and the `add_garment` step) |

Set them as environment variables locally, or in Streamlit Cloud under *App settings > Secrets*.

## Events

| Event | Fires when | Parameters | Key event? | Why |
|---|---|---|---|---|
| `step_view` | A step is shown (vibe, closet, looks, add_garment) | `step` | no | Funnel: where do people drop off? |
| `select_content` | A vibe is picked | `content_type=vibe`, `item_id` | no | Primary metric of experiment 01 |
| `outfit_requested` | "Get my outfit" is clicked | `vibe` | no | Funnel step |
| `looks_refreshed` | "Show me more" is clicked | `round` | no | Engagement |
| `rating_submitted` | A rating is saved | `score`, `scale_max`, `look_position`, `occasion`, `style`, `temp_band`, `raining` | **yes** | The one conversion. `scale_max` is 3 when `CD_FEATURE_TOP3` is on (1 bad, 2 meh, 3 awesome), otherwise 5. A `score` above its `scale_max` is dropped. Never average scores across the two scales. |
| `experiment_exposure` | A visitor is assigned a test variant (Step 5) | `experiment_id`, `variant` | no | Needed to compare variants |
| `closet_item_added` | A garment is saved on the "Add a garment" page | `slot` (base, mid, outer, bottom, shoes) | no | Which sections grow. Never the name, file name or photo |

Every event also carries `utm_source`, `utm_medium`, `utm_campaign`, `utm_content` if the visit had valid ones.

Never sent: free text, photos, file names, exact temperature (only a band), IP or any ID of our own. Each parameter is checked against a whitelist in `src/analytics.py` (`PARAM_RULES`); a value that fails the rule is dropped.

Reserved for later features: `share`, `gap_finder_viewed`.

## GA4 setup (one time)

1. Admin > Data streams > Web: create the stream, copy the `G-...` ID.
2. Admin > Events: after the first `rating_submitted` arrives, switch **Mark as key event** on. Leave every other event unmarked.
3. Admin > Custom definitions: register event-scoped dimensions `step`, `item_id`, `vibe`, `score`, `look_position`, `occasion`, `style`, `temp_band`, `variant`, `experiment_id`. Without this they exist in BigQuery but not in GA4 reports.
4. Admin > Data collection > Data retention: set to 2 months (the shortest) unless you need more.
5. Admin > Data settings > Data collection: leave Google signals OFF. Ads features are never used here.
6. Admin > Product links > BigQuery: link a project (this is the real data source for Step 6).

## How to verify each event

1. Run with `CD_CONSENT_ENABLED=1 CD_GA4_ENABLED=1 CD_GA4_DEBUG=1 GA4_MEASUREMENT_ID=G-...`.
2. Open GA4 > Admin > DebugView.
3. In the app: reject analytics, click around. DebugView must stay empty.
4. Clear the cookie, accept analytics, then walk the flow: pick a vibe, get outfit, rate, show more. Each row of the table above must appear once per action.
5. Open the app with `?utm_source=friend&utm_medium=messenger&utm_campaign=2026-12-test` and check the UTM parameters on the events.
6. Open the privacy page, withdraw consent: events stop, `_ga` cookies disappear.

## Known limits

- Basic consent mode: when analytics is declined nothing is sent, so GA4 cannot show your consent rate. Count it yourself if you need it (e.g. a server-side counter without identifiers).
- On Streamlit Cloud the app runs inside an iframe, so `page_location` may show the Streamlit host rather than your clean URL. UTM values are read by the app and attached explicitly, so attribution still works.
- Events arrive only from visitors who accepted. Results describe that group.

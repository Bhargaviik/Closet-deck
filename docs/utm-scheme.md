# UTM scheme: Closet Deck

UTM tags say where a visit came from. Rule: every link you share gets tags, built with the tool, never typed by hand.

## Parameters

| Parameter | Rule | Allowed values |
|---|---|---|
| `utm_source` | where the link lives | instagram, linkedin, whatsapp, newsletter, github, htw-mail, poster, friend, portfolio |
| `utm_medium` | the type of channel | social, email, qr, messenger, referral, bio-link |
| `utm_campaign` | `YYYY-MM-short-name`, lowercase, name up to 24 chars | e.g. `2026-12-launch-post` |
| `utm_content` | optional, tells two links in one campaign apart; lowercase-hyphen, up to 40 chars | e.g. `post1` |

`utm_term` is not used (it is for paid search keywords). Always lowercase: GA4 treats `Instagram` and `instagram` as different sources.
Never put a person's name, email or any personal detail in a tag. (The `dad` example below is a label for a link, not data about a visitor; use a neutral label if the link will be forwarded widely.)

## Build a link

```
python tools/utm_builder.py --url https://closet-deck.streamlit.app/ \
  --source instagram --medium social --campaign 2026-12-bio-link --content bio --register
```

`--register` appends the link to `exports/utm_register.csv` so you can see later what you shared. A wrong value stops the tool with an explanation.

## Worked examples (base URL is a placeholder: replace with the real app address)

| Where | Link |
|---|---|
| Instagram bio | `https://closet-deck.streamlit.app/?utm_source=instagram&utm_medium=social&utm_campaign=2026-12-bio-link&utm_content=bio` |
| LinkedIn launch post | `...?utm_source=linkedin&utm_medium=social&utm_campaign=2026-12-launch-post&utm_content=post1` |
| WhatsApp family | `...?utm_source=whatsapp&utm_medium=messenger&utm_campaign=2026-12-family-share&utm_content=dad` |
| Newsletter | `...?utm_source=newsletter&utm_medium=email&utm_campaign=2026-12-htw-update` |
| GitHub README | `...?utm_source=github&utm_medium=referral&utm_campaign=2026-12-readme&utm_content=repo` |
| HTW class mail | `...?utm_source=htw-mail&utm_medium=email&utm_campaign=2026-12-class-invite` |
| Poster QR code | `...?utm_source=poster&utm_medium=qr&utm_campaign=2026-12-demo-poster&utm_content=a3` |
| Friends test | `...?utm_source=friend&utm_medium=messenger&utm_campaign=2026-12-friends-test` |
| Portfolio / CV | `...?utm_source=portfolio&utm_medium=referral&utm_campaign=2026-12-cv-link` |
| Instagram stories | `...?utm_source=instagram&utm_medium=bio-link&utm_campaign=2026-12-stories-link&utm_content=story` |

## How the app uses them

UTM values are read from the address only after the visitor accepted analytics, checked against a safe pattern (anything odd is dropped), kept for the visit, and attached to every event. Without consent they are ignored.

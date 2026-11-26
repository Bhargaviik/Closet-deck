"""Build a tagged campaign link (UTM link) and check it against the Closet Deck rules.

The rules (full text in docs/utm-scheme.md):
  - everything lowercase; letters, digits and hyphens only; no spaces
  - utm_source and utm_medium must come from the fixed lists below
  - utm_campaign looks like  [year]-[month]-[short-name],  for example 2026-12-launch
  - utm_content names the variant or creative, for example post-a

Examples:
  python tools/utm_builder.py --url https://closet-deck.streamlit.app/ \\
      --source linkedin --medium social --campaign 2026-12-launch --content post-a
  ... add --register to also save the link in exports/utm_register.csv

Exit code 0 = link built. Exit code 2 = a value broke the rules (nothing is built or saved).
"""

import argparse
import csv
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

# The only allowed values. To add a channel, add it here AND in docs/utm-scheme.md.
ALLOWED_SOURCES = ("instagram", "linkedin", "whatsapp", "newsletter", "github",
                   "htw-mail", "poster", "friend", "portfolio")
ALLOWED_MEDIUMS = ("social", "email", "qr", "messenger", "referral", "bio-link")

SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")          # lowercase words joined by hyphens
CAMPAIGN = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])-([a-z0-9]+(-[a-z0-9]+)*)$")
MAX_NAME_LENGTH = 24                                    # the short-name part of a campaign
MAX_CONTENT_LENGTH = 40

REGISTER_COLUMNS = ["created_at", "base_url", "utm_source", "utm_medium", "utm_campaign",
                    "utm_content", "full_url", "note"]
DEFAULT_REGISTER = Path(__file__).resolve().parent.parent / "exports" / "utm_register.csv"


def check_values(source, medium, campaign, content):
    """Return a list of plain-language problems. An empty list means everything is fine."""
    problems = []
    if source not in ALLOWED_SOURCES:
        problems.append(f"utm_source '{source}' is not allowed. Use one of: "
                        + ", ".join(ALLOWED_SOURCES))
    if medium not in ALLOWED_MEDIUMS:
        problems.append(f"utm_medium '{medium}' is not allowed. Use one of: "
                        + ", ".join(ALLOWED_MEDIUMS))
    match = CAMPAIGN.match(campaign or "")
    if not match:
        problems.append(f"utm_campaign '{campaign}' must look like year-month-short-name, "
                        "for example 2026-12-launch (lowercase, hyphens, month 01 to 12)")
    elif len(match.group(3)) > MAX_NAME_LENGTH:
        problems.append(f"the short name in utm_campaign is longer than {MAX_NAME_LENGTH} characters")
    if content is not None:
        if not SLUG.match(content):
            problems.append(f"utm_content '{content}' must be lowercase words joined by hyphens")
        elif len(content) > MAX_CONTENT_LENGTH:
            problems.append(f"utm_content is longer than {MAX_CONTENT_LENGTH} characters")
    return problems


def check_base_url(url):
    """The link we tag must be a plain web address without UTM tags already on it."""
    parts = urlparse(url or "")
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return [f"the URL '{url}' must start with https:// and include a site name"]
    existing = [key for key, _ in parse_qsl(parts.query) if key.startswith("utm_")]
    if existing:
        return [f"the URL already contains UTM tags ({', '.join(existing)}); remove them first"]
    return []


def build_url(base_url, source, medium, campaign, content=None):
    """Return the tagged URL, or raise ValueError listing every problem found."""
    problems = check_base_url(base_url) + check_values(source, medium, campaign, content)
    if problems:
        raise ValueError("\n".join(problems))
    parts = urlparse(base_url)
    tags = [("utm_source", source), ("utm_medium", medium), ("utm_campaign", campaign)]
    if content:
        tags.append(("utm_content", content))
    query = urlencode(parse_qsl(parts.query) + tags)
    return urlunparse(parts._replace(query=query))


def register(row, path=DEFAULT_REGISTER):
    """Add one line to the register. Returns False if this exact link is already there."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = []
    if path.exists():
        with open(path, newline="", encoding="utf-8") as file:
            existing = [line["full_url"] for line in csv.DictReader(file)]
    if row["full_url"] in existing:
        return False
    is_new = not path.exists() or path.stat().st_size == 0
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=REGISTER_COLUMNS)
        if is_new:
            writer.writeheader()
        writer.writerow(row)
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build a Closet Deck campaign link.")
    parser.add_argument("--url", required=True, help="the page you link to, e.g. https://closet-deck.streamlit.app/")
    parser.add_argument("--source", required=True, help="where the link is placed, e.g. linkedin")
    parser.add_argument("--medium", required=True, help="type of channel, e.g. social")
    parser.add_argument("--campaign", required=True, help="year-month-short-name, e.g. 2026-12-launch")
    parser.add_argument("--content", help="variant or creative, e.g. post-a")
    parser.add_argument("--note", default="", help="free note saved in the register")
    parser.add_argument("--register", action="store_true", help="also save the link in exports/utm_register.csv")
    parser.add_argument("--register-file", default=str(DEFAULT_REGISTER), help="use another register file")
    args = parser.parse_args(argv)

    try:
        full_url = build_url(args.url, args.source, args.medium, args.campaign, args.content)
    except ValueError as problem:
        print("Not built. Fix these first:\n" + str(problem), file=sys.stderr)
        return 2

    print(full_url)
    if args.register:
        row = {"created_at": datetime.now().isoformat(timespec="seconds"),
               "base_url": args.url, "utm_source": args.source, "utm_medium": args.medium,
               "utm_campaign": args.campaign, "utm_content": args.content or "",
               "full_url": full_url, "note": args.note}
        saved = register(row, args.register_file)
        print("Saved in the register." if saved else "Already in the register, not added twice.",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

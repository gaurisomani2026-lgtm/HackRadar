import os
import re
import requests
from datetime import date
from dotenv import load_dotenv

load_dotenv()

FETCH_URL = "https://api.fetch.tinyfish.ai"

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
MONTH = (
    r"(Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?)"
)
RANGE = r"(?:\s*(?:-|–|to)\s*(\d{1,2})(?:st|nd|rd|th)?)?"

# Matches "30-31 October 2026" or "30 October 2026"
DAY_FIRST = re.compile(
    r"(\d{1,2})(?:st|nd|rd|th)?" + RANGE + r"\s+(?:of\s+)?" + MONTH + r"\.?,?\s+(\d{4})",
    re.I,
)
# Matches "Feb 7 - 8, 2026" or "October 30, 2026"
MONTH_FIRST = re.compile(
    MONTH + r"\.?\s+(\d{1,2})(?:st|nd|rd|th)?" + RANGE + r",?\s+(\d{4})",
    re.I,
)

DEADLINE_WORDS = ("deadline", "registration close", "registrations close",
                  "register by", "apply by", "last date")

ELIGIBILITY_WORDS = ("eligib", "open to", "open for", "team size", "team of",
                     "teams of", "only for", "exclusive", "who can participate",
                     "who can apply")


def make_date(day, month_text, year):
    try:
        return date(int(year), MONTHS[month_text[:3].lower()], int(day))
    except (ValueError, KeyError):
        return None


def find_dates(text):
    """Return every date found in the text, as a sorted list."""
    found = set()
    for d1, d2, month, year in DAY_FIRST.findall(text):
        for day in (d1, d2):
            if day:
                d = make_date(day, month, year)
                if d:
                    found.add(d)
    for month, d1, d2, year in MONTH_FIRST.findall(text):
        for day in (d1, d2):
            if day:
                d = make_date(day, month, year)
                if d:
                    found.add(d)
    return sorted(found)


def find_deadline(text):
    """Look only at lines that mention a deadline word."""
    for line in text.splitlines():
        if any(word in line.lower() for word in DEADLINE_WORDS):
            dates = find_dates(line)
            if dates:
                return dates[0].isoformat()
    return "not stated"


def find_eligibility_text(text):
    """Collect up to 4 lines that talk about who can join."""
    lines = []
    for line in text.splitlines():
        clean = line.strip(" #*-•\t")
        if 15 < len(clean) < 300 and any(w in clean.lower() for w in ELIGIBILITY_WORDS):
            if clean not in lines:
                lines.append(clean)
        if len(lines) == 4:
            break
    return " | ".join(lines) if lines else "not stated"


def find_mode_hint(text):
    t = text.lower()
    if "hybrid" in t:
        return "Hybrid"
    offline = any(w in t for w in ("offline", "in-person", "on-site", "onsite"))
    online = "online" in t
    if offline and online:
        return "unclear"
    if offline:
        return "On-site"
    if online:
        return "Online"
    return "not stated"


def fetch_pages(urls):
    """Fetch pages 10 at a time. Returns ({url: text}, [errors])."""
    key = os.getenv("TINYFISH_API_KEY")
    texts, errors = {}, []
    for i in range(0, len(urls), 10):
        batch = urls[i:i + 10]
        try:
            response = requests.post(
                FETCH_URL,
                headers={"X-API-Key": key, "Content-Type": "application/json"},
                json={"urls": batch, "format": "markdown"},
                timeout=120,
            )
            if response.status_code != 200:
                errors.append(f"Fetch error {response.status_code}")
                continue
            data = response.json()
        except Exception as e:
            errors.append(f"Fetch failed ({e})")
            continue
        for page in data.get("results", []):
            texts[(page.get("url") or "").rstrip("/")] = page.get("text") or ""
        for err in data.get("errors", []):
            errors.append(f"{err.get('url')}: {err.get('error')}")
    return texts, errors


def enrich_events(events):
    """Open every event page and add dates, status, deadline, mode and eligibility text."""
    today = date.today()
    texts, errors = fetch_pages([e["Link"] for e in events])

    for e in events:
        text = texts.get(e["Link"].rstrip("/"))
        e["Start date"] = "not stated"
        e["Days left"] = ""
        e["Deadline"] = "not stated"
        e["Mode hint"] = "not stated"
        e["Eligibility text"] = "not stated"

        if text is None:
            e["Status"] = "Could not read page"
            continue

        dates = find_dates(text)
        upcoming = [d for d in dates if d >= today]
        e["Deadline"] = find_deadline(text)
        e["Mode hint"] = find_mode_hint(text)
        e["Eligibility text"] = find_eligibility_text(text)

        if upcoming:
            start = min(upcoming)
            e["Status"] = "Upcoming"
            e["Start date"] = start.isoformat()
            e["Days left"] = (start - today).days
            # If the registration deadline has already passed, it is not open
            if e["Deadline"] != "not stated" and e["Deadline"] < today.isoformat():
                e["Status"] = "Registration closed"
        elif dates:
            e["Status"] = "Past"
            e["Start date"] = dates[-1].isoformat()
        else:
            e["Status"] = "Dates not found"

    events.sort(key=lambda e: (e["Status"] != "Upcoming", e["Start date"]))
    return events, errors
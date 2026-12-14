import os
import requests
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import urlparse
from dotenv import load_dotenv

load_dotenv()

API_URL = "https://api.search.tinyfish.ai"

# Sites we search. Each one is searched separately.
SOURCES = {
    "Devfolio": "devfolio.co",
    "Unstop": "unstop.com",
    "Luma": "lu.ma",
    "Devpost": "devpost.com",
    "Hack2Skill": "hack2skill.com",
    "MLH": "mlh.io",
}


def next_months(count=2):
    """Names of this month and the next, like 'December 2026'."""
    today = date.today()
    y, m = today.year, today.month
    names = []
    for _ in range(count):
        names.append(date(y, m, 1).strftime("%B %Y"))
        m += 1
        if m == 13:
            m, y = 1, y + 1
    return names


def clean_link(url):
    # Unstop links sometimes point to their behind-the-scenes address
    for prefix in ("https://api.unstop.com/", "http://api.unstop.com/"):
        url = url.replace(prefix, "https://unstop.com/")
    return url


def is_event_page(url, domain):
    """Reject homepages, listing pages and data (API) pages."""
    if not url:
        return False
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.rstrip("/").lower()

    # Homepage of the site itself, like https://devfolio.co/
    if host in (domain, "www." + domain) and path == "":
        return False
    # Behind-the-scenes data pages
    if "/api/" in parsed.path or host.startswith("api."):
        return False
    # Listing or category pages
    if path in ("/hackathons", "/events", "/discover", "/hackathons-listing"):
        return False
    if path.startswith("/c/") or "listing" in path:
        return False
    return True


def search_one(task):
    """Run one search. Returns (list_of_events, error_or_None)."""
    source_name, domain, query = task
    key = os.getenv("TINYFISH_API_KEY")
    try:
        response = requests.get(
            API_URL,
            params={"query": query, "include_domains": domain, "location": "IN"},
            headers={"X-API-Key": key},
            timeout=30,
        )
        if response.status_code != 200:
            return [], f"{source_name}: error {response.status_code}"
        results = response.json().get("results", [])
    except Exception as e:
        return [], f"{source_name}: failed ({e})"

    events = []
    for r in results:
        link = clean_link(r.get("url", ""))
        if not is_event_page(link, domain):
            continue
        events.append(
            {
                "Title": r.get("title", "not stated"),
                "Source": source_name,
                "Link": link,
                "Snippet": r.get("snippet", "not stated"),
            }
        )
    return events, None


def discover_events(interests):
    """Search every source for every interest and upcoming month."""
    tasks = []
    for source_name, domain in SOURCES.items():
        for interest in interests[:2]:  # max 2 interests to save credits
            for month in next_months(2):
                query = f"{interest} hackathon registration open {month}"
                tasks.append((source_name, domain, query))

    # Run 4 searches at a time, not all at once
    with ThreadPoolExecutor(max_workers=4) as pool:
        outputs = list(pool.map(search_one, tasks))

    all_events, errors, seen = [], [], set()
    for events, error in outputs:
        if error and error not in errors:
            errors.append(error)
        for event in events:
            if event["Link"] not in seen:
                seen.add(event["Link"])
                all_events.append(event)

    return all_events, errors
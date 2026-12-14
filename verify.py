import requests
from concurrent.futures import ThreadPoolExecutor

HEADERS = {"User-Agent": "Mozilla/5.0 (HackRadar link check)"}


def check_one(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True, stream=True)
        code = r.status_code
        r.close()
    except Exception:
        return "Unreachable"
    if code < 400:
        return "Live"
    if code in (401, 403, 429):
        return "Could not verify (blocked)"
    if code in (404, 410):
        return "Broken"
    return f"Error {code}"


def verify_links(events):
    """Re-open the link of every upcoming event, 6 at a time."""
    targets = [e for e in events if e.get("Status") == "Upcoming"]
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda e: check_one(e["Link"]), targets))
    for e, result in zip(targets, results):
        e["Link check"] = result
    for e in events:
        e.setdefault("Link check", "not checked")
    return events
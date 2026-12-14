import re
import difflib

# Which source to treat as the main record when the same event appears twice
SOURCE_PRIORITY = ["Devfolio", "Unstop", "Luma", "Devpost", "Hack2Skill", "MLH"]


def clean_title(title):
    t = title.lower()
    t = re.split(r"\s[|·]\s", t)[0]           # drop "| Devfolio", "· Luma"
    t = re.sub(r"\s-\s*20\d\d$", "", t)       # drop trailing "- 2026"
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def priority(event):
    try:
        return SOURCE_PRIORITY.index(event["Source"])
    except ValueError:
        return len(SOURCE_PRIORITY)


def dedupe_events(events):
    """Merge the same event found on several sites. Keeps every link."""
    groups = []
    for e in events:
        key = clean_title(e["Title"])
        for g in groups:
            first = g[0]
            same_date = first["Start date"] == e["Start date"]
            similar = difflib.SequenceMatcher(None, first["_key"], key).ratio() >= 0.85
            if same_date and similar:
                g.append(e)
                break
        else:
            e["_key"] = key
            groups.append([e])

    merged = []
    for g in groups:
        g.sort(key=priority)
        best = g[0]
        best["Sources"] = ", ".join(dict.fromkeys(x["Source"] for x in g))
        others = [f"{x['Source']}: {x['Link']}" for x in g[1:]]
        best["Also found on"] = " | ".join(others) if others else "not found elsewhere"
        best.pop("_key", None)
        for x in g[1:]:
            x.pop("_key", None)
        merged.append(best)
    return merged
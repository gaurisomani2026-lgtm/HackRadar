import json
import hashlib
from datetime import date, datetime, timedelta

import pandas as pd

EXPORT_COLUMNS = [
    "Title", "Source", "Start date", "Days left", "Deadline", "Mode hint",
    "Eligibility", "Reason", "Eligibility text", "Status", "Link", "Retrieved at",
]


def to_csv(events):
    df = pd.DataFrame(events).reindex(columns=EXPORT_COLUMNS)
    return df.to_csv(index=False)


def to_json(events):
    df = pd.DataFrame(events).reindex(columns=EXPORT_COLUMNS).fillna("not stated")
    return json.dumps(df.to_dict(orient="records"), indent=2, ensure_ascii=False, default=str)


def _escape(text):
    return str(text).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ")


def to_ics(events):
    """Calendar file: one all-day entry per event, on its start date."""
    stamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//HackRadar//EN"]
    for e in events:
        try:
            start = date.fromisoformat(e["Start date"])
        except (ValueError, TypeError, KeyError):
            continue  # no real date, so no calendar entry
        end = start + timedelta(days=1)
        uid = hashlib.md5(e["Link"].encode()).hexdigest() + "@hackradar"
        description = f"Source: {e['Source']}. Registration deadline: {e['Deadline']}. Link: {e['Link']}"
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{start.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{end.strftime('%Y%m%d')}",
            f"SUMMARY:{_escape(e['Title'])}",
            f"DESCRIPTION:{_escape(description)}",
            f"URL:{e['Link']}",
            "END:VEVENT",
        ]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines)
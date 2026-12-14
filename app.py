import pandas as pd
import streamlit as st
from datetime import datetime, date, timedelta

from discovery import discover_events
from extraction import enrich_events
from eligibility import classify
from dedupe import dedupe_events
from interest import add_interest_match
from verify import verify_links
from export import to_csv, to_json, to_ics

st.set_page_config(page_title="HackRadar", page_icon="🚀", layout="wide")

st.title("🚀 HackRadar")
st.subheader("Discover hackathons. Never miss one.")
st.write("Find hackathons and technical events that match your interests.")

st.divider()
st.header("Tell us about yourself")

college = st.text_input("College name", value="VIT Vellore")
year = st.selectbox("Year of study", ["1st", "2nd", "3rd", "4th"])
interests = st.multiselect(
    "Interests",
    ["AI and machine learning", "Web development", "Web3", "Cybersecurity", "Design"],
    default=["AI and machine learning"],
)
team_size = st.slider("Team size", 1, 5, 3)
mode = st.selectbox("Mode", ["Any", "Online", "Hybrid", "On-site"])
location = st.text_input("Preferred location", value="India")
days = st.slider("Time window (days)", 7, 90, 60)
hide_not_eligible = st.checkbox("Hide events I am not eligible for", value=True)


@st.cache_data(ttl=3600)  # remember results for 1 hour to save credits
def cached_discover(interests_tuple):
    events, errors = discover_events(list(interests_tuple))
    events, fetch_errors = enrich_events(events)
    events = dedupe_events(events)
    events = verify_links(events)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for e in events:
        e["Retrieved at"] = stamp
    return events, errors + fetch_errors


if st.button("Discover Events"):
    if not interests:
        st.warning("Please pick at least one interest.")
    else:
        st.session_state["run_interests"] = tuple(interests)

run_interests = st.session_state.get("run_interests")

if run_interests:
    with st.spinner("Searching, reading pages and checking links. This can take a few minutes..."):
        events, errors = cached_discover(run_interests)

    retrieved = events[0]["Retrieved at"] if events else "n/a"
    st.caption(f"Searched for: {', '.join(run_interests)}  |  Retrieved at {retrieved}")

    for error in errors:
        st.warning(f"Could not read: {error}")

    # Eligibility depends on YOUR profile, so it is worked out here, not cached
    for e in events:
        e["Eligibility"], e["Reason"] = classify(
            e.get("Eligibility text", "not stated"), college, year, team_size
        )

    limit = (date.today() + timedelta(days=days)).isoformat()
    upcoming = [e for e in events if e["Status"] == "Upcoming" and e["Start date"] <= limit]

    # Never show a dead link as an open event
    dead = [e for e in upcoming if e["Link check"] in ("Broken", "Unreachable")]
    upcoming = [e for e in upcoming if e not in dead]

    # Mode filter: only hide events whose mode is clearly different.
    # "not stated" and "unclear" stay visible so nothing is silently dropped.
    wrong_mode = []
    if mode != "Any":
        wrong_mode = [e for e in upcoming if e["Mode hint"] not in (mode, "not stated", "unclear")]
        upcoming = [e for e in upcoming if e not in wrong_mode]

    if hide_not_eligible:
        not_eligible = [e for e in upcoming if e["Eligibility"] == "Not eligible"]
        upcoming = [e for e in upcoming if e["Eligibility"] != "Not eligible"]
    else:
        not_eligible = []
    shown_links = {e["Link"] for e in upcoming}
    others = [e for e in events if e["Link"] not in shown_links]

    # Best interest match first, then most certain eligibility, then soonest date
    order = {"Eligible": 0, "Likely eligible": 1, "Unclear": 2, "Not eligible": 3}
    add_interest_match(upcoming, run_interests)
    upcoming.sort(key=lambda e: (-e["Match score"], order[e["Eligibility"]], e["Start date"]))

    columns = [
        "Title", "Sources", "Start date", "Days left", "Deadline", "Mode hint",
        "Interest match", "Eligibility", "Reason", "Link check", "Link",
    ]
    link_config = {"Link": st.column_config.LinkColumn("Link")}

    if upcoming:
        st.success(f"{len(upcoming)} distinct upcoming events in the next {days} days.")
        st.dataframe(pd.DataFrame(upcoming)[columns], use_container_width=True, column_config=link_config)

        st.subheader("Export")
        c1, c2, c3 = st.columns(3)
        c1.download_button("Download CSV", to_csv(upcoming), "hackradar_events.csv", "text/csv")
        c2.download_button("Download JSON", to_json(upcoming), "hackradar_events.json", "application/json")
        c3.download_button("Download calendar (.ics)", to_ics(upcoming), "hackradar_events.ics", "text/calendar")

        multi = [e for e in upcoming if e["Also found on"] != "not found elsewhere"]
        if multi:
            with st.expander(f"{len(multi)} events were found on more than one site (merged)"):
                st.dataframe(pd.DataFrame(multi)[["Title", "Sources", "Also found on"]], use_container_width=True)
    else:
        st.error("No upcoming events with a readable date in this window.")

    if dead:
        st.caption(f"{len(dead)} upcoming events were hidden because their link did not open.")
    if not_eligible:
        st.caption(f"{len(not_eligible)} upcoming events were hidden because you are not eligible.")
    if wrong_mode:
        st.caption(f"{len(wrong_mode)} upcoming events were hidden because their mode is not {mode}.")

    st.info(
        "Dates and eligibility are read from the page text by simple rules, so always "
        "confirm on the official page before acting. 'Unclear' means the page did not say. "
        "'Could not verify (blocked)' means the site refused our automatic check, not that the link is dead. "
        "Interest match is a simple keyword check on the title and description."
    )

    if others:
        with st.expander(f"Not shown as open ({len(others)}): past, outside window, not eligible, wrong mode, dead link, or no date found"):
            cols = ["Title", "Source", "Status", "Start date", "Eligibility", "Link check", "Link"]
            st.dataframe(pd.DataFrame(others)[cols], use_container_width=True, column_config=link_config)
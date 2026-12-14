# HackRadar

Finds upcoming hackathons for a student using TinyFish to search and read the live web.
Built at the TinyFish x GDG Build Day, VIT Vellore.

## What it does
- Searches Devfolio, Unstop, Luma, Devpost, Hack2Skill and MLH with TinySearch.
- Opens each event page with TinyFetch and reads dates, deadline, mode and eligibility text.
- Hides past events, closed registrations and dead links.
- Labels eligibility for your profile with a reason.
- Merges duplicate events and keeps every source link.
- Exports CSV, JSON and a calendar file.

## What it does NOT do
- It never registers you for anything.
- Dates and eligibility come from simple rules and can be wrong. Confirm on the official page.
- The location box is not used yet.
- It uses only TinySearch and TinyFetch, not TinyAgent.
- Blocked sites are reported as "Could not verify", never bypassed.

## How to run
1. pip install -r requirements.txt
2. Create a .env file with: TINYFISH_API_KEY=your_key
3. python -m streamlit run app.py

Team: shitty coder
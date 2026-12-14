import os
import requests
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("TINYFISH_API_KEY")

response = requests.get(
    "https://api.search.tinyfish.ai",
    params={"query": "upcoming hackathons India", "location": "IN"},
    headers={"X-API-Key": key},
    timeout=30,
)

print("Status:", response.status_code)

data = response.json()
for r in data.get("results", []):
    print(r["position"], r["title"])
    print("   ", r["url"])
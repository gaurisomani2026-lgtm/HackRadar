import os
import requests
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("TINYFISH_API_KEY")

# One of the links from your table. You can swap in any other link.
url = "https://ai-hackathon.devfolio.co/"

response = requests.post(
    "https://api.fetch.tinyfish.ai",
    headers={"X-API-Key": key, "Content-Type": "application/json"},
    json={"urls": [url], "format": "markdown"},
    timeout=60,
)

print("Status:", response.status_code)

data = response.json()

for page in data.get("results", []):
    print("TITLE:", page.get("title"))
    print("-----")
    print((page.get("text") or "")[:1500])

for err in data.get("errors", []):
    print("FAILED:", err)
import re

KEYWORDS = {
    "AI and machine learning": ["ai", "machine learning", "ml", "genai", "llm",
                                "agentic", "gemini", "data science", "deep learning"],
    "Web development": ["web", "frontend", "backend", "full stack", "full-stack",
                        "react", "javascript", "developer"],
    "Web3": ["web3", "blockchain", "crypto", "ethereum", "solana", "defi", "smart contract"],
    "Cybersecurity": ["cyber", "security", "ctf", "capture the flag", "pentest",
                      "infosec", "red team", "ethical hacking"],
    "Design": ["design", "ui", "ux", "figma", "creative"],
}


def add_interest_match(events, interests):
    """Score each event by keywords from the chosen interests (title + description only)."""
    for e in events:
        text = f"{e.get('Title', '')} {e.get('Snippet', '')}".lower()
        score = 0
        for interest in interests:
            for word in KEYWORDS.get(interest, []):
                if re.search(r"\b" + re.escape(word) + r"\b", text):
                    score += 1
        e["Match score"] = score
        if score >= 2:
            e["Interest match"] = "High"
        elif score == 1:
            e["Interest match"] = "Medium"
        else:
            e["Interest match"] = "No clear match"
    return events
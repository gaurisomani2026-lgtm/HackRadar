import re

GENERIC_WORDS = {"institute", "technology", "college", "university", "of", "the", "and"}


def college_words(college):
    words = re.findall(r"[a-z]+", college.lower())
    return [w for w in words if len(w) > 2 and w not in GENERIC_WORDS]


def mentions_college(text, college):
    for w in college_words(college):
        if re.search(r"\b" + re.escape(w) + r"\b", text.lower()):
            return True
    return False


def team_limits(text):
    """Find team size limits like 'team of 2-4' or '2 to 4 members'."""
    m = re.search(r"(\d)\s*(?:-|–|to)\s*(\d)\s*(?:members|people|participants)", text, re.I)
    if not m:
        m = re.search(r"teams?\s+(?:of|size)[^\d]{0,15}(\d)\s*(?:-|–|to)\s*(\d)", text, re.I)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"teams?\s+(?:of|size)[^\d]{0,15}(?:up to\s*)?(\d)", text, re.I)
    if m:
        return 1, int(m.group(1))
    return None


def classify(text, college, year, team_size):
    """Returns (label, one-sentence reason). Never guesses."""
    if not text or text == "not stated":
        return "Unclear", "No eligibility text found on the page."

    t = text.lower()

    # 1. Restrictions that rule you out
    for line in text.split(" | "):
        l = line.lower()
        if "only" in l or "exclusive" in l:
            m = re.search(
                r"(students|candidates|participants|members)\s+(?:of|from)\s+([A-Z][^.\n]{2,60})",
                line,
            )
            if m:
                group = m.group(2)
                if not mentions_college(group, college) and "india" not in group.lower():
                    return "Not eligible", f"Restricted to {m.group(1)} of {group.strip()}."

    if "final year only" in t or "final-year students only" in t or "final year students only" in t:
        if year != "4th":
            return "Not eligible", "Only for final-year students."
        return "Likely eligible", "Only for final-year students, which matches your year."

    limits = team_limits(text)
    if limits and not (limits[0] <= team_size <= limits[1]):
        return "Not eligible", f"Team size must be {limits[0]} to {limits[1]}; yours is {team_size}."

    if "women only" in t or "women-only" in t or "only for women" in t:
        return "Unclear", "Restricted to women, so it depends on you."

    # 2. Signs that you can join
    if mentions_college(text, college):
        return "Likely eligible", "The page mentions your college."
    if any(p in t for p in ("open to all", "open for all", "open to everyone", "anyone can", "all students")):
        return "Eligible", "The page says it is open to all."
    if "student" in t or "college" in t or "university" in t:
        return "Likely eligible", "Open to students and no restriction was found."

    return "Unclear", "Eligibility text found but it was not clear."
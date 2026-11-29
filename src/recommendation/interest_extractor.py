import re


# Common introductory expressions
INTRODUCTORY_PATTERNS = [
    r"^i\s+would\s+love\s+to\s+",
    r"^i\s+would\s+like\s+to\s+",
    r"^i\s+am\s+interested\s+in\s+",
    r"^i'm\s+interested\s+in\s+",
    r"^i\s+want\s+to\s+",
    r"^i\s+want\s+",
    r"^i\s+enjoy\s+",
    r"^i\s+love\s+",
    r"^i\s+like\s+",
    r"^i\s+prefer\s+"
]


ACTIVITY_PATTERNS = [
    r"^(?:to\s+)?visit\s+",
    r"^(?:to\s+)?explore\s+",
    r"^(?:to\s+)?discover\s+",
    r"^(?:to\s+)?experience\s+",
    r"^(?:to\s+)?try\s+",
    r"^(?:to\s+)?see\s+",
    r"^(?:to\s+)?taste\s+"
]


def clean_interest(text):
    """Remove introductory expressions from an interest."""

    text = text.strip(" ,.;!?")
    text = text.replace("’", "'")

    for pattern in INTRODUCTORY_PATTERNS:

        text = re.sub(
            pattern,
            "",
            text,
            flags=re.IGNORECASE
        )

    for pattern in ACTIVITY_PATTERNS:

        text = re.sub(
            pattern,
            "",
            text,
            flags=re.IGNORECASE
        )

    return text.strip(" ,.;!?")


def extract_interests(positive_preferences):
    """
    Extract individual interests from positive
    natural language preferences.
    """

    interests = []
    seen = set()

    for preference in positive_preferences:

        # Separate coordinated interests
        parts = re.split(
            r"\band also\b|\bas well as\b|\band\b|,",
            preference,
            flags=re.IGNORECASE
        )

        for part in parts:

            interest = clean_interest(part)

            if not interest:
                continue

            normalized = interest.lower()

            # Avoid duplicate interests
            if normalized not in seen:

                interests.append(interest)
                seen.add(normalized)

    return interests
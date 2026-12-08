import re


# Expressions indicating negative preferences
NEGATIVE_PATTERNS = [
    r"\b(?:i\s+)?(?:do not|don't|dont)\s+"
    r"(?:like|want|enjoy|prefer)\b",

    r"\b(?:i\s+)?(?:would rather not|would not like to)\b",

    r"\b(?:i\s+)?(?:want to|prefer to)\s+avoid\b",

    r"\b(?:i\s+)?(?:dislike|hate|avoid)\b",

    r"\bwithout\b",

    r"\baway from\b",

    r"\bnot\b",

    r"\bno\b"
]


NEGATIVE_PATTERN = re.compile(
    "|".join(NEGATIVE_PATTERNS),
    re.IGNORECASE
)


def clean_preference(text):
    """Remove unnecessary connecting words."""

    text = text.strip(" ,.;!?")

    text = re.sub(
        r"^(?:(?:to|t)\s+(?:visit|explore|see|do|go)|to)\s+",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"^(?:but|however|although|and)\s+",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"^(?:to visit|to explore|to see|to do|to go|to)\s+",
        "",
        text,
        flags=re.IGNORECASE
    )

    return text.strip(" ,.;!?")


def parse_preferences(user_input):
    """
    Separate positive and negative preferences
    from natural language input.
    """

    text = user_input.strip()
    text = text.replace("’", "'")

    positive_preferences = []
    negative_preferences = []

    # Split independent sentences and contrast clauses
    clauses = re.split(
        r"[.!?;]+|\bbut\b|\bhowever\b",
        text,
        flags=re.IGNORECASE
    )

    for clause in clauses:

        clause = clause.strip()

        if not clause:
            continue

        matches = list(NEGATIVE_PATTERN.finditer(clause))

        # No negative expressions
        if not matches:

            positive = clean_preference(clause)

            if positive:
                positive_preferences.append(positive)

            continue

        # Extract positive text before the first exclusion
        positive = clean_preference(
            clause[:matches[0].start()]
        )

        if positive:
            positive_preferences.append(positive)

        # Extract each negative preference
        for index, match in enumerate(matches):

            start = match.end()

            if index + 1 < len(matches):
                end = matches[index + 1].start()
            else:
                end = len(clause)

            negative_text = clause[start:end]

            # Separate multiple exclusions
            exclusions = re.split(
                r"\band\b|\bor\b|,",
                negative_text,
                flags=re.IGNORECASE
            )

            for exclusion in exclusions:

                exclusion = clean_preference(exclusion)

                if exclusion:
                    negative_preferences.append(exclusion)

    return {
        "original_query": user_input,
        "positive_preferences": positive_preferences,
        "negative_preferences": negative_preferences
    }
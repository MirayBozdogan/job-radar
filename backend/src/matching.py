"""Decide which jobs the user wants to see."""

import re
import unicodedata

DEFAULT_FILTERS = {
    "keywords": [
        "intern", "internship", "stajyer", "new grad", "junior", "engineer",
        "developer", "yazılım", "backend", "frontend", "full stack", "fullstack", "cloud", "devops",
    ],
    "excluded": ["senior", "sr", "staff", "principal", "lead", "manager", "director"],
    "locations": ["Istanbul", "Ankara", "Izmir", "Turkey", "Türkiye"],
}


def normalize(text):
    """Make "İstanbul" equal to "istanbul" and "Full-Stack" equal to "full stack"."""
    letters = unicodedata.normalize("NFKD", text.replace("ı", "i"))
    plain = "".join(letter for letter in letters if not unicodedata.combining(letter))
    return " ".join(re.sub(r"[-_/]", " ", plain.casefold()).split())


def contains_any(text, phrases):
    """Match whole words only, so "intern" does not match "international"."""
    text = normalize(text)
    return any(
        re.search(rf"(?<!\w){re.escape(normalize(phrase))}(?!\w)", text) for phrase in phrases
    )


def matches(job, filters):
    """An empty list means "anything". A job without a location is shown, not hidden."""
    return (
        (not filters["keywords"] or contains_any(job["title"], filters["keywords"]))
        and not contains_any(job["title"], filters["excluded"])
        and (not filters["locations"] or not job["location"]
             or contains_any(job["location"], filters["locations"]))
    )

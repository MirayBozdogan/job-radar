"""Decide which jobs the user wants to see."""

import re
import unicodedata
from functools import lru_cache

from fields import FIELDS

DEFAULT_FILTERS = {
    "fields": [],
    "keywords": [],
    "excluded": [],
    "locations": ["Turkey", "Türkiye"],
}


def normalize(text):
    """Make "İstanbul" equal to "istanbul" and "Full-Stack" equal to "full stack"."""
    letters = unicodedata.normalize("NFKD", text.replace("ı", "i"))
    plain = "".join(letter for letter in letters if not unicodedata.combining(letter))
    return " ".join(re.sub(r"[-_/]", " ", plain.casefold()).split())


@lru_cache(maxsize=256)
def pattern(phrases):
    """Match whole words only, so "intern" does not match "international". * is any ending."""
    words = (re.escape(normalize(phrase)).replace(r"\*", r"\w*") for phrase in phrases)
    return re.compile(rf"(?<!\w)(?:{'|'.join(words)})(?!\w)")


def contains_any(text, phrases):
    return bool(phrases) and bool(pattern(tuple(phrases)).search(normalize(text)))


def in_field(job, field_id):
    field = FIELDS[field_id]
    return contains_any(job["title"], field["words"]) and not contains_any(
        job["title"], field["never"]
    )


def is_acceptable(job, filters):
    """Check everything except the kind of work. A job without a location is not hidden."""
    return not contains_any(job["title"], filters["excluded"]) and (
        not filters["locations"]
        or not job["location"]
        or contains_any(job["location"], filters["locations"])
    )


def matches(job, filters):
    """Without a field or a keyword, every kind of work is wanted."""
    return is_acceptable(job, filters) and (
        not (filters["fields"] or filters["keywords"])
        or contains_any(job["title"], filters["keywords"])
        or any(in_field(job, field_id) for field_id in filters["fields"])
    )

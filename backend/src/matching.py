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


@lru_cache(maxsize=512)
def pattern(phrases):
    """Match whole words only, so "intern" does not match "international". * is any ending."""
    words = (re.escape(normalize(phrase)).replace(r"\*", r"\w*") for phrase in phrases)
    return re.compile(rf"(?<!\w)(?:{'|'.join(words)})(?!\w)")


def contains_any(text, phrases):
    return bool(phrases) and bool(pattern(tuple(phrases)).search(normalize(text)))


def in_area(job, field_id, area_id):
    field, area = FIELDS[field_id], FIELDS[field_id]["areas"][area_id]
    never = area["never"] + (field["never"] if area["field_never"] else [])
    return contains_any(job["title"], area["words"]) and not contains_any(job["title"], never)


def in_field(job, field_id):
    field = FIELDS[field_id]
    return any(in_area(job, field_id, area_id) for area_id in field["areas"]) or (
        contains_any(job["title"], field["words"]) and not contains_any(job["title"], field["never"])
    )


def in_choice(job, choice):
    """A choice is a whole field, like "engineering", or one area, like "engineering.mechanical"."""
    field_id, _, area_id = choice.partition(".")
    return in_area(job, field_id, area_id) if area_id else in_field(job, field_id)


def is_acceptable(job, filters):
    """Check everything except the kind of work. A job without a location is not hidden."""
    return (
        not contains_any(job["title"], filters["excluded"])
        and (not filters["keywords"] or contains_any(job["title"], filters["keywords"]))
        and (
            not filters["locations"]
            or not job["location"]
            or contains_any(job["location"], filters["locations"])
        )
    )


def matches(job, filters):
    """Every filter narrows the list. A filter that is left empty lets every job through."""
    return (
        is_acceptable(job, filters)
        and (not filters["fields"] or any(in_choice(job, choice) for choice in filters["fields"]))
    )

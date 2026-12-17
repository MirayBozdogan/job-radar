"""Read open jobs from public Greenhouse, Lever and SmartRecruiters job boards."""

import json
import re
import urllib.error
import urllib.request
from datetime import UTC, datetime

from matching import contains_any

BOARD = re.compile(r"[A-Za-z0-9_-]{1,80}")
BOARD_URL = re.compile(
    r"(?:https?://)?(?:(?P<greenhouse>(?:job-)?boards\.greenhouse\.io)|(?P<lever>jobs\.lever\.co)"
    r"|(?P<smartrecruiters>(?:jobs|careers)\.smartrecruiters\.com))"
    r"/(?P<board>[A-Za-z0-9_-]{1,80})(?:[/?#].*)?"
)


# Companies on SmartRecruiters can have thousands of jobs, so only one country is read.
COUNTRY, COUNTRY_NAME = "tr", "Turkey"

# Some companies put the type of work in the location field.
NOT_PLACES = {"full-time", "full time", "part-time", "part time", "intern", "internship", "contract"}


class BoardError(Exception):
    """The board does not exist or cannot be read right now."""


def get_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "job-radar"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise BoardError("This job board does not exist") from error
        raise BoardError(f"The job board answered with error {error.code}") from error
    except (OSError, ValueError) as error:
        raise BoardError("The job board could not be reached") from error


def greenhouse_jobs(board):
    data = get_json(f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs")
    return [
        {
            "id": f"greenhouse.{board}.{job['id']}",
            "title": job["title"].strip(),
            "location": (job.get("location") or {}).get("name") or "",
            "url": job["absolute_url"],
            "posted_at": (job.get("first_published") or job["updated_at"])[:10],
        }
        for job in data["jobs"]
    ]


def lever_jobs(board):
    data = get_json(f"https://api.lever.co/v0/postings/{board}?mode=json")
    return [
        {
            "id": f"lever.{board}.{job['id']}",
            "title": job["text"].strip(),
            "location": lever_location(job),
            "url": job["hostedUrl"],
            "posted_at": datetime.fromtimestamp(job["createdAt"] / 1000, UTC).date().isoformat(),
        }
        for job in data
    ]


def lever_location(job):
    categories = job.get("categories") or {}
    places = categories.get("allLocations") or [categories.get("location") or ""]
    text = ", ".join(place for place in places if place and place.lower() not in NOT_PLACES)
    if job.get("country") == "TR" and not contains_any(text, ["Turkey", "Türkiye"]):
        text = f"{text}, Turkey" if text else "Turkey"
    if job.get("workplaceType") == "remote" and "remote" not in text.lower():
        text = f"{text} (Remote)".strip()
    return text


def smartrecruiters_jobs(board):
    url = f"https://api.smartrecruiters.com/v1/companies/{board}/postings?country={COUNTRY}&limit=100"
    postings, total = [], 1
    while len(postings) < total:
        page = get_json(f"{url}&offset={len(postings)}")
        if not page["content"]:
            break
        postings += page["content"]
        total = page["totalFound"]
    # The list can move between two pages, which repeats a job.
    unique = {job["id"]: job for job in postings}
    return [
        {
            "id": f"smartrecruiters.{board}.{job['id']}",
            "title": job["name"].strip(),
            "location": smartrecruiters_location(job["location"]),
            "url": f"https://jobs.smartrecruiters.com/{job['company']['identifier']}/{job['id']}",
            "posted_at": job["releasedDate"][:10],
        }
        for job in unique.values()
    ]


def smartrecruiters_location(location):
    text = ", ".join(filter(None, (location.get("city"), COUNTRY_NAME)))
    return f"{text} (Remote)" if location.get("remote") else text


SOURCES = {
    "greenhouse": greenhouse_jobs,
    "lever": lever_jobs,
    "smartrecruiters": smartrecruiters_jobs,
}


def fetch_jobs(source, board):
    try:
        return SOURCES[source](board)
    except (KeyError, TypeError, AttributeError) as error:
        raise BoardError("The job board sent data in an unknown format") from error


def find_board(text):
    """Turn a board link or a short name into (source, board, jobs)."""
    text = text.strip()
    if link := BOARD_URL.fullmatch(text):
        source = next(name for name in SOURCES if link[name])
        board = link["board"].lower()
        jobs = fetch_jobs(source, board)
        if source == "smartrecruiters" and not jobs:
            raise BoardError(f"This company has no open jobs in {COUNTRY_NAME}")
        return source, board, jobs

    if not BOARD.fullmatch(text):
        raise BoardError("Enter a link to the company's job board, or its short name")

    found = []
    for source in SOURCES:
        try:
            jobs = fetch_jobs(source, text.lower())
        except BoardError:
            continue
        # SmartRecruiters answers with an empty list for names it does not know.
        if jobs or source != "smartrecruiters":
            found.append((source, text.lower(), jobs))
    if not found:
        raise BoardError(f"No job board was found for “{text}”")
    # A company that moved to the other system often leaves an empty board behind.
    return max(found, key=lambda result: len(result[2]))

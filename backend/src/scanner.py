"""Compare the job boards with the stored jobs and email users about new ones."""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from functools import cache

from botocore.exceptions import ClientError

import boards
import digest
import store
from matching import matches
from suggestions import SUGGESTIONS

KEEP_CLOSED_JOBS = 60 * 86_400
KEEP_UNFOLLOWED = timedelta(days=1)
DETAILS = ("title", "location", "url")


def timestamp(moment=None):
    return (moment or datetime.now(UTC)).isoformat(timespec="milliseconds")


def add_company(source, board, jobs):
    """Store a company with the jobs it has today. These are not emailed."""
    company_id = f"{source}.{board}"
    name = SUGGESTIONS.get(company_id) or board.replace("-", " ").replace("_", " ").title()
    store.add_many(
        store.jobs_of(company_id),
        [{**job, "company": name, "first_seen": timestamp()} for job in jobs],
    )
    store.add(store.COMPANY, {
        "id": company_id, "source": source, "board": board, "name": name,
        "open_jobs": len(jobs), "scanned_at": timestamp(),
    })


def sync_jobs(company, jobs):
    """Bring the stored jobs of one company in line with its board. Returns the new jobs."""
    kind = store.jobs_of(company["id"])
    known = {job["id"]: job for job in store.list_items(kind)}
    new = []
    for job in jobs:
        old = known.get(job["id"])
        if old is None:
            item = {**job, "company": company["name"], "first_seen": timestamp(), "is_news": True}
            if store.add(kind, item):
                new.append(item)
        elif old.get("closed") or any(old[name] != job[name] for name in DETAILS):
            details = {name: job[name] for name in DETAILS}
            store.update(kind, job["id"], **details, closed=None, expires_at=None)

    # DynamoDB removes closed jobs later. Users keep their own copy of jobs they marked.
    open_ids = {job["id"] for job in jobs}
    for job in known.values():
        if job["id"] not in open_ids and not job.get("closed"):
            expires_at = int(time.time()) + KEEP_CLOSED_JOBS
            store.update(kind, job["id"], closed=True, expires_at=expires_at)
    return new


def try_fetch(company):
    try:
        return boards.fetch_jobs(company["source"], company["board"])
    except boards.BoardError as error:
        return error


def scan(companies):
    """Read the boards of these companies. Returns (new jobs, number of failed boards)."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(try_fetch, companies))

    new, failed = [], 0
    for company, result in zip(companies, results):
        if isinstance(result, boards.BoardError):
            failed += 1
            store.update(store.COMPANY, company["id"], error=str(result))
            continue
        new += sync_jobs(company, result)
        store.update(
            store.COMPANY, company["id"],
            open_jobs=len(result), scanned_at=timestamp(), error=None,
        )
    return new, failed


def remove_unfollowed(companies):
    """Forget companies that nobody has followed for a while."""
    limit = timestamp(datetime.now(UTC) - KEEP_UNFOLLOWED)
    for company in companies:
        if company["scanned_at"] < limit:
            kind = store.jobs_of(company["id"])
            store.delete_many(store.COMPANY, [company["id"]])
            store.delete_many(kind, [job["id"] for job in store.list_items(kind)])


def send_emails(users):
    """Email every user the jobs found since their last email. Returns the number of emails.

    If an email fails, the date of the last email stays the same and the next scan tries again.
    """
    checked_at = timestamp()
    jobs_of_company = cache(lambda company_id: store.list_items(store.jobs_of(company_id)))
    sent = 0
    for user in users:
        if not user["wants_email"]:
            continue
        marked = {job["id"] for job in store.list_items(store.marks_of(user["id"]))}
        jobs = [
            job
            for company_id in sorted(user.get("companies", ()))
            for job in jobs_of_company(company_id)
            if job.get("is_news") and job["first_seen"] > user["emailed_at"]
            and not job.get("closed") and job["id"] not in marked
            and matches(job, user["filters"])
        ]
        if jobs:
            try:
                digest.send(user["email"], digest.build(jobs, user["language"]))
            except ClientError as error:
                print("An email could not be sent:", error.response["Error"]["Code"])
                continue
            sent += 1
        store.update(store.USER, user["id"], emailed_at=checked_at)
    return sent


def handler(event, context):
    """Lambda entry point, started by EventBridge Scheduler."""
    users, companies = store.list_items(store.USER), store.list_items(store.COMPANY)
    followed = {company_id for user in users for company_id in user.get("companies", ())}
    remove_unfollowed([company for company in companies if company["id"] not in followed])

    new, failed = scan([company for company in companies if company["id"] in followed])
    summary = {
        "companies": len(followed), "failed": failed, "new": len(new), "emails": send_emails(users),
    }
    print("Scan finished:", summary)
    return summary

"""Compare the job boards with the stored jobs and report what is new."""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import boards
import digest
import store
from matching import matches

KEEP_CLOSED_JOBS = 60 * 86_400
DETAILS = ("title", "location", "url")


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def new_item(company, job):
    return {**job, "company_id": company["id"], "company": company["name"],
            "status": "inbox", "first_seen": now()}


def add_company(source, board, name, jobs):
    """Store a company with the jobs it has today. These are not emailed."""
    company = {"id": f"{source}.{board}", "source": source, "board": board, "name": name}
    if not store.add(store.COMPANY, {**company, "open_jobs": len(jobs), "scanned_at": now()}):
        return False
    # Jobs the user applied to stay stored when a company is removed, so do not reset them.
    known = {job["id"] for job in store.list_items(store.JOB)}
    store.add_many(
        store.JOB, [new_item(company, job) for job in jobs if job["id"] not in known]
    )
    return True


def sync_company(company, jobs, known):
    """Bring the stored jobs of one company in line with its board."""
    for job in jobs:
        old = known.get(job["id"])
        if old is None:
            store.add(store.JOB, {**new_item(company, job), "email_pending": True})
        elif old.get("closed") or any(old[name] != job[name] for name in DETAILS):
            details = {name: job[name] for name in DETAILS}
            store.update(store.JOB, job["id"], **details, closed=None, expires_at=None)

    open_ids = {job["id"] for job in jobs}
    for job in known.values():
        if job["id"] not in open_ids and not job.get("closed"):
            # DynamoDB removes closed jobs later, except the ones the user applied to.
            expires_at = int(time.time()) + KEEP_CLOSED_JOBS
            store.update(
                store.JOB, job["id"], closed=True,
                expires_at=None if job["status"] == "applied" else expires_at,
            )


def try_fetch(company):
    try:
        return boards.fetch_jobs(company["source"], company["board"])
    except boards.BoardError as error:
        return error


def send_pending():
    """Email waiting jobs. If sending fails, they stay waiting for the next scan."""
    pending = [job for job in store.list_items(store.JOB) if job.get("email_pending")]
    filters = store.get_filters()
    wanted = [job for job in pending if matches(job, filters) and not job.get("closed")]
    if wanted:
        digest.send(digest.build(wanted))
    for job in pending:
        store.update(store.JOB, job["id"], email_pending=None)
    return len(wanted)


def scan():
    companies = store.list_items(store.COMPANY)
    known = {}
    for job in store.list_items(store.JOB):
        known.setdefault(job["company_id"], {})[job["id"]] = job

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(try_fetch, companies))

    failed = 0
    for company, result in zip(companies, results):
        if isinstance(result, boards.BoardError):
            failed += 1
            store.update(store.COMPANY, company["id"], error=str(result))
            continue
        sync_company(company, result, known.get(company["id"], {}))
        store.update(
            store.COMPANY, company["id"], open_jobs=len(result), scanned_at=now(), error=None
        )

    summary = {"companies": len(companies), "failed": failed, "new": send_pending()}
    print("Scan finished:", summary)
    return summary


def handler(event, context):
    """Lambda entry point, started by EventBridge Scheduler."""
    return scan()

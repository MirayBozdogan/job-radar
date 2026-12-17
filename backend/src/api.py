"""Lambda handler for the panel's API."""

import base64
import hashlib
import hmac
import json
import os
from collections import Counter

import boards
import digest
import scanner
import store
from fields import FIELDS
from matching import in_field, is_acceptable, matches

STATUSES = ("inbox", "saved", "applied", "dismissed")
PANEL_FIELDS = ("id", "title", "company", "location", "url", "posted_at", "first_seen",
                "status", "status_at", "closed")


def respond(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"},
        "body": json.dumps(body, default=int),
    }


def read_json(event):
    body = event.get("body") or ""
    try:
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body)
        data = json.loads(body)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def is_allowed(event):
    key = (event.get("headers") or {}).get("x-access-key", "")
    digest_of_key = hashlib.sha256(key.encode()).hexdigest()
    return hmac.compare_digest(digest_of_key, os.environ["ACCESS_KEY_SHA256"])


def visible_jobs(stored, filters):
    """Jobs that match the filters, plus everything the user saved or applied to."""
    jobs = [
        job for job in stored
        if job["status"] in ("saved", "applied")
        or (not job.get("closed") and matches(job, filters))
    ]
    return sorted(jobs, key=lambda job: (job["posted_at"], job["id"]), reverse=True)


def get_state(event):
    filters, stored = store.get_filters(), store.list_items(store.JOB)
    jobs = visible_jobs(stored, filters)
    open_jobs = [job for job in stored if not job.get("closed") and is_acceptable(job, filters)]
    matching = Counter(job["company_id"] for job in jobs)
    companies = [
        {
            "id": company["id"],
            "name": company["name"],
            "open_jobs": company["open_jobs"],
            "shown_jobs": matching[company["id"]],
            "scanned_at": company["scanned_at"],
            "error": company.get("error"),
        }
        for company in store.list_items(store.COMPANY)
    ]
    return respond(200, {
        "companies": sorted(companies, key=lambda company: company["name"].casefold()),
        "fields": [
            {
                "id": field_id,
                "label": field["label"],
                "jobs": sum(in_field(job, field_id) for job in open_jobs),
            }
            for field_id, field in FIELDS.items()
        ],
        "filters": filters,
        "jobs": [{name: job[name] for name in PANEL_FIELDS if name in job} for job in jobs],
    })


def add_company(event):
    data = read_json(event)
    text, name = data.get("board"), data.get("name") or ""
    if not isinstance(text, str) or not text.strip():
        return respond(400, {"error": "Enter a company"})
    if not isinstance(name, str) or len(name) > 80:
        return respond(400, {"error": "The company name is too long"})
    try:
        source, board, jobs = boards.find_board(text)
    except boards.BoardError as error:
        return respond(400, {"error": str(error)})

    name = name.strip() or board.replace("-", " ").replace("_", " ").title()
    if not scanner.add_company(source, board, name, jobs):
        return respond(409, {"error": "You already follow this company"})
    return respond(201, {"id": f"{source}.{board}"})


def remove_company(event):
    company_id = event["pathParameters"]["id"]
    store.delete_many(store.COMPANY, [company_id])
    store.delete_many(store.JOB, [
        job["id"] for job in store.list_items(store.JOB)
        if job["company_id"] == company_id and job["status"] != "applied"
    ])
    return respond(200, {})


def set_status(event):
    status = read_json(event).get("status")
    if status not in STATUSES:
        return respond(400, {"error": f"status must be one of {', '.join(STATUSES)}"})
    changes = {"status": status, "status_at": scanner.now()}
    if status == "applied":
        changes["expires_at"] = None
    if not store.update(store.JOB, event["pathParameters"]["id"], **changes):
        return respond(404, {"error": "This job is no longer stored"})
    return respond(200, {})


def save_filters(event):
    data = read_json(event)
    fields = data.get("fields")
    if not isinstance(fields, list) or not all(
        isinstance(field, str) and field in FIELDS for field in fields
    ):
        return respond(400, {"error": f"fields must be a list of {', '.join(FIELDS)}"})
    filters = {"fields": list(dict.fromkeys(fields))}
    for name in ("keywords", "excluded", "locations"):
        words = data.get(name)
        if not isinstance(words, list) or len(words) > 40 or not all(
            isinstance(word, str) and 0 < len(word.strip()) <= 60 for word in words
        ):
            return respond(400, {"error": f"{name} must be a list of at most 40 short phrases"})
        filters[name] = list(dict.fromkeys(word.strip() for word in words))
    store.save_filters(filters)
    return respond(200, {})


def scan_now(event):
    return respond(200, scanner.scan())


def preview_email(event):
    jobs = visible_jobs(store.list_items(store.JOB), store.get_filters())
    jobs = [job for job in jobs if job["status"] == "inbox"]
    return respond(200, digest.build(jobs[:10]))


ROUTES = {
    "GET /api/state": get_state,
    "POST /api/companies": add_company,
    "DELETE /api/companies/{id}": remove_company,
    "POST /api/jobs/{id}/status": set_status,
    "PUT /api/filters": save_filters,
    "POST /api/scan": scan_now,
    "GET /api/email-preview": preview_email,
}


def handler(event, context):
    if not is_allowed(event):
        return respond(401, {"error": "The access key is missing or wrong"})
    return ROUTES[event["routeKey"]](event)

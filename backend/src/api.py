"""Lambda handler for the panel's API. API Gateway checks the user's token before it runs."""

import base64
import json
from datetime import UTC, datetime, timedelta

import boards
import digest
import scanner
import store
from fields import CHOICES, FIELDS
from matching import DEFAULT_FILTERS, in_area, in_field, is_acceptable, matches
from suggestions import SUGGESTIONS

MARKS = ("saved", "applied", "dismissed")
LANGUAGES = tuple(digest.TEXTS)
MAX_COMPANIES = 50
# "Check now" skips boards that were read a moment ago, for this user or another one.
SCAN_AGAIN_AFTER = timedelta(minutes=10)
JOB_FIELDS = ("id", "title", "company", "location", "url", "posted_at")


def respond(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store"},
        "body": json.dumps(body, default=int),
    }


def refuse(status, code):
    """The panel turns the code into a sentence in the user's language."""
    return respond(status, {"error": code})


def read_json(event):
    body = event.get("body") or ""
    try:
        if event.get("isBase64Encoded"):
            body = base64.b64decode(body)
        data = json.loads(body)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def find_user(event):
    """Return the signed-in user, creating their profile on the first visit."""
    try:
        claims = event["requestContext"]["authorizer"]["jwt"]["claims"]
        user_id, email = claims["sub"], claims["email"]
    except KeyError:
        return None
    user = store.get(store.USER, user_id)
    if user is None:
        user = {
            "id": user_id, "email": email, "language": LANGUAGES[0], "wants_email": False,
            "emailed_at": scanner.timestamp(), "filters": DEFAULT_FILTERS,
        }
        store.add(store.USER, user)
    elif user["email"] != email:
        store.update(store.USER, user_id, email=email)
    return {"companies": set(), **user}


def followed_companies(user):
    companies = [item for item in store.list_items(store.COMPANY) if item["id"] in user["companies"]]
    return sorted(companies, key=lambda company: company["name"].casefold())


def open_jobs(companies):
    """Return the open jobs of these companies as {job id: job}."""
    return {
        job["id"]: job
        for company in companies
        for job in store.list_items(store.jobs_of(company["id"]))
        if not job.get("closed")
    }


def company_of(job_id):
    """Job ids look like lever.trendyol.<number>, and company ids like lever.trendyol."""
    return ".".join(job_id.split(".")[:2])


def visible_jobs(user, jobs):
    """Jobs that match the filters, plus every job the user marked."""
    marks = {mark["id"]: mark for mark in store.list_items(store.marks_of(user["id"]))}
    inbox = [
        {**{name: job[name] for name in JOB_FIELDS}, "status": "inbox"}
        for job in jobs.values()
        if job["id"] not in marks and matches(job, user["filters"])
    ]
    marked = [
        {
            **{name: mark[name] for name in (*JOB_FIELDS, "status", "status_at")},
            # Without following the company, nobody knows whether the job is still open.
            "closed": company_of(mark["id"]) in user["companies"] and mark["id"] not in jobs,
        }
        for mark in marks.values()
    ]
    return sorted(inbox + marked, key=lambda job: (job["posted_at"], job["id"]), reverse=True)


def get_state(event, user):
    companies = followed_companies(user)
    jobs = open_jobs(companies)
    acceptable = [job for job in jobs.values() if is_acceptable(job, user["filters"])]
    matching = [company_of(job["id"]) for job in jobs.values() if matches(job, user["filters"])]
    return respond(200, {
        "user": {name: user[name] for name in ("email", "wants_email")},
        "companies": [
            {
                "id": company["id"],
                "name": company["name"],
                "open_jobs": company["open_jobs"],
                "shown_jobs": matching.count(company["id"]),
                "scanned_at": company["scanned_at"],
                "error": company.get("error"),
            }
            for company in companies
        ],
        "suggestions": [
            {"id": company_id, "name": name}
            for company_id, name in SUGGESTIONS.items() if company_id not in user["companies"]
        ],
        "fields": [
            {
                "id": field_id,
                "jobs": sum(in_field(job, field_id) for job in acceptable),
                "areas": [
                    {
                        "id": f"{field_id}.{area_id}",
                        "jobs": sum(in_area(job, field_id, area_id) for job in acceptable),
                    }
                    for area_id in field["areas"]
                ],
            }
            for field_id, field in FIELDS.items()
        ],
        "filters": user["filters"],
        "jobs": visible_jobs(user, jobs),
    })


def follow_company(event, user):
    """Follow a suggested company by its id, or any company by a link or a short name."""
    data = read_json(event)
    suggestion, text = data.get("suggestion"), data.get("board")
    suggestion = suggestion if isinstance(suggestion, str) and suggestion in SUGGESTIONS else None
    if len(user["companies"]) >= MAX_COMPANIES:
        return refuse(400, "too_many_companies")
    if suggestion:
        link = suggestion.split(".")
    elif isinstance(text, str):
        link = boards.read_link(text)
    else:
        return refuse(400, "invalid_request")

    if link and store.get(store.COMPANY, ".".join(link)):
        company_id = ".".join(link)
    else:
        try:
            if suggestion:
                source, board, jobs = *link, boards.fetch_jobs(*link)
            else:
                source, board, jobs = boards.find_board(text)
        except boards.BoardError as error:
            return refuse(400, str(error))
        company_id = f"{source}.{board}"
        if not store.get(store.COMPANY, company_id):
            scanner.add_company(source, board, jobs)

    if company_id in user["companies"]:
        return refuse(409, "already_followed")
    store.follow(user["id"], company_id)
    return respond(201, {"id": company_id})


def unfollow_company(event, user):
    store.unfollow(user["id"], event["pathParameters"]["id"])
    return respond(200, {})


def mark_job(event, user):
    job_id, status = event["pathParameters"]["id"], read_json(event).get("status")
    kind = store.marks_of(user["id"])
    if status == "inbox":
        store.delete_many(kind, [job_id])
        return respond(200, {})
    if status not in MARKS:
        return refuse(400, "invalid_request")

    job = store.get(store.jobs_of(company_of(job_id)), job_id) or store.get(kind, job_id)
    if job is None:
        return refuse(404, "job_missing")
    # A copy, so the user's list stays complete after the company removes the job.
    copy = {name: job[name] for name in JOB_FIELDS}
    store.put(kind, {**copy, "status": status, "status_at": scanner.timestamp()})
    return respond(200, {})


def save_filters(event, user):
    data = read_json(event)
    fields = data.get("fields")
    if not isinstance(fields, list) or not all(
        isinstance(choice, str) and choice in CHOICES for choice in fields
    ):
        return refuse(400, "invalid_request")
    # A whole field already has all of its areas.
    filters = {"fields": [
        choice for choice in dict.fromkeys(fields) if choice.partition(".")[0] not in fields or "." not in choice
    ]}
    for name in ("keywords", "excluded", "locations"):
        words = data.get(name)
        if not isinstance(words, list) or len(words) > 40 or not all(
            isinstance(word, str) and 0 < len(word.strip()) <= 60 for word in words
        ):
            return refuse(400, "invalid_request")
        filters[name] = list(dict.fromkeys(word.strip() for word in words))
    store.update(store.USER, user["id"], filters=filters)
    return respond(200, {})


def save_settings(event, user):
    data = read_json(event)
    wants_email, language = data.get("wants_email"), data.get("language")
    if not isinstance(wants_email, bool) or language not in LANGUAGES:
        return refuse(400, "invalid_request")
    changes = {"wants_email": wants_email, "language": language}
    if wants_email and not user["wants_email"]:
        # Only jobs found from now on are news.
        changes["emailed_at"] = scanner.timestamp()
    store.update(store.USER, user["id"], **changes)
    return respond(200, {})


def scan_now(event, user):
    limit = scanner.timestamp(datetime.now(UTC) - SCAN_AGAIN_AFTER)
    companies = followed_companies(user)
    new, failed = scanner.scan([company for company in companies if company["scanned_at"] < limit])
    return respond(200, {
        "companies": len(companies),
        "failed": failed,
        "new": sum(matches(job, user["filters"]) for job in new),
    })


def preview_email(event, user):
    language = (event.get("queryStringParameters") or {}).get("language")
    if language not in LANGUAGES:
        return refuse(400, "invalid_request")
    jobs = visible_jobs(user, open_jobs(followed_companies(user)))
    jobs = [job for job in jobs if job["status"] == "inbox"]
    return respond(200, digest.build(jobs[:10], language))


def delete_account(event, user):
    """Delete everything stored about the user. The panel then deletes the sign-in itself."""
    kind = store.marks_of(user["id"])
    store.delete_many(kind, [mark["id"] for mark in store.list_items(kind)])
    store.delete_many(store.USER, [user["id"]])
    return respond(200, {})


ROUTES = {
    "GET /api/state": get_state,
    "POST /api/companies": follow_company,
    "DELETE /api/companies/{id}": unfollow_company,
    "POST /api/jobs/{id}/status": mark_job,
    "PUT /api/filters": save_filters,
    "PUT /api/settings": save_settings,
    "POST /api/scan": scan_now,
    "GET /api/email-preview": preview_email,
    "DELETE /api/account": delete_account,
}


def handler(event, context):
    user = find_user(event)
    if user is None:
        return refuse(401, "signed_out")
    return ROUTES[event["routeKey"]](event, user)

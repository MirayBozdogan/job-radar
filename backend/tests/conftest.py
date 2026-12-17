import json

import pytest
from moto import mock_aws

import api
import boards
import digest
import local
import store
from matching import DEFAULT_FILTERS

NO_FILTERS = {"fields": [], "keywords": [], "excluded": [], "locations": []}
ACME = ("lever", "acme")


@pytest.fixture(autouse=True)
def fake_aws(monkeypatch):
    for name, value in local.FAKE_AWS.items():
        monkeypatch.setenv(name, value)
    store.table.cache_clear()
    with mock_aws():
        local.create_table()
        yield


@pytest.fixture
def board(monkeypatch):
    """A fake job board. Tests put jobs, or a BoardError, under (source, board)."""
    content = {}

    def fetch_jobs(source, name):
        result = content.get((source, name), boards.BoardError("board_missing"))
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(boards, "fetch_jobs", fetch_jobs)
    return content


@pytest.fixture
def emails(monkeypatch):
    """Emails that were sent, as (address, message)."""
    sent = []
    monkeypatch.setattr(digest, "send", lambda *email: sent.append(email))
    return sent


def call(route_key, body=None, item_id=None, user="ada", query=None):
    claims = {"sub": user, "email": f"{user}@example.com"}
    response = api.handler(
        {
            "routeKey": route_key,
            "pathParameters": {"id": item_id},
            "queryStringParameters": query,
            "requestContext": {"authorizer": {"jwt": {"claims": claims}}},
            "body": json.dumps(body),
        },
        None,
    )
    return response["statusCode"], json.loads(response["body"])


def follow_acme(user="ada", fields=("software",), wants_email=True):
    call("PUT /api/filters", {**DEFAULT_FILTERS, "fields": list(fields)}, user=user)
    call("PUT /api/settings", {"wants_email": wants_email, "language": "en"}, user=user)
    assert call("POST /api/companies", {"board": "acme"}, user=user)[0] == 201


def jobs(user="ada"):
    """The user's jobs as {title: status}."""
    return {job["title"]: job["status"] for job in call("GET /api/state", user=user)[1]["jobs"]}


def make_job(number, title="Software Engineer", location="Istanbul, Turkey"):
    return {
        "id": f"lever.acme.{number}",
        "title": title,
        "location": location,
        "url": f"https://jobs.lever.co/acme/{number}",
        "posted_at": "2026-12-01",
    }

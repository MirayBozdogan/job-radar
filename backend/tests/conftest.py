import hashlib
import json

import pytest
from moto import mock_aws

import api
import boards
import digest
import local
import store


@pytest.fixture(autouse=True)
def fake_aws(monkeypatch):
    for name, value in local.FAKE_AWS.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("ACCESS_KEY_SHA256", hashlib.sha256(b"secret").hexdigest())
    store.table.cache_clear()
    with mock_aws():
        local.create_table()
        yield


@pytest.fixture
def board(monkeypatch):
    """A fake job board. Tests put jobs, or a BoardError, under (source, board)."""
    content = {}

    def fetch_jobs(source, name):
        result = content.get((source, name), boards.BoardError("This job board does not exist"))
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(boards, "fetch_jobs", fetch_jobs)
    return content


@pytest.fixture
def emails(monkeypatch):
    sent = []
    monkeypatch.setattr(digest, "send", sent.append)
    return sent


@pytest.fixture
def call():
    def call(route_key, body=None, item_id=None, key="secret"):
        response = api.handler(
            {
                "routeKey": route_key,
                "pathParameters": {"id": item_id},
                "headers": {"x-access-key": key},
                "body": json.dumps(body),
            },
            None,
        )
        return response["statusCode"], json.loads(response["body"])

    return call


def make_job(number, title="Software Engineer", location="Istanbul, Turkey"):
    return {
        "id": f"lever.acme.{number}",
        "title": title,
        "location": location,
        "url": f"https://jobs.lever.co/acme/{number}",
        "posted_at": "2026-12-01",
    }

import pytest

import api
from conftest import make_job

ACME = ("lever", "acme")


@pytest.fixture
def follow(board, emails, call):
    board[ACME] = [make_job(1), make_job(2, "Senior Engineer")]
    assert call("POST /api/companies", {"board": "acme"})[0] == 201


@pytest.mark.parametrize("route_key", api.ROUTES)
def test_every_route_needs_the_access_key(call, route_key):
    assert call(route_key, {}, "x", key="wrong")[0] == 401
    assert call(route_key, {}, "x", key="")[0] == 401


def test_state_shows_only_matching_jobs(follow, call):
    _, state = call("GET /api/state")
    assert [job["title"] for job in state["jobs"]] == ["Software Engineer"]
    assert state["companies"][0]["name"] == "Acme"
    assert (state["companies"][0]["open_jobs"], state["companies"][0]["shown_jobs"]) == (2, 1)


def test_a_company_is_added_once(follow, call):
    assert call("POST /api/companies", {"board": "acme"})[0] == 409


@pytest.mark.parametrize("body", [None, {}, {"board": 5}, {"board": " "}, {"board": "nobody"}])
def test_rejects_bad_companies(board, call, body):
    assert call("POST /api/companies", body)[0] == 400


def test_changing_filters_changes_the_list(follow, call):
    filters = {"keywords": ["senior", " senior "], "excluded": [], "locations": []}
    assert call("PUT /api/filters", filters)[0] == 200
    _, state = call("GET /api/state")
    assert state["filters"]["keywords"] == ["senior"]
    assert [job["title"] for job in state["jobs"]] == ["Senior Engineer"]


@pytest.mark.parametrize("keywords", [None, "senior", [""], [1], ["a" * 61], ["a"] * 41])
def test_rejects_bad_filters(call, keywords):
    body = {"keywords": keywords, "excluded": [], "locations": []}
    assert call("PUT /api/filters", body)[0] == 400


def test_status_changes(follow, call):
    assert call("POST /api/jobs/{id}/status", {"status": "saved"}, "lever.acme.1")[0] == 200
    assert call("GET /api/state")[1]["jobs"][0]["status"] == "saved"
    assert call("POST /api/jobs/{id}/status", {"status": "lost"}, "lever.acme.1")[0] == 400
    assert call("POST /api/jobs/{id}/status", {"status": "saved"}, "lever.acme.9")[0] == 404


def test_removing_a_company_keeps_applications(follow, call):
    call("POST /api/jobs/{id}/status", {"status": "applied"}, "lever.acme.1")
    assert call("DELETE /api/companies/{id}", item_id="lever.acme")[0] == 200
    _, state = call("GET /api/state")
    assert state["companies"] == []
    assert [job["status"] for job in state["jobs"]] == ["applied"]

    call("POST /api/companies", {"board": "acme"})
    assert call("GET /api/state")[1]["jobs"][0]["status"] == "applied"


def test_email_preview_shows_the_inbox(follow, call):
    _, email = call("GET /api/email-preview")
    assert "Software Engineer" in email["html"]

import pytest

import api
from conftest import make_job

ACME = ("lever", "acme")
FILTERS = {"fields": [], "keywords": [], "excluded": [], "locations": []}


@pytest.fixture
def follow(board, emails, call):
    board[ACME] = [make_job(1), make_job(2, "Garson")]
    call("PUT /api/filters", {**FILTERS, "fields": ["software"]})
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
    filters = {**FILTERS, "keywords": ["garson", " garson "]}
    assert call("PUT /api/filters", filters)[0] == 200
    _, state = call("GET /api/state")
    assert state["filters"]["keywords"] == ["garson"]
    assert [job["title"] for job in state["jobs"]] == ["Garson"]


@pytest.mark.parametrize("keywords", [None, "senior", [""], [1], ["a" * 61], ["a"] * 41])
def test_rejects_bad_filters(call, keywords):
    assert call("PUT /api/filters", {**FILTERS, "keywords": keywords})[0] == 400


@pytest.mark.parametrize("fields", [None, "software", ["astronaut"], [["software"]]])
def test_rejects_unknown_fields(call, fields):
    assert call("PUT /api/filters", {**FILTERS, "fields": fields})[0] == 400


def test_state_counts_open_jobs_in_every_field(follow, call):
    counts = {field["id"]: field["jobs"] for field in call("GET /api/state")[1]["fields"]}
    assert (counts["software"], counts["hospitality"], counts["health"]) == (1, 1, 0)


def test_every_kind_of_work_is_shown_until_one_is_chosen(follow, call):
    call("PUT /api/filters", FILTERS)
    assert len(call("GET /api/state")[1]["jobs"]) == 2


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

import pytest

import api
import boards
import scanner
import store
from conftest import ACME, NO_FILTERS, call, follow_acme, jobs, make_job


@pytest.fixture
def followed(board, emails):
    board[ACME] = [make_job(1), make_job(2, "Garson")]
    follow_acme()


def mark(status, number=1, user="ada"):
    return call("POST /api/jobs/{id}/status", {"status": status}, f"lever.acme.{number}", user)[0]


@pytest.mark.parametrize("route_key", api.ROUTES)
@pytest.mark.parametrize("claims", [{}, {"sub": "ada"}])
def test_every_route_needs_a_signed_in_user(route_key, claims):
    event = {"routeKey": route_key, "requestContext": {"authorizer": {"jwt": {"claims": claims}}}}
    assert api.handler(event, None)["statusCode"] == 401
    assert api.handler({"routeKey": route_key}, None)["statusCode"] == 401


def test_state_shows_only_matching_jobs(followed):
    _, state = call("GET /api/state")
    assert [job["title"] for job in state["jobs"]] == ["Software Engineer"]
    [company] = state["companies"]
    assert (company["name"], company["open_jobs"], company["shown_jobs"]) == ("Acme", 2, 1)
    assert state["user"] == {"email": "ada@example.com", "wants_email": True}


def test_users_do_not_see_each_other(followed):
    mark("applied")
    _, state = call("GET /api/state", user="bob")
    assert (state["companies"], state["jobs"]) == ([], [])

    follow_acme("bob", ["software", "hospitality"])
    assert jobs("bob") == {"Software Engineer": "inbox", "Garson": "inbox"}
    mark("dismissed", user="bob")
    assert jobs("ada") == {"Software Engineer": "applied"}

    call("DELETE /api/companies/{id}", item_id="lever.acme", user="bob")
    assert len(call("GET /api/state")[1]["companies"]) == 1


def test_a_stored_company_is_followed_without_reading_its_board(followed, board):
    board[ACME] = boards.BoardError("board_unavailable")
    link = {"board": "https://jobs.lever.co/acme"}
    assert call("POST /api/companies", link, user="bob")[0] == 201
    assert len(jobs("bob")) == 2


def test_a_company_is_followed_once(followed):
    assert call("POST /api/companies", {"board": "acme"}) == (409, {"error": "already_followed"})


def test_following_a_suggestion(board):
    board["lever", "dreamgames"] = [make_job(1)]
    assert call("POST /api/companies", {"suggestion": "lever.dreamgames"})[0] == 201
    _, state = call("GET /api/state")
    assert state["companies"][0]["name"] == "Dream Games"
    assert "lever.dreamgames" not in [item["id"] for item in state["suggestions"]]


def test_the_number_of_companies_is_limited(followed, monkeypatch):
    monkeypatch.setattr(api, "MAX_COMPANIES", 1)
    assert call("POST /api/companies", {"board": "acme"})[1]["error"] == "too_many_companies"


@pytest.mark.parametrize(
    "body",
    [None, {}, {"board": 5}, {"board": " "}, {"board": "nobody"}, {"suggestion": ["x"]},
     {"suggestion": "lever.unknown"}],
)
def test_rejects_bad_companies(board, body):
    assert call("POST /api/companies", body)[0] == 400


def test_changing_filters_changes_the_list(followed):
    assert call("PUT /api/filters", {**NO_FILTERS, "keywords": ["garson", " garson "]})[0] == 200
    assert call("GET /api/state")[1]["filters"]["keywords"] == ["garson"]
    assert jobs() == {"Garson": "inbox"}


@pytest.mark.parametrize("keywords", [None, "senior", [""], [1], ["a" * 61], ["a"] * 41])
def test_rejects_bad_filters(keywords):
    assert call("PUT /api/filters", {**NO_FILTERS, "keywords": keywords})[0] == 400


def test_saves_areas_and_drops_the_areas_of_a_whole_field():
    choices = ["software.development", "engineering", "engineering.mechanical", "software.data"]
    assert call("PUT /api/filters", {**NO_FILTERS, "fields": choices})[0] == 200
    assert call("GET /api/state")[1]["filters"]["fields"] == [
        "software.development", "engineering", "software.data"
    ]


@pytest.mark.parametrize(
    "fields", [None, "software", ["astronaut"], [["software"]], ["software.astronaut"], ["software."]]
)
def test_rejects_unknown_fields(fields):
    assert call("PUT /api/filters", {**NO_FILTERS, "fields": fields})[0] == 400


def test_state_counts_open_jobs_in_every_field(followed):
    counts = {field["id"]: field["jobs"] for field in call("GET /api/state")[1]["fields"]}
    assert (counts["software"], counts["hospitality"], counts["health"]) == (1, 1, 0)
    areas = {area["id"]: area["jobs"] for field in call("GET /api/state")[1]["fields"] for area in field["areas"]}
    assert (areas["software.development"], areas["software.data"]) == (1, 0)


def test_counts_follow_the_words_of_the_filters(followed):
    call("PUT /api/filters", {**NO_FILTERS, "keywords": ["garson"]})
    counts = {field["id"]: field["jobs"] for field in call("GET /api/state")[1]["fields"]}
    assert (counts["software"], counts["hospitality"]) == (0, 1)


def test_every_kind_of_work_is_shown_until_one_is_chosen(followed):
    call("PUT /api/filters", NO_FILTERS)
    assert len(jobs()) == 2


def test_marking_jobs(followed):
    assert mark("saved") == 200
    assert jobs() == {"Software Engineer": "saved"}
    assert mark("inbox") == 200
    assert jobs() == {"Software Engineer": "inbox"}
    assert mark("lost") == 400
    assert mark("saved", number=9) == 404


def test_applications_stay_after_the_job_is_gone(followed, board):
    mark("applied")
    board[ACME] = []
    scanner.handler(None, None)
    [job] = call("GET /api/state")[1]["jobs"]
    assert (job["status"], job["closed"]) == ("applied", True)

    call("DELETE /api/companies/{id}", item_id="lever.acme")
    store.delete_many(store.jobs_of("lever.acme"), ["lever.acme.1"])
    assert jobs() == {"Software Engineer": "applied"}
    assert mark("saved") == 200


def test_check_now_skips_boards_that_were_just_read(followed, board):
    board[ACME] = [make_job(1), make_job(3)]
    assert call("POST /api/scan")[1] == {"companies": 1, "failed": 0, "new": 0}


@pytest.mark.parametrize(
    "body", [None, {"wants_email": 1, "language": "en"}, {"wants_email": True, "language": "xx"}]
)
def test_rejects_bad_settings(body):
    assert call("PUT /api/settings", body)[0] == 400


def test_email_preview_shows_the_inbox(followed):
    _, email = call("GET /api/email-preview", query={"language": "tr"})
    assert "Software Engineer" in email["html"] and "yeni ilan" in email["subject"]
    assert call("GET /api/email-preview")[0] == 400


def test_deleting_an_account_deletes_only_its_data(followed):
    follow_acme("bob")
    mark("applied")
    mark("applied", user="bob")
    assert call("DELETE /api/account")[0] == 200
    assert [user["id"] for user in store.list_items(store.USER)] == ["bob"]
    assert store.list_items(store.marks_of("ada")) == []
    assert jobs("bob") == {"Software Engineer": "applied"}

import io
import json
import urllib.error

import pytest

import boards


@pytest.fixture
def web(monkeypatch):
    pages = {}

    def urlopen(request, timeout):
        if request.full_url not in pages:
            raise urllib.error.HTTPError(request.full_url, 404, "Not Found", {}, None)
        return io.BytesIO(json.dumps(pages[request.full_url]).encode())

    monkeypatch.setattr(boards.urllib.request, "urlopen", urlopen)
    return pages


GREENHOUSE = "https://boards-api.greenhouse.io/v1/boards/acme/jobs"
LEVER = "https://api.lever.co/v0/postings/acme?mode=json"
LEVER_JOB = {
    "id": "abc",
    "text": "Backend Developer ",
    "categories": {"location": "Istanbul", "allLocations": ["Istanbul", "Ankara"]},
    "workplaceType": "remote",
    "createdAt": 1766401978539,
    "hostedUrl": "https://jobs.lever.co/acme/abc",
}


def test_reads_greenhouse(web):
    web[GREENHOUSE] = {"jobs": [{
        "id": 7, "title": "Intern", "location": {"name": "Remote"},
        "absolute_url": "https://example.com/7",
        "first_published": "2026-12-16T04:49:42-05:00", "updated_at": "2026-12-17T00:00:00Z",
    }]}
    assert boards.fetch_jobs("greenhouse", "acme") == [{
        "id": "greenhouse.acme.7", "title": "Intern", "location": "Remote",
        "url": "https://example.com/7", "posted_at": "2026-12-16",
    }]


def test_reads_lever(web):
    web[LEVER] = [LEVER_JOB]
    assert boards.fetch_jobs("lever", "acme") == [{
        "id": "lever.acme.abc", "title": "Backend Developer",
        "location": "Istanbul, Ankara (Remote)",
        "url": "https://jobs.lever.co/acme/abc", "posted_at": "2025-12-22",
    }]


def test_lever_country_is_part_of_the_location(web):
    job = {**LEVER_JOB, "country": "TR", "workplaceType": "onsite"}
    web[LEVER] = [job, {**job, "categories": {"location": "İzmir, Türkiye"}}]
    places = [job["location"] for job in boards.fetch_jobs("lever", "acme")]
    assert places == ["Istanbul, Ankara, Turkey", "İzmir, Türkiye"]


def smartrecruiters_page(offset):
    return f"https://api.smartrecruiters.com/v1/companies/acme/postings?country=tr&limit=100&offset={offset}"


def posting(number):
    return {
        "id": str(number), "name": "Garson", "company": {"identifier": "Acme"},
        "releasedDate": "2026-12-17T14:17:17.440Z", "location": {"city": "Bursa", "remote": False},
    }


def test_reads_every_smartrecruiters_page(web):
    web[smartrecruiters_page(0)] = {"totalFound": 3, "content": [posting(1), posting(2)]}
    web[smartrecruiters_page(2)] = {"totalFound": 3, "content": [posting(2)]}
    jobs = boards.fetch_jobs("smartrecruiters", "acme")
    assert [job["id"] for job in jobs] == ["smartrecruiters.acme.1", "smartrecruiters.acme.2"]
    assert jobs[0] == {
        "id": "smartrecruiters.acme.1", "title": "Garson", "location": "Bursa, Turkey",
        "url": "https://jobs.smartrecruiters.com/Acme/1", "posted_at": "2026-12-17",
    }


@pytest.mark.parametrize("text", ["acme", "https://careers.smartrecruiters.com/Acme"])
def test_an_empty_smartrecruiters_board_is_not_found(web, text):
    web[smartrecruiters_page(0)] = {"totalFound": 0, "content": []}
    with pytest.raises(boards.BoardError):
        boards.find_board(text)
    web[smartrecruiters_page(0)] = {"totalFound": 1, "content": [posting(1)]}
    assert boards.find_board(text)[:2] == ("smartrecruiters", "acme")


def test_type_of_work_is_not_a_location(web):
    categories = {"location": "Full-time", "allLocations": ["Full-time"]}
    web[LEVER] = [{**LEVER_JOB, "categories": categories, "workplaceType": "onsite"}]
    assert boards.fetch_jobs("lever", "acme")[0]["location"] == ""


@pytest.mark.parametrize(
    "text", ["acme", " ACME ", "https://jobs.lever.co/acme", "jobs.lever.co/acme/abc?x=1"]
)
def test_finds_a_board_by_name_or_link(web, text):
    web[LEVER] = [LEVER_JOB]
    source, board, jobs = boards.find_board(text)
    assert (source, board, len(jobs)) == ("lever", "acme", 1)


def test_prefers_the_board_that_has_jobs(web):
    web[GREENHOUSE] = {"jobs": []}
    web[LEVER] = [LEVER_JOB]
    assert boards.find_board("acme")[0] == "lever"


@pytest.mark.parametrize("text", ["nobody", "https://example.com/acme", "../admin", "a b"])
def test_rejects_unknown_boards(web, text):
    with pytest.raises(boards.BoardError):
        boards.find_board(text)


def test_unknown_format_is_a_board_error(web):
    web[GREENHOUSE] = {"jobs": [{"id": 1}]}
    with pytest.raises(boards.BoardError):
        boards.fetch_jobs("greenhouse", "acme")

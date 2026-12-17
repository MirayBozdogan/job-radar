import pytest

import boards
import digest
import scanner
import store
from conftest import make_job
from matching import DEFAULT_FILTERS

ACME = ("lever", "acme")


@pytest.fixture
def follow(board, emails):
    """Look for software jobs at a company that has one open job."""
    store.save_filters({**DEFAULT_FILTERS, "fields": ["software"]})
    board[ACME] = [make_job(1)]
    scanner.add_company(*ACME, "Acme", board[ACME])


def stored():
    return {job["id"][-1]: job for job in store.list_items(store.JOB)}


def test_jobs_from_the_first_look_are_not_emailed(follow, emails):
    assert scanner.scan()["new"] == 0
    assert emails == []
    assert list(stored()) == ["1"]


def test_a_new_matching_job_is_emailed_once(follow, board, emails):
    board[ACME] = [make_job(1), make_job(2, "Junior Developer"), make_job(3, "Chef")]
    assert scanner.scan()["new"] == 1
    assert scanner.scan()["new"] == 0
    assert [email["subject"] for email in emails] == ["1 new job on your radar"]
    assert "Junior Developer" in emails[0]["text"]
    assert set(stored()) == {"1", "2", "3"}


def test_a_failed_email_is_sent_by_the_next_scan(follow, board, emails, monkeypatch):
    def broken(message):
        raise RuntimeError("SES is down")

    board[ACME] = [make_job(1), make_job(2)]
    with monkeypatch.context() as patch:
        patch.setattr(digest, "send", broken)
        with pytest.raises(RuntimeError):
            scanner.scan()
    assert scanner.scan()["new"] == 1
    assert len(emails) == 1


def test_a_board_error_does_not_close_jobs(follow, board):
    board[ACME] = boards.BoardError("The job board could not be reached")
    assert scanner.scan()["failed"] == 1
    assert "closed" not in stored()["1"]
    assert store.list_items(store.COMPANY)[0]["error"] == "The job board could not be reached"

    board[ACME] = [make_job(1)]
    scanner.scan()
    assert "error" not in store.list_items(store.COMPANY)[0]


def test_a_removed_job_closes_and_can_open_again(follow, board, emails):
    board[ACME] = []
    scanner.scan()
    assert stored()["1"]["closed"] is True
    assert "expires_at" in stored()["1"]

    board[ACME] = [make_job(1)]
    scanner.scan()
    assert "closed" not in stored()["1"]
    assert "expires_at" not in stored()["1"]
    assert emails == []


def test_a_closed_job_is_kept_if_the_user_applied(follow, board):
    store.update(store.JOB, "lever.acme.1", status="applied")
    board[ACME] = []
    scanner.scan()
    assert stored()["1"]["closed"] is True
    assert "expires_at" not in stored()["1"]


def test_a_scan_updates_details_but_not_the_status(follow, board):
    store.update(store.JOB, "lever.acme.1", status="saved")
    board[ACME] = [make_job(1, "Backend Engineer")]
    scanner.scan()
    assert stored()["1"]["title"] == "Backend Engineer"
    assert stored()["1"]["status"] == "saved"


def test_email_escapes_html():
    job = {**make_job(1, "<script>alert(1)</script>"), "company": "Acme"}
    assert "<script>" not in digest.build([job])["html"]

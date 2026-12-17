import pytest
from botocore.exceptions import ClientError

import boards
import digest
import scanner
import store
from conftest import ACME, call, follow_acme, jobs, make_job


@pytest.fixture
def followed(board, emails):
    """Ada follows a company with one open job and wants emails about software jobs."""
    board[ACME] = [make_job(1)]
    follow_acme()


def run():
    return scanner.handler(None, None)


def stored():
    return {job["id"][-1]: job for job in store.list_items(store.jobs_of("lever.acme"))}


def test_jobs_from_the_first_look_are_not_emailed(followed, emails):
    assert run()["new"] == 0
    assert emails == []
    assert list(stored()) == ["1"]


def test_a_new_matching_job_is_emailed_once(followed, board, emails):
    board[ACME] = [make_job(1), make_job(2, "Backend Developer"), make_job(3, "Garson")]
    assert run() == {"companies": 1, "failed": 0, "new": 2, "emails": 1}
    assert run()["emails"] == 0
    [(address, message)] = emails
    assert address == "ada@example.com"
    assert message["subject"] == "1 new job on your radar"
    assert "Backend Developer" in message["text"]


def test_every_user_gets_their_own_jobs(followed, board, emails):
    follow_acme("bob", ["hospitality"])
    follow_acme("eve", ["software"], wants_email=False)
    board[ACME] = [make_job(2, "Backend Developer"), make_job(3, "Garson")]
    run()
    texts = {address: message["text"] for address, message in emails}
    assert set(texts) == {"ada@example.com", "bob@example.com"}
    assert "Backend Developer" in texts["ada@example.com"] and "Garson" not in texts["ada@example.com"]
    assert "Garson" in texts["bob@example.com"]


def test_a_failed_email_is_sent_by_the_next_scan(followed, board, emails, monkeypatch):
    follow_acme("bob")
    working = digest.send

    def broken_for_ada(address, message):
        if address == "ada@example.com":
            raise ClientError({"Error": {"Code": "MessageRejected"}}, "SendEmail")
        working(address, message)

    board[ACME] = [make_job(1), make_job(2)]
    with monkeypatch.context() as patch:
        patch.setattr(digest, "send", broken_for_ada)
        run()
    assert [address for address, _ in emails] == ["bob@example.com"]
    run()
    assert [address for address, _ in emails] == ["bob@example.com", "ada@example.com"]


def test_a_job_found_by_another_users_check_is_still_emailed(followed, board, emails, monkeypatch):
    monkeypatch.setattr("api.SCAN_AGAIN_AFTER", scanner.timedelta(0))
    follow_acme("bob")
    board[ACME] = [make_job(1), make_job(2)]
    assert call("POST /api/scan", user="bob")[1]["new"] == 1
    assert emails == []
    run()
    assert len(emails) == 2


def test_turning_emails_on_does_not_send_old_news(board, emails):
    board[ACME] = [make_job(1)]
    follow_acme(wants_email=False)
    board[ACME] = [make_job(1), make_job(2)]
    run()
    call("PUT /api/settings", {"wants_email": True, "language": "tr"})
    run()
    assert emails == []
    board[ACME] = [make_job(1), make_job(2), make_job(3)]
    run()
    assert [message["subject"] for _, message in emails] == ["Radarında 1 yeni ilan var"]


def test_a_board_error_does_not_close_jobs(followed, board):
    board[ACME] = boards.BoardError("board_unavailable")
    assert run()["failed"] == 1
    assert "closed" not in stored()["1"]
    assert call("GET /api/state")[1]["companies"][0]["error"] == "board_unavailable"

    board[ACME] = [make_job(1)]
    run()
    assert call("GET /api/state")[1]["companies"][0]["error"] is None


def test_a_removed_job_closes_and_can_open_again(followed, board, emails):
    board[ACME] = []
    run()
    assert jobs() == {}
    assert stored()["1"]["closed"] is True and "expires_at" in stored()["1"]

    board[ACME] = [make_job(1, "Backend Engineer")]
    run()
    assert jobs() == {"Backend Engineer": "inbox"}
    assert "expires_at" not in stored()["1"]
    assert emails == []


def test_unfollowed_companies_are_removed_after_a_while(followed, monkeypatch):
    call("DELETE /api/companies/{id}", item_id="lever.acme")
    run()
    assert store.list_items(store.COMPANY) != []
    monkeypatch.setattr(scanner, "KEEP_UNFOLLOWED", scanner.timedelta(0))
    run()
    assert store.list_items(store.COMPANY) == [] and stored() == {}


@pytest.mark.parametrize("language", digest.TEXTS)
def test_email_escapes_html(language):
    job = {**make_job(1, "<script>alert(1)</script>"), "company": "Acme"}
    assert "<script>" not in digest.build([job], language)["html"]

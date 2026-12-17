import pytest

from local_users import CODE, LocalUsers

ADA = {"Username": "Ada@example.com", "Password": "a long password"}


@pytest.fixture
def users(tmp_path):
    return LocalUsers(tmp_path / "users.json")


def sign_in(users, password="a long password"):
    parameters = {"USERNAME": "ada@example.com", "PASSWORD": password}
    status, body = users.call("InitiateAuth", {
        "AuthFlow": "USER_PASSWORD_AUTH", "AuthParameters": parameters,
    })
    return body["AuthenticationResult"]["IdToken"] if status == 200 else body["__type"]


def test_signing_up_needs_the_code(users):
    assert users.call("SignUp", ADA)[0] == 200
    assert users.call("SignUp", ADA)[1]["__type"] == "UsernameExistsException"
    assert sign_in(users) == "UserNotConfirmedException"
    wrong = {"Username": "ada@example.com", "ConfirmationCode": "000000"}
    assert users.call("ConfirmSignUp", wrong)[1]["__type"] == "CodeMismatchException"
    assert users.call("ConfirmSignUp", {**wrong, "ConfirmationCode": CODE})[0] == 200
    assert sign_in(users, "wrong password") == "NotAuthorizedException"

    token = sign_in(users)
    again = LocalUsers(users.path)
    assert again.claims(token)["email"] == "ada@example.com"
    assert "a long password" not in users.path.read_text()

    again.call("DeleteUser", {"AccessToken": token})
    assert again.claims(token) is None


def test_a_token_is_needed(users):
    assert users.claims("") is None
    assert users.call("SignUp", {**ADA, "Password": "short"})[1]["__type"] == "InvalidPasswordException"

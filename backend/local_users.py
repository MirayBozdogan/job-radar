"""A small stand-in for Amazon Cognito. It answers the few requests the panel sends.

Only for this computer: every confirmation code is 123456, and users are kept in a file.
"""

import hashlib
import json
import secrets

CODE = "123456"
MIN_PASSWORD = 10


class Refused(Exception):
    """The request is refused, with the same error names as Cognito."""


def hash_password(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


class LocalUsers:
    def __init__(self, path):
        self.path = path
        data = json.loads(path.read_text("utf-8")) if path.exists() else {}
        self.users, self.sessions = data.get("users", {}), data.get("sessions", {})

    def call(self, target, body):
        """Answer one request. Returns (HTTP status, response body)."""
        actions = {
            "SignUp": self.sign_up,
            "ConfirmSignUp": self.confirm_sign_up,
            "ResendConfirmationCode": self.send_code,
            "InitiateAuth": self.sign_in,
            "ForgotPassword": self.send_code,
            "ConfirmForgotPassword": self.reset_password,
            "RevokeToken": self.sign_out,
            "DeleteUser": self.delete_user,
        }
        action = actions.get(target.removeprefix("AWSCognitoIdentityProviderService."))
        if action is None:
            return 400, {"__type": "UnknownOperationException"}
        try:
            response = action(body)
        except Refused as error:
            return 400, {"__type": str(error)}
        self.path.parent.mkdir(exist_ok=True)
        data = {"users": self.users, "sessions": self.sessions}
        self.path.write_text(json.dumps(data), "utf-8")
        return 200, response

    def claims(self, token):
        """Return what API Gateway would read from the token, or None."""
        email = self.sessions.get(token)
        user = self.users.get(email)
        return user and {"sub": user["id"], "email": email}

    def find(self, body, error):
        email = body["Username"].strip().lower()
        if email not in self.users:
            raise Refused(error)
        return email, self.users[email]

    def set_password(self, user, password):
        if len(password) < MIN_PASSWORD:
            raise Refused("InvalidPasswordException")
        user["salt"] = secrets.token_hex(16)
        user["password"] = hash_password(password, user["salt"])

    def sign_up(self, body):
        email = body["Username"].strip().lower()
        if email in self.users:
            raise Refused("UsernameExistsException")
        user = {"id": secrets.token_hex(16), "confirmed": False}
        self.set_password(user, body["Password"])
        self.users[email] = user
        return self.send_code(body)

    def send_code(self, body):
        print(f"\n--- Email (not sent): confirmation code {CODE} ---\n", flush=True)
        return {}

    def confirm_sign_up(self, body):
        _, user = self.find(body, "CodeMismatchException")
        self.check_code(body)
        user["confirmed"] = True
        return {}

    def check_code(self, body):
        if body["ConfirmationCode"] != CODE:
            raise Refused("CodeMismatchException")

    def sign_in(self, body):
        parameters = body["AuthParameters"]
        if body["AuthFlow"] == "REFRESH_TOKEN_AUTH":
            token = parameters["REFRESH_TOKEN"]
            if token not in self.sessions:
                raise Refused("NotAuthorizedException")
        else:
            email, user = self.find(
                {"Username": parameters["USERNAME"]}, "NotAuthorizedException"
            )
            password = hash_password(parameters["PASSWORD"], user["salt"])
            if not secrets.compare_digest(password, user["password"]):
                raise Refused("NotAuthorizedException")
            if not user["confirmed"]:
                raise Refused("UserNotConfirmedException")
            token = secrets.token_urlsafe(32)
            self.sessions[token] = email
        # Cognito sends three different tokens. Here one is enough.
        tokens = {"IdToken": token, "AccessToken": token, "ExpiresIn": 3600}
        if body["AuthFlow"] != "REFRESH_TOKEN_AUTH":
            tokens["RefreshToken"] = token
        return {"AuthenticationResult": tokens}

    def reset_password(self, body):
        email, user = self.find(body, "CodeMismatchException")
        self.check_code(body)
        self.set_password(user, body["Password"])
        self.forget_sessions(email)
        return {}

    def sign_out(self, body):
        self.sessions.pop(body["Token"], None)
        return {}

    def delete_user(self, body):
        email = self.sessions.get(body["AccessToken"])
        if email is None:
            raise Refused("NotAuthorizedException")
        del self.users[email]
        self.forget_sessions(email)
        return {}

    def forget_sessions(self, email):
        self.sessions = {token: owner for token, owner in self.sessions.items() if owner != email}

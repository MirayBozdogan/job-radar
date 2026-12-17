"""Run Job Radar on this computer with a fake AWS. Data is kept in .local."""

import json
import os
import re
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

import boto3
from moto import mock_aws

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
import api
import digest
import scanner
import store
from local_users import LocalUsers

PORT = 8000
SCAN_EVERY = 3600
PANEL = ROOT.parent / "frontend" / "dist"
DATA = ROOT / ".local" / "data.json"
FAKE_AWS = {
    "AWS_ACCESS_KEY_ID": "fake",
    "AWS_SECRET_ACCESS_KEY": "fake",
    "AWS_DEFAULT_REGION": "eu-north-1",
    "TABLE_NAME": "job-radar",
    "SENDER": "job-radar@localhost",
}
lock = threading.Lock()
users = LocalUsers(ROOT / ".local" / "users.json")


def create_table():
    boto3.client("dynamodb").create_table(
        TableName=FAKE_AWS["TABLE_NAME"],
        KeySchema=[
            {"AttributeName": "kind", "KeyType": "HASH"},
            {"AttributeName": "id", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": "kind", "AttributeType": "S"},
            {"AttributeName": "id", "AttributeType": "S"},
        ],
        BillingMode="PAY_PER_REQUEST",
    )


def load_data():
    if DATA.exists():
        with store.table().batch_writer() as batch:
            for item in json.loads(DATA.read_text("utf-8")):
                if "companies" in item:
                    item["companies"] = set(item["companies"])
                batch.put_item(Item=item)


def save_data():
    items = store.table().scan()["Items"]
    DATA.parent.mkdir(exist_ok=True)
    draft = DATA.with_suffix(".tmp")
    draft.write_text(json.dumps(items, default=to_json, ensure_ascii=False), "utf-8")
    draft.replace(DATA)


def to_json(value):
    return sorted(value) if isinstance(value, set) else int(value)


def print_email(address, message):
    print(f"\n--- Email (not sent) to {address}: {message['subject']} ---", flush=True)
    print(f"{message['text']}\n---\n", flush=True)


def scan_regularly(stop):
    while not stop.wait(SCAN_EVERY):
        with lock:
            scanner.handler(None, None)
            save_data()


def match_route(method, path):
    """Pick the route like API Gateway does. Returns (route key, path parameters)."""
    for route_key in api.ROUTES:
        route_method, route_path = route_key.split(" ")
        pattern = re.sub(r"{(\w+)}", r"(?P<\1>[^/]+)", route_path)
        match = re.fullmatch(pattern, path)
        if route_method == method and match:
            return route_key, {name: unquote(value) for name, value in match.groupdict().items()}
    return None, {}


class LocalServer(SimpleHTTPRequestHandler):
    def __init__(self, *arguments):
        super().__init__(*arguments, directory=str(PANEL))

    def do_GET(self):
        if self.path.startswith("/api/"):
            self.answer()
        elif self.path == "/config.json":
            self.send_json(200, json.dumps({"cognito": "/cognito", "clientId": "local"}))
        else:
            super().do_GET()

    def answer(self):
        # Other websites open in the same browser must not be able to use this server.
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).hostname not in ("localhost", "127.0.0.1"):
            self.send_error(403)
            return
        body = self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8", "replace")
        with lock:
            if self.path == "/cognito":
                status, answer = users.call(self.headers["X-Amz-Target"], json.loads(body))
                self.send_json(status, json.dumps(answer))
            else:
                self.call_api(body)

    def call_api(self, body):
        url = urlsplit(self.path)
        route_key, parameters = match_route(self.command, url.path)
        if route_key is None:
            self.send_error(404)
            return
        claims = users.claims(self.headers.get("Authorization", "").removeprefix("Bearer "))
        if claims is None:
            self.send_json(401, json.dumps({"message": "Unauthorized"}))
            return
        event = {
            "routeKey": route_key,
            "pathParameters": parameters,
            "queryStringParameters": dict(parse_qsl(url.query)),
            "requestContext": {"authorizer": {"jwt": {"claims": claims}}},
            "body": body,
            "isBase64Encoded": False,
        }
        response = api.handler(event, None)
        save_data()
        self.send_json(response["statusCode"], response["body"])

    def send_json(self, status, text):
        payload = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_POST = do_PUT = do_DELETE = answer

    def log_message(self, *arguments):
        pass


if __name__ == "__main__":
    os.environ.update(FAKE_AWS)
    digest.send = print_email
    with mock_aws():
        create_table()
        load_data()
        stop = threading.Event()
        threading.Thread(target=scan_regularly, args=(stop,), daemon=True).start()
        print(f"Job Radar is running at http://localhost:{PORT} (Ctrl+C to stop)", flush=True)
        try:
            ThreadingHTTPServer(("127.0.0.1", PORT), LocalServer).serve_forever()
        except KeyboardInterrupt:
            stop.set()

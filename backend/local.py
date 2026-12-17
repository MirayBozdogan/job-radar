"""Run Job Radar on this computer with a fake AWS. Data is kept in .local/data.json."""

import hashlib
import json
import os
import re
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

import boto3
from moto import mock_aws

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / "src"))
import api
import digest
import scanner
import store

PORT = 8000
SCAN_EVERY = 3600
PANEL = ROOT.parent / "frontend" / "dist"
DATA = ROOT / ".local" / "data.json"
KEY = "local"
FAKE_AWS = {
    "AWS_ACCESS_KEY_ID": "fake",
    "AWS_SECRET_ACCESS_KEY": "fake",
    "AWS_DEFAULT_REGION": "eu-north-1",
    "TABLE_NAME": "job-radar",
    "ACCESS_KEY_SHA256": hashlib.sha256(KEY.encode()).hexdigest(),
}
lock = threading.Lock()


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
                batch.put_item(Item=item)


def save_data():
    items = [item for kind in (store.COMPANY, store.JOB, store.SETTINGS)
             for item in store.list_items(kind)]
    DATA.parent.mkdir(exist_ok=True)
    draft = DATA.with_suffix(".tmp")
    draft.write_text(json.dumps(items, default=int, ensure_ascii=False), "utf-8")
    draft.replace(DATA)


def print_email(message):
    print(f"\n--- Email (not sent): {message['subject']} ---\n{message['text']}\n---\n", flush=True)


def scan_regularly(stop):
    while not stop.wait(SCAN_EVERY):
        with lock:
            scanner.scan()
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
            self.call_api()
        else:
            super().do_GET()

    def call_api(self):
        # Other websites open in the same browser must not be able to use this server.
        origin = self.headers.get("Origin")
        if origin and urlsplit(origin).hostname not in ("localhost", "127.0.0.1"):
            self.send_error(403)
            return
        route_key, parameters = match_route(self.command, urlsplit(self.path).path)
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if route_key is None:
            self.send_error(404)
            return
        event = {
            "routeKey": route_key,
            "pathParameters": parameters,
            "headers": {"x-access-key": KEY},
            "body": body.decode("utf-8", "replace"),
            "isBase64Encoded": False,
        }
        with lock:
            response = api.handler(event, None)
            if self.command != "GET":
                save_data()
        payload = response["body"].encode("utf-8")
        self.send_response(response["statusCode"])
        for name, value in response["headers"].items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    do_POST = do_PUT = do_DELETE = call_api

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

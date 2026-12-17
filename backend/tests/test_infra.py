import re
from pathlib import Path

import api
from local_users import MIN_PASSWORD

INFRA = Path(__file__).parents[2] / "infra"
MAIN = (INFRA / "main.tf").read_text("utf-8")


def test_api_gateway_has_the_same_routes_as_the_code():
    listed = re.search(r"routes = \[(.*?)\]", MAIN, re.DOTALL)[1]
    assert set(re.findall(r'"([^"]+)"', listed)) == set(api.ROUTES)


def test_every_route_checks_the_token():
    [route] = re.findall(r'resource "aws_apigatewayv2_route".*?\n}', MAIN, re.DOTALL)
    assert re.search(r'authorization_type\s+= "JWT"', route)


def test_local_password_rule_is_the_same_as_in_cognito():
    policy = (INFRA / "users.tf").read_text("utf-8")
    assert int(re.search(r"minimum_length\s+= (\d+)", policy)[1]) == MIN_PASSWORD


def test_lambda_gets_every_setting_the_code_reads():
    code = "".join(path.read_text("utf-8") for path in Path(api.__file__).parent.glob("*.py"))
    variables = re.search(r"variables = \{(.*?)\n    \}", MAIN, re.DOTALL)[1]
    assert set(re.findall(r'os\.environ\["(\w+)"\]', code)) == set(
        re.findall(r"^\s+(\w+)\s+=", variables, re.MULTILINE)
    )

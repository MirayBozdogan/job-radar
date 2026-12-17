import re
from pathlib import Path

import api

MAIN = (Path(__file__).parents[2] / "infra" / "main.tf").read_text("utf-8")


def test_api_gateway_has_the_same_routes_as_the_code():
    listed = re.search(r"routes = \[(.*?)\]", MAIN, re.DOTALL)[1]
    assert set(re.findall(r'"([^"]+)"', listed)) == set(api.ROUTES)


def test_lambda_gets_every_setting_the_code_reads():
    code = "".join(path.read_text("utf-8") for path in Path(api.__file__).parent.glob("*.py"))
    variables = re.search(r"variables = \{(.*?)\n    \}", MAIN, re.DOTALL)[1]
    assert set(re.findall(r'os\.environ\["(\w+)"\]', code)) == set(
        re.findall(r"^\s+(\w+)\s+=", variables, re.MULTILINE)
    )

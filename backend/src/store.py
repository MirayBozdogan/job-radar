"""One DynamoDB table holds everything. `kind` says what an item is."""

import os
from functools import cache

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from matching import DEFAULT_FILTERS

COMPANY, JOB, SETTINGS = "COMPANY", "JOB", "SETTINGS"


@cache
def table():
    return boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def list_items(kind):
    items, page = [], {}
    while True:
        result = table().query(KeyConditionExpression=Key("kind").eq(kind), **page)
        items += result["Items"]
        if "LastEvaluatedKey" not in result:
            return items
        page = {"ExclusiveStartKey": result["LastEvaluatedKey"]}


def succeeded(operation, **arguments):
    """Run a conditional write. Returns False when the condition is not met."""
    try:
        operation(**arguments)
    except ClientError as error:
        if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return False
        raise
    return True


def add(kind, item):
    """Add an item unless it already exists."""
    return succeeded(
        table().put_item,
        Item={"kind": kind, **item},
        ConditionExpression="attribute_not_exists(id)",
    )


def update(kind, item_id, **changes):
    """Change an existing item. A value of None removes the attribute."""
    kept = [name for name, value in changes.items() if value is not None]
    removed = [name for name, value in changes.items() if value is None]
    expression = ""
    if kept:
        expression += "SET " + ", ".join(f"#{name} = :{name}" for name in kept)
    if removed:
        expression += " REMOVE " + ", ".join(f"#{name}" for name in removed)
    arguments = {
        "Key": {"kind": kind, "id": item_id},
        "UpdateExpression": expression.strip(),
        "ConditionExpression": "attribute_exists(id)",
        "ExpressionAttributeNames": {f"#{name}": name for name in changes},
    }
    if kept:
        arguments["ExpressionAttributeValues"] = {f":{name}": changes[name] for name in kept}
    return succeeded(table().update_item, **arguments)


def add_many(kind, items):
    with table().batch_writer() as batch:
        for item in items:
            batch.put_item(Item={"kind": kind, **item})


def delete_many(kind, ids):
    with table().batch_writer() as batch:
        for item_id in ids:
            batch.delete_item(Key={"kind": kind, "id": item_id})


def get_filters():
    item = table().get_item(Key={"kind": SETTINGS, "id": "filters"}).get("Item", {})
    return {name: item.get(name, default) for name, default in DEFAULT_FILTERS.items()}


def save_filters(filters):
    table().put_item(Item={"kind": SETTINGS, "id": "filters", **filters})

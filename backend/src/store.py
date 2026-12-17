"""One DynamoDB table holds everything. `kind` says what an item is.

kind                id          item
COMPANY             company id  a company somebody follows, shared by all users
JOB#<company id>    job id      a job of that company, shared by all users
USER                user id     email, settings, filters and followed companies of a user
MARK#<user id>      job id      a job the user saved, applied to or dismissed
"""

import os
from functools import cache

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

COMPANY, USER = "COMPANY", "USER"


def jobs_of(company_id):
    return f"JOB#{company_id}"


def marks_of(user_id):
    return f"MARK#{user_id}"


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


def get(kind, item_id):
    return table().get_item(Key={"kind": kind, "id": item_id}).get("Item")


def put(kind, item):
    table().put_item(Item={"kind": kind, **item})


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


def follow(user_id, company_id):
    change_followed("ADD", user_id, company_id)


def unfollow(user_id, company_id):
    change_followed("DELETE", user_id, company_id)


def change_followed(action, user_id, company_id):
    # A DynamoDB set changes in one step, so two open tabs cannot undo each other.
    table().update_item(
        Key={"kind": USER, "id": user_id},
        UpdateExpression=f"{action} companies :company",
        ConditionExpression="attribute_exists(id)",
        ExpressionAttributeValues={":company": {company_id}},
    )

"""Convert DynamoDB Stream records into OpenSearch operations."""

import hashlib

from boto3.dynamodb.types import TypeDeserializer

deserializer = TypeDeserializer()


def map_record(record):
    event_name = record.get("eventName")

    if event_name not in ("INSERT", "MODIFY", "REMOVE"):
        return None

    image_name = (
        "OldImage" if event_name == "REMOVE" else "NewImage"
    )
    image = record["dynamodb"][image_name]

    item = {
        key: deserializer.deserialize(value)
        for key, value in image.items()
    }

    recipient = item["recipient"].strip().lower()
    message_id = item["message_id"]

    # Include recipient to prevent ID collisions across mailboxes.
    document_id = hashlib.sha256(
        f"{recipient}\0{message_id}".encode("utf-8")
    ).hexdigest()

    if event_name == "REMOVE":
        return {
            "operation": "delete",
            "document_id": document_id,
        }

    document = {
        "recipient": recipient,
        "message_id": message_id,
        "sender": item["sender"],
        "subject": item["subject"],
        "body": item.get("body", ""),
        "folder": item.get("folder", "INBOX"),
        "event_time": item["event_time"],
    }

    return {
        "operation": "index",
        "document_id": document_id,
        "document": document,
        "body_s3_key": item.get("body_s3_key"),
    }

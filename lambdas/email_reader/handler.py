"""Read-only HTTP API for email mailboxes."""

import json
import logging
import os
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

from mailbox_queries import get_message, list_messages
from mailbox_auth import mailbox_access_allowed


logger = logging.getLogger(__name__)

mailbox_table = boto3.resource("dynamodb").Table(
    os.environ["EMAIL_MAILBOX_TABLE"]
)

def load_body_from_s3(key):
    bucket = os.getenv("EMAIL_BODY_BUCKET")

    if not bucket:
        raise RuntimeError("Email body storage is not configured")

    result = boto3.client("s3").get_object(
        Bucket=bucket,
        Key=key,
    )

    return result["Body"].read().decode("utf-8")


def json_default(value):
    if isinstance(value, Decimal):
        if value == value.to_integral_value():
            return int(value)
        return float(value)

    raise TypeError(
        f"Object of type {type(value).__name__} is not JSON serializable"
    )


def response(status, payload):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Cache-Control": "no-store",
        },
        "body": json.dumps(payload, default=json_default),
    }


def lambda_handler(event, context):
    if event.get("httpMethod") != "GET":
        return response(405, {"error": "Method not allowed"})

    params = event.get("pathParameters") or {}
    query = event.get("queryStringParameters") or {}

    recipient = params.get("recipient")
    message_id = params.get("message_id")

    if not recipient:
        return response(400, {"error": "Recipient required"})

    # Protect inbox, search, and individual message viewing.
    if not mailbox_access_allowed(event, recipient):
        return response(403, {"error": "Mailbox access denied"})

    try:
        # Open a single message.
        if message_id:
            message = get_message(
                mailbox_table,
                recipient,
                message_id,
            )

            if message is None:
                return response(404, {"error": "Message not found"})

            if message.get("body_s3_key"):
                message = dict(message)
                message["body"] = load_body_from_s3(
                    message["body_s3_key"]
                )

            return response(200, {"message": message})

        # List inbox, folder, or keyword/date search.
        folder = query.get("folder") or "INBOX"
        keyword = query.get("q") or query.get("keyword")

        # Week 9: optional ranked search; DynamoDB remains the default.
        if query.get("backend") == "opensearch":
            if os.getenv("ENABLE_OPENSEARCH_SEARCH") != "true":
                return response(404, {"error": "Search not enabled"})

            if query.get("start") or query.get("end"):
                raise ValueError(
                    "Date filters are not supported in ranked search yet"
                )

            from opensearch_queries import build_search_query
            from opensearch_client import search_emails

            search_query = build_search_query(
                recipient,
                keyword,
                folder=folder,
                limit=int(query.get("limit") or 25),
            )

            result = search_emails(search_query)

            if result.get("timed_out") or result["_shards"]["failed"]:
                raise RuntimeError("OpenSearch query incomplete")

            messages = [
                {
                    **hit["_source"],
                    "relevance_score": hit["_score"],
                }
                for hit in result["hits"]["hits"]
            ]

            return response(200, {
                "recipient": recipient.strip().lower(),
                "backend": "opensearch",
                "returned_count": len(messages),
                "messages": messages,
            })

        start = query.get("start")
        end = query.get("end")
        limit = int(query.get("limit") or 1000)

        descending = (
            (query.get("order") or "desc").lower() != "asc"
        )

        messages = list_messages(
            mailbox_table,
            recipient=recipient,
            folder=folder,
            keyword=keyword,
            start=start,
            end=end,
            limit=limit,
            descending=descending,
            body_loader=load_body_from_s3,
        )

        return response(200, {
            "recipient": recipient.strip().lower(),
            "folder": folder,
            "returned_count": len(messages),
            "messages": messages,
        })

    except (ValueError, TypeError) as exc:
        return response(400, {"error": str(exc)})

    except (ClientError, RuntimeError):
        logger.exception("Mailbox storage operation failed")
        return response(
            503,
            {"error": "Mailbox temporarily unavailable"},
        )

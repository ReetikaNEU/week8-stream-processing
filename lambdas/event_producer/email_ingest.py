import boto3
import hashlib
import os
from datetime import datetime, timezone
import json
from botocore.exceptions import ClientError
from email_validation import validate_email
from email_quarantine import quarantine_email


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def handle_email(event, kinesis_client, stream_name,
                 quarantine_table=None):
    raw_body = event.get("body") or "{}"

    def reject(reasons, message):
        if quarantine_table is not None:
            try:
                quarantine_email(
                    raw_body, reasons, quarantine_table
                )
            except ClientError:
                return response(503, {
                    "error": "Quarantine storage failed"
                })

        return response(400, {
            "error": message,
            "details": reasons,
        })

    try:
        body = json.loads(raw_body)
    except (ValueError, TypeError):
        return reject(["Invalid JSON"], "Invalid JSON")

    actual_now = datetime.now(timezone.utc)

    headers = {
        str(key).lower(): value
        for key, value in (event.get("headers") or {}).items()
    }

    received_value = headers.get("x-received-at")
    simulated_now = actual_now

    if received_value is not None:
        try:
            simulated_now = datetime.fromisoformat(
                received_value.replace("Z", "+00:00")
            )

            if (
                simulated_now.tzinfo is None
                or simulated_now.utcoffset() is None
            ):
                raise ValueError("Timezone required")

            simulated_now = simulated_now.astimezone(timezone.utc)

        except (ValueError, AttributeError):
            return reject(
                ["Invalid X-Received-At"],
                "Email validation failed"
            )

    email, errors = validate_email(body, now=simulated_now)

    if errors:
        return reject(errors, "Email validation failed")

    email["ingested_at"] = actual_now.isoformat()
    email["replay_received_at"] = simulated_now.isoformat()

    if len(email["recipient"].encode("utf-8")) > 256:
        return response(400, {
            "error": "Recipient exceeds partition-key limit"
        })

    body_bytes = email.get("body", "").encode("utf-8")

    if len(body_bytes) > 300_000:
        bucket = os.getenv("EMAIL_BODY_BUCKET")

        if not bucket:
            return response(503, {
                "error": "Email body storage is not configured"
            })

        body_hash = hashlib.sha256(body_bytes).hexdigest()
        body_key = f"email-bodies/{body_hash}"

        try:
            boto3.client("s3").put_object(
                Bucket=bucket,
                Key=body_key,
                Body=body_bytes,
                ContentType="text/plain; charset=utf-8",
            )
        except ClientError:
            return response(503, {
                "error": "Failed to store oversized email body"
            })

        email["body"] = ""
        email["body_s3_key"] = body_key

    record = {
        "record_type": "email",
        "message_id": email["message_id"],
        "sender": email["sender"],
        "recipient": email["recipient"],
        "subject": email["subject"],
        "body": email.get("body", ""),
        "date": email["date"],
        "event_time": email["event_time"],
        "replay_received_at": email["replay_received_at"],
        "ingested_at": email["ingested_at"],
    }

    if email.get("body_s3_key"):
        record["body_s3_key"] = email["body_s3_key"]

    try:
        kinesis_client.put_record(
            StreamName=stream_name,
            PartitionKey=email["recipient"],
            Data=json.dumps(record).encode("utf-8"),
        )
    except ClientError:
        return response(500, {
            "error": "Email ingestion failed"
        })

    return response(202, {
        "message_id": email["message_id"],
        "status": "accepted",
    })

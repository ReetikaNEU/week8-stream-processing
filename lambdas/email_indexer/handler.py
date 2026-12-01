"""Synchronize DynamoDB mailbox changes with OpenSearch."""

import os

import boto3

from record_mapper import map_record
from opensearch_writer import index_email, delete_email


def lambda_handler(event, context):
    processed = 0
    skipped = 0

    for record in event.get("Records", []):
        operation = map_record(record)

        if operation is None:
            skipped += 1
            continue

        document_id = operation["document_id"]

        if operation["operation"] == "delete":
            delete_email(document_id)

        else:
            document = operation["document"]

            # Large bodies are stored in S3 by the Week 8 producer.
            if operation.get("body_s3_key"):
                bucket = os.environ["EMAIL_BODY_BUCKET"]
                s3_object = boto3.client("s3").get_object(
                    Bucket=bucket,
                    Key=operation["body_s3_key"],
                )
                document["body"] = (
                    s3_object["Body"].read().decode("utf-8")
                )

            index_email(document_id, document)

        processed += 1

    return {
        "processed": processed,
        "skipped": skipped,
    }

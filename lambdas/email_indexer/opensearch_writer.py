"""Write and delete indexed emails using AWS SigV4."""

import json
import os
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest


def signed_request(method, document_id, document=None):
    endpoint = os.environ["OPENSEARCH_URL"].rstrip("/")
    index = os.environ.get(
        "OPENSEARCH_EMAIL_INDEX", "week9-mailbox-emails"
    )

    if not endpoint.startswith("https://"):
        raise ValueError("HTTPS is required")

    url = f"{endpoint}/{index}/_doc/{document_id}"
    body = (
        json.dumps(document).encode("utf-8")
        if document is not None else None
    )

    session = boto3.Session()
    credentials = session.get_credentials()

    if credentials is None:
        raise RuntimeError("AWS credentials unavailable")

    region = session.region_name or os.environ.get(
        "AWS_REGION", "us-east-1"
    )

    signed = AWSRequest(
        method=method,
        url=url,
        data=body,
        headers={"Content-Type": "application/json"},
    )

    SigV4Auth(
        credentials.get_frozen_credentials(),
        "es",
        region,
    ).add_auth(signed)

    request = Request(
        url,
        data=body,
        headers=dict(signed.headers.items()),
        method=method,
    )

    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read())
    except HTTPError as error:
        if method == "DELETE" and error.code == 404:
            return {"result": "not_found"}
        raise


def index_email(document_id, document):
    return signed_request("PUT", document_id, document)


def delete_email(document_id):
    return signed_request("DELETE", document_id)

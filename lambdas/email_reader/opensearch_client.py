"""Signed AWS OpenSearch requests for the email reader."""

import json
import os
from urllib.request import Request, urlopen

import boto3
from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest


def search_emails(query):
    endpoint = os.environ["OPENSEARCH_URL"].rstrip("/")
    index = os.environ.get(
        "OPENSEARCH_EMAIL_INDEX",
        "week9-mailbox-emails",
    )

    if not endpoint.startswith("https://"):
        raise ValueError("OpenSearch endpoint must use HTTPS")

    url = f"{endpoint}/{index}/_search"
    body = json.dumps(query).encode("utf-8")

    session = boto3.Session()
    credentials = session.get_credentials()

    if credentials is None:
        raise RuntimeError("AWS credentials unavailable")

    region = session.region_name or os.environ.get(
        "AWS_REGION", "us-east-1"
    )

    signed_request = AWSRequest(
        method="POST",
        url=url,
        data=body,
        headers={"Content-Type": "application/json"},
    )

    SigV4Auth(
        credentials.get_frozen_credentials(),
        "es",
        region,
    ).add_auth(signed_request)

    request = Request(
        url,
        data=body,
        headers=dict(signed_request.headers.items()),
        method="POST",
    )

    with urlopen(request, timeout=10) as response:
        return json.loads(response.read())

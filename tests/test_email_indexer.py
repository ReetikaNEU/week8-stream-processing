"""Regression tests for the Week 9 email indexer."""

import importlib.util
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from boto3.dynamodb.types import TypeSerializer


INDEXER_DIR = (
    Path(__file__).resolve().parents[1]
    / "lambdas" / "email_indexer"
)
sys.path.insert(0, str(INDEXER_DIR))

spec = importlib.util.spec_from_file_location(
    "week9_indexer_handler",
    INDEXER_DIR / "handler.py",
)
indexer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(indexer)


class EmailIndexerTests(unittest.TestCase):

    def test_opensearch_failure_propagates(self):
        item = {
            "recipient": "user-001@example.test",
            "message_id": "test-failure-001",
            "sender": "billing@example.test",
            "subject": "Invoice",
            "body": "Payment due",
            "folder": "INBOX",
            "event_time": "2026-12-01T19:00:00Z",
        }

        serializer = TypeSerializer()
        image = {
            key: serializer.serialize(value)
            for key, value in item.items()
        }

        event = {
            "Records": [{
                "eventName": "INSERT",
                "dynamodb": {"NewImage": image},
            }]
        }

        with patch.object(
            indexer,
            "index_email",
            side_effect=RuntimeError("OpenSearch unavailable"),
        ) as writer:
            with self.assertRaisesRegex(
                RuntimeError, "OpenSearch unavailable"
            ):
                indexer.lambda_handler(event, None)

            writer.assert_called_once()


if __name__ == "__main__":
    unittest.main()

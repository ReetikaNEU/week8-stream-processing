"""Security regression tests for the email reader."""

import unittest
from unittest.mock import patch

from test_email_reader_api import reader


class EmailReaderSecurityTests(unittest.TestCase):

    def make_event(self, recipient="bob@example.com",
                   claims=None, message_id=None):
        params = {"recipient": recipient}
        if message_id:
            params["message_id"] = message_id

        event = {
            "httpMethod": "GET",
            "pathParameters": params,
            "queryStringParameters": {},
        }

        if claims is not None:
            event["requestContext"] = {
                "authorizer": {"claims": claims}
            }

        return event

    def test_missing_identity_denied(self):
        with patch.object(reader, "list_messages") as db:
            result = reader.lambda_handler(
                self.make_event(), None
            )
            self.assertEqual(result["statusCode"], 403)
            db.assert_not_called()

    def test_other_user_denied(self):
        claims = {
            "email": "attacker@example.com",
            "email_verified": True,
        }
        with patch.object(reader, "get_message") as db:
            result = reader.lambda_handler(
                self.make_event(
                    claims=claims, message_id="email-001"
                ),
                None,
            )
            self.assertEqual(result["statusCode"], 403)
            db.assert_not_called()

    def test_unverified_user_denied(self):
        claims = {
            "email": "bob@example.com",
            "email_verified": False,
        }
        result = reader.lambda_handler(
            self.make_event(claims=claims), None
        )
        self.assertEqual(result["statusCode"], 403)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Cover the request identifier that the pi policy broker returns.

The pi extension sends one identifier with each request. The broker returns
it with the decision. The extension can then match an answer to its request.
"""
import json
import unittest

try:
    from tests.test_pi_broker_hardening import BrokerFixture
except ImportError:
    from test_pi_broker_hardening import BrokerFixture

IDENTIFIER = "0b6f4c1e-5c0e-4d43-9f0a-3f1f0f8c8a11"
LONGEST_IDENTIFIER = "x" * 128


class RequestIdentifierTest(BrokerFixture):
    """The broker returns a valid identifier and refuses a malformed one."""

    def setUp(self):
        super().setUp()
        self.run_broker("pin")

    def decide(self, **fields: object) -> dict:
        """Answer the ask request of the fixture with extra request fields."""
        return self.run_broker("decide", dict(self.ask_request, **fields))

    def read_records(self) -> list:
        """Return every audit record."""
        text = (self.state / "decisions.jsonl").read_text(encoding="utf-8")
        return [json.loads(line) for line in text.splitlines()]

    def test_answer_returns_identifier(self):
        for identifier in (IDENTIFIER, LONGEST_IDENTIFIER):
            with self.subTest(length=len(identifier)):
                answer = self.decide(requestId=identifier)
                self.assertEqual(answer["decision"], "ask")
                self.assertEqual(answer["requestId"], identifier)

    def test_session_answer_returns_identifier(self):
        answer = self.run_broker("decide", {"cwd": str(self.repository),
                                            "requestId": IDENTIFIER})
        self.assertEqual(answer["requestId"], IDENTIFIER)

    def test_answer_omits_absent_identifier(self):
        self.assertNotIn("requestId", self.decide())

    def test_identifier_keeps_request_digest(self):
        named = self.decide(requestId=IDENTIFIER)
        plain = self.decide()
        self.assertEqual(named["record"], plain["record"])
        self.assertEqual([record["request"] for record in self.read_records()],
                         [plain["record"], plain["record"]])

    def test_malformed_identifier_denies(self):
        malformed = ("", LONGEST_IDENTIFIER + "x", "line\nbreak", "\u00e9", 7, None, ["x"])
        for value in malformed:
            with self.subTest(value=value):
                answer = self.decide(requestId=value)
                self.assertEqual(answer["decision"], "deny")
                self.assertIn("request identifier", answer["reason"])
                self.assertNotIn("requestId", answer)
        self.assertEqual([record["decision"] for record in self.read_records()],
                         ["deny"] * len(malformed))


if __name__ == "__main__":
    unittest.main()

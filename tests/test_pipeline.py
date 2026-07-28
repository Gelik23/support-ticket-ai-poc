import json
import tempfile
import unittest
from pathlib import Path

from support_ai.models import Ticket
from support_ai.pipeline import TicketPipeline


class PipelineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.audit = Path(self.tempdir.name) / "decisions.jsonl"
        self.pipeline = TicketPipeline(self.audit)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_happy_path_is_auto_replied(self) -> None:
        result = self.pipeline.process(Ticket("t-1", "chat", "Забыл пароль и не могу войти в аккаунт", "u-1"))
        self.assertEqual(result.topic, "account_access")
        self.assertEqual(result.route, "auto_reply")
        self.assertTrue(result.auto_closed)
        self.assertIsNotNone(result.draft)
        self.assertLess(result.latency_ms, 500)

    def test_risky_payment_is_never_auto_closed_and_pii_is_redacted(self) -> None:
        result = self.pipeline.process(
            Ticket("t-2", "email", "Дважды списали с карты 4111 1111 1111 1111", "u-2")
        )
        self.assertEqual(result.risk, "high")
        self.assertEqual(result.route, "operator_review")
        self.assertFalse(result.auto_closed)
        self.assertIsNone(result.draft)
        event = json.loads(self.audit.read_text(encoding="utf-8"))
        self.assertNotIn("4111 1111 1111 1111", event["redacted_text"])
        self.assertNotEqual(event["user_ref"], "u-2")

    def test_unknown_topic_goes_to_manual_triage(self) -> None:
        result = self.pipeline.process(Ticket("t-3", "web", "Хочу кое-что уточнить", "u-3"))
        self.assertEqual(result.route, "manual_triage")
        self.assertFalse(result.auto_closed)

    def test_llm_outage_uses_approved_content(self) -> None:
        result = self.pipeline.process(
            Ticket("t-4", "app", "Забыл пароль и не могу войти", "u-4"), llm_available=False
        )
        self.assertEqual(result.route, "auto_reply")
        self.assertIn("Никогда не просите", result.draft or "")

    def test_empty_ticket_id_rejected_by_caller_contract(self) -> None:
        ticket = Ticket("", "chat", "Забыл пароль", "u-5")
        with self.assertRaises(ValueError):
            self.pipeline.process(ticket)


if __name__ == "__main__":
    unittest.main()

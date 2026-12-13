
import unittest
from unittest.mock import patch

from core.pipeline import process_request


class TestExecutionAudit(unittest.TestCase):

    def setUp(self):
        self.valid_intent = {
            "intent": "low_stock_products",
            "operation": "read",
            "target": "products",
            "threshold": 10,
            "customer_name": None,
            "time_period": None,
            "needs_clarification": False,
            "clarification_question": None,
            "reason": "User requested low stock products.",
            "blocked": False,
            "validation_failed": False,
        }

        self.query_result = {
            "columns": ["name", "stock"],
            "rows": [
                ("Shirt", 3),
                ("Jacket", 5),
            ],
        }

    @patch("core.pipeline.log_event")
    @patch("core.pipeline.explain")
    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    def test_successful_execution_is_logged(
        self, mock_ai, mock_query, mock_explain, mock_log
    ):
        mock_ai.return_value = self.valid_intent
        mock_query.return_value = self.query_result
        mock_explain.return_value = "Two products are low in stock."

        result = process_request("Show me low stock products")

        self.assertEqual(result["status"], "allow")
        mock_query.assert_called_once()

        events = [
            call.args[0]
            for call in mock_log.call_args_list
        ]

        execution_events = [
            event for event in events
            if event.get("event_type") == "query_execution"
        ]

        self.assertEqual(len(execution_events), 1)

        event = execution_events[0]

        self.assertEqual(event["execution_status"], "success")
        self.assertEqual(event["query_id"], "low_stock_products")
        self.assertEqual(event["rows_returned"], 2)
        self.assertIn("duration_ms", event)
        self.assertTrue(event["request_id"])

    @patch("core.pipeline.log_event")
    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    def test_failed_execution_is_logged(
        self, mock_ai, mock_query, mock_log
    ):
        mock_ai.return_value = self.valid_intent
        mock_query.side_effect = RuntimeError("Database unavailable")

        result = process_request("Show me low stock products")

        self.assertEqual(result["status"], "error")

        events = [
            call.args[0]
            for call in mock_log.call_args_list
        ]

        execution_events = [
            event for event in events
            if event.get("event_type") == "query_execution"
        ]

        self.assertEqual(len(execution_events), 1)

        event = execution_events[0]

        self.assertEqual(event["execution_status"], "failed")
        self.assertEqual(event["error_type"], "RuntimeError")
        self.assertTrue(event["request_id"])

    @patch("core.pipeline.explain")
    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    def test_security_and_execution_share_request_id(
        self, mock_ai, mock_query, mock_explain
    ):
        events = []

        mock_ai.return_value = self.valid_intent
        mock_query.return_value = self.query_result
        mock_explain.return_value = "Two products found."

        with patch(
            "agents.security_agent.log_event",
            side_effect=events.append
        ), patch(
            "core.pipeline.log_event",
            side_effect=events.append
        ):
            process_request("Show me low stock products")

        security_events = [
            event for event in events
            if event.get("event_type") == "security_decision"
        ]

        execution_events = [
            event for event in events
            if event.get("event_type") == "query_execution"
        ]

        self.assertEqual(len(security_events), 1)
        self.assertEqual(len(execution_events), 1)

        self.assertEqual(
            security_events[0]["request_id"],
            execution_events[0]["request_id"]
        )

    @patch("core.pipeline.log_event")
    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    def test_blocked_request_has_no_execution_event(
        self, mock_ai, mock_query, mock_log
    ):
        result = process_request("Delete all customer records")

        self.assertEqual(result["status"], "block")

        mock_ai.assert_not_called()
        mock_query.assert_not_called()

        events = [
            call.args[0]
            for call in mock_log.call_args_list
        ]

        execution_events = [
            event for event in events
            if event.get("event_type") == "query_execution"
        ]

        self.assertEqual(len(execution_events), 0)

    @patch("core.pipeline.explain")
    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    def test_audit_failure_does_not_crash_pipeline(
        self, mock_ai, mock_query, mock_explain
    ):
        mock_ai.return_value = self.valid_intent
        mock_query.return_value = self.query_result
        mock_explain.return_value = "Two products found."

        with patch(
            "builtins.open",
            side_effect=OSError("Disk unavailable")
        ):
            result = process_request(
                "Show me low stock products"
            )

        self.assertEqual(result["status"], "allow")
        mock_query.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)

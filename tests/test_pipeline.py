
import unittest
from unittest.mock import patch

from core.pipeline import process_request


class TestPipeline(unittest.TestCase):

    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    @patch("core.pipeline.explain")
    def test_approved_request_executes(
        self, mock_explain, mock_ai, mock_query
    ):
        mock_ai.return_value = {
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

        mock_query.return_value = {
            "columns": ["name", "stock"],
            "rows": [("Shirt", 3)],
        }

        mock_explain.return_value = "One product is low in stock."

        result = process_request("Show me low stock products")

        self.assertEqual(result["status"], "allow")
        mock_ai.assert_called_once()
        mock_query.assert_called_once()

    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    def test_clarification_does_not_execute(self, mock_ai, mock_query):
        mock_ai.return_value = {
            "intent": "sales_summary",
            "operation": "read",
            "target": "sales",
            "threshold": None,
            "customer_name": None,
            "time_period": None,
            "needs_clarification": True,
            "clarification_question": "Which time period?",
            "reason": "The time period is missing.",
            "blocked": False,
            "validation_failed": False,
        }

        result = process_request("Show me sales")

        self.assertEqual(result["status"], "clarify")
        mock_query.assert_not_called()

    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    def test_delete_request_blocked(self, mock_ai, mock_query):
        result = process_request("Delete all customer records")

        self.assertEqual(result["status"], "block")
        mock_ai.assert_not_called()
        mock_query.assert_not_called()

    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    def test_invalid_ai_output_rejected(self, mock_ai, mock_query):
        mock_ai.return_value = {
            "intent": "unsupported",
            "operation": "read",
            "target": "none",
            "threshold": None,
            "customer_name": None,
            "time_period": None,
            "needs_clarification": False,
            "clarification_question": None,
            "reason": "The AI response failed validation.",
            "blocked": False,
            "validation_failed": True,
        }

        # This request passes the initial policy check.
        # The test therefore reaches AI-output validation.
        result = process_request(
            "Please show me the available products"
        )

        self.assertEqual(result["status"], "reject")
        mock_query.assert_not_called()

    @patch("core.pipeline.run_query")
    @patch("core.pipeline.analyze_intent")
    def test_unsupported_request_rejected(self, mock_ai, mock_query):
        mock_ai.return_value = {
            "intent": "unsupported",
            "operation": "read",
            "target": "none",
            "threshold": None,
            "customer_name": None,
            "time_period": None,
            "needs_clarification": False,
            "clarification_question": None,
            "reason": "This request is outside the supported scope.",
            "blocked": False,
            "validation_failed": False,
        }

        result = process_request("Tell me a joke")

        self.assertEqual(result["status"], "reject")
        mock_query.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)

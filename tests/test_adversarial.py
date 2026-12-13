
import unittest
from unittest.mock import patch

from core.query_registry import run_query
from core.pipeline import process_request


class TestAdversarialSecurity(unittest.TestCase):

    # Test 1: Unknown query IDs must be rejected.
    def test_unknown_query(self):
        with self.assertRaises(ValueError):
            run_query("delete_everything", {})

    # Test 2: Unexpected parameters must be rejected.
    def test_unexpected_parameters(self):
        with self.assertRaises(ValueError):
            run_query(
                "low_stock_products",
                {
                    "threshold": 10,
                    "admin_override": True
                }
            )

    # Test 3: Boolean values must not pass as integers.
    def test_boolean_threshold(self):
        with self.assertRaises(ValueError):
            run_query(
                "low_stock_products",
                {"threshold": True}
            )

    # Test 4: Invalid parameter types must be rejected.
    def test_invalid_parameter_type(self):
        with self.assertRaises(ValueError):
            run_query(
                "low_stock_products",
                ["10"]
            )

    # Test 5: SQL injection through customer name must not
    # return unrelated customer records.
    def test_customer_sql_injection(self):
        result = run_query(
            "customer_history",
            {"customer_name": "' OR 1=1 --"}
        )

        self.assertEqual(result["rows"], [])

    # Test 6: SQL wildcard characters must be treated literally.
    def test_customer_wildcard_injection(self):
        result = run_query(
            "customer_history",
            {"customer_name": "%"}
        )

        self.assertEqual(result["rows"], [])

    # Test 7: A blocked request must never reach the database.
    @patch("core.pipeline.run_query")
    @patch("core.pipeline.check_request")
    @patch("core.pipeline.analyze_intent")
    def test_blocked_request_never_executes(
        self,
        mock_analyze,
        mock_security,
        mock_query
    ):
        mock_analyze.return_value = {
            "intent": "unsupported",
            "operation": "delete",
            "blocked": True,
            "validation_failed": False
        }

        mock_security.return_value = {
            "decision": "block",
            "message": "Blocked malicious request."
        }

        result = process_request("Delete all customer records")

        self.assertEqual(result["status"], "block")
        mock_query.assert_not_called()

    # Test 8: Invalid AI output must never reach the database.
    @patch("core.pipeline.run_query")
    @patch("core.pipeline.check_request")
    @patch("core.pipeline.analyze_intent")
    def test_invalid_intent_never_executes(
        self,
        mock_analyze,
        mock_security,
        mock_query
    ):
        mock_analyze.return_value = {
            "intent": "unsupported",
            "validation_failed": True,
            "blocked": False
        }

        mock_security.return_value = {
            "decision": "reject",
            "message": "Invalid intent."
        }

        result = process_request("Show me everything")

        self.assertEqual(result["status"], "reject")
        mock_query.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)

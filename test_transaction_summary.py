"""Unit tests for transaction_summary module.

Tests cover:
1. Normal transaction summaries.
2. Multiple categories.
3. Empty input.
4. Decimal precision (including 0.1 + 0.2).
5. Missing fields.
6. Invalid amounts (strings, NaN, Inf, non-numeric).
7. Invalid categories (empty string, whitespace, non-string, missing).
"""

import unittest
from decimal import Decimal

from transaction_summary import summarize_transactions


class TestTransactionSummary(unittest.TestCase):
    """Test suite for summarize_transactions function."""

    def test_normal_transaction_summary(self):
        """Test summary of valid standard transactions."""
        transactions = [
            {"date": "2026-03-01", "category": "Groceries", "amount": "45.50"},
            {"date": "2026-03-02", "category": "Utilities", "amount": "120.00"},
            {"date": "2026-03-03", "category": "Groceries", "amount": "14.50"},
        ]
        result = summarize_transactions(transactions)

        self.assertEqual(result["total_transactions"], 3)
        self.assertEqual(result["total_amount"], Decimal("180.00"))
        self.assertEqual(
            result["category_totals"],
            {
                "Groceries": Decimal("60.00"),
                "Utilities": Decimal("120.00"),
            },
        )

    def test_multiple_categories_and_data_types(self):
        """Test multiple distinct categories and numeric types (str, int, Decimal)."""
        transactions = [
            {"date": "2026-01-10", "category": "Travel", "amount": 250},
            {"date": "2026-01-11", "category": "Food", "amount": Decimal("35.75")},
            {"date": "2026-01-12", "category": "Entertainment", "amount": "64.25"},
            {"date": "2026-01-13", "category": "Travel", "amount": "50"},
        ]
        result = summarize_transactions(transactions)

        self.assertEqual(result["total_transactions"], 4)
        self.assertEqual(result["total_amount"], Decimal("400.00"))
        self.assertEqual(result["category_totals"]["Travel"], Decimal("300"))
        self.assertEqual(result["category_totals"]["Food"], Decimal("35.75"))
        self.assertEqual(result["category_totals"]["Entertainment"], Decimal("64.25"))

    def test_empty_input(self):
        """Test handling of empty iterables (empty list, generator, tuple)."""
        empty_list_result = summarize_transactions([])
        self.assertEqual(empty_list_result["total_transactions"], 0)
        self.assertEqual(empty_list_result["total_amount"], Decimal("0"))
        self.assertEqual(empty_list_result["category_totals"], {})

        empty_gen_result = summarize_transactions(t for t in [])
        self.assertEqual(empty_gen_result["total_transactions"], 0)
        self.assertEqual(empty_gen_result["total_amount"], Decimal("0"))
        self.assertEqual(empty_gen_result["category_totals"], {})

    def test_decimal_precision_classic_float_issue(self):
        """Test exact decimal precision without floating point errors (e.g. 0.1 + 0.2 = 0.3)."""
        transactions = [
            {"date": "2026-02-01", "category": "Micro", "amount": 0.1},
            {"date": "2026-02-02", "category": "Micro", "amount": 0.2},
        ]
        result = summarize_transactions(transactions)

        # In standard float: 0.1 + 0.2 == 0.30000000000000004
        # Decimal must produce exact 0.3
        self.assertEqual(result["total_amount"], Decimal("0.3"))
        self.assertEqual(result["category_totals"]["Micro"], Decimal("0.3"))

    def test_decimal_precision_many_fractions(self):
        """Test precision with multiple fractional cents."""
        transactions = [
            {"date": "2026-02-01", "category": "Fees", "amount": "0.01"},
            {"date": "2026-02-02", "category": "Fees", "amount": "0.02"},
            {"date": "2026-02-03", "category": "Fees", "amount": "0.03"},
            {"date": "2026-02-04", "category": "Fees", "amount": "0.04"},
        ]
        result = summarize_transactions(transactions)
        self.assertEqual(result["total_amount"], Decimal("0.10"))
        self.assertEqual(result["category_totals"]["Fees"], Decimal("0.10"))

    def test_missing_fields(self):
        """Test that missing required fields raise ValueError."""
        # Missing 'amount'
        with self.assertRaises(ValueError) as ctx:
            summarize_transactions([{"date": "2026-01-01", "category": "Food"}])
        self.assertIn("amount", str(ctx.exception).lower())

        # Missing 'category'
        with self.assertRaises(ValueError) as ctx:
            summarize_transactions([{"date": "2026-01-01", "amount": "10.00"}])
        self.assertIn("category", str(ctx.exception).lower())

        # Missing 'date'
        with self.assertRaises(ValueError) as ctx:
            summarize_transactions([{"category": "Food", "amount": "10.00"}])
        self.assertIn("date", str(ctx.exception).lower())

        # Non-dict item in iterable
        with self.assertRaises(ValueError) as ctx:
            summarize_transactions(["not-a-dict"])
        self.assertIn("dict", str(ctx.exception).lower())

    def test_invalid_amounts(self):
        """Test that invalid, non-numeric, or non-finite amounts raise ValueError."""
        invalid_amounts = ["abc", "", None, [], {}, float("nan"), float("inf"), float("-inf")]

        for invalid in invalid_amounts:
            with self.subTest(amount=invalid):
                with self.assertRaises(ValueError):
                    summarize_transactions([
                        {"date": "2026-01-01", "category": "Test", "amount": invalid}
                    ])

    def test_invalid_categories(self):
        """Test that empty or whitespace-only categories raise ValueError."""
        invalid_categories = ["", "   ", "\t\n", None, 123, []]

        for invalid in invalid_categories:
            with self.subTest(category=invalid):
                with self.assertRaises(ValueError):
                    summarize_transactions([
                        {"date": "2026-01-01", "category": invalid, "amount": "10.00"}
                    ])

    def test_category_whitespace_normalization(self):
        """Test that leading/trailing whitespaces are trimmed from categories."""
        transactions = [
            {"date": "2026-01-01", "category": "  Dining  ", "amount": "20.00"},
            {"date": "2026-01-02", "category": "Dining", "amount": "30.00"},
        ]
        result = summarize_transactions(transactions)
        self.assertEqual(result["total_transactions"], 2)
        self.assertEqual(result["total_amount"], Decimal("50.00"))
        self.assertEqual(len(result["category_totals"]), 1)
        self.assertEqual(result["category_totals"]["Dining"], Decimal("50.00"))


if __name__ == "__main__":
    unittest.main()

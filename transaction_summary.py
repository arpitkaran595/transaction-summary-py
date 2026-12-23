"""Transaction Summary Module.

Provides financial transaction aggregation utilities with exact decimal precision,
robust input validation, and category-level summarization.
"""

from collections.abc import Iterable, Mapping
from decimal import Decimal, InvalidOperation
from typing import Any, TypedDict


class TransactionSummary(TypedDict):
    """Structured representation of transaction summary metrics."""

    total_transactions: int
    total_amount: Decimal
    category_totals: dict[str, Decimal]


def _parse_amount(raw_amount: Any) -> Decimal:
    """Parse and validate a raw numeric or string amount into a finite Decimal.

    Args:
        raw_amount: The raw amount value (str, int, float, or Decimal).

    Returns:
        Decimal: The exact decimal representation.

    Raises:
        ValueError: If raw_amount is missing, non-numeric, or non-finite (NaN/Inf).
    """
    if raw_amount is None:
        raise ValueError("Transaction amount cannot be None.")

    if isinstance(raw_amount, (dict, list, tuple, set)):
        raise ValueError(f"Invalid amount type '{type(raw_amount).__name__}': expected numeric or string value.")

    try:
        # For float values, convert to str first to preserve decimal representation
        if isinstance(raw_amount, float):
            parsed = Decimal(str(raw_amount))
        else:
            parsed = Decimal(raw_amount)
    except (InvalidOperation, TypeError, ValueError) as err:
        raise ValueError(f"Invalid transaction amount '{raw_amount}': unable to parse as a decimal number.") from err

    if not parsed.is_finite():
        raise ValueError(f"Transaction amount must be a finite number; received '{raw_amount}'.")

    return parsed


def summarize_transactions(transactions: Iterable[Mapping[str, Any]]) -> TransactionSummary:
    """Aggregate transaction records into a comprehensive summary.

    Validates that each transaction record contains required 'date', 'category',
    and 'amount' fields. Monetary arithmetic is computed strictly via Python's
    `decimal.Decimal` to avoid floating-point inaccuracies.

    Args:
        transactions: An iterable of transaction mapping objects (e.g. dicts).
            Each item must include:
                - 'date': Non-empty date descriptor.
                - 'category': Non-empty string category.
                - 'amount': Numeric or decimal string amount.

    Returns:
        TransactionSummary: A dictionary containing:
            - 'total_transactions' (int): Total count of valid transactions.
            - 'total_amount' (Decimal): Aggregate monetary sum across all transactions.
            - 'category_totals' (dict[str, Decimal]): Summed amounts per normalized category.

    Raises:
        ValueError: If any transaction record:
            - Is not a dictionary / mapping.
            - Is missing 'date', 'category', or 'amount'.
            - Has an empty or whitespace-only category.
            - Has an unparseable or non-finite amount.

    Example:
        >>> data = [
        ...     {"date": "2026-03-01", "category": "Groceries", "amount": "45.50"},
        ...     {"date": "2026-03-02", "category": "Utilities", "amount": 120.00},
        ... ]
        >>> summary = summarize_transactions(data)
        >>> summary["total_transactions"]
        2
        >>> summary["total_amount"]
        Decimal('165.50')
    """
    total_count = 0
    total_amount = Decimal("0")
    category_totals: dict[str, Decimal] = {}

    for index, tx in enumerate(transactions):
        if not isinstance(tx, Mapping):
            raise ValueError(f"Transaction at index {index} is not a dictionary / mapping: received {type(tx).__name__}.")

        # 1. Validate required fields presence
        for required_field in ("date", "category", "amount"):
            if required_field not in tx:
                raise ValueError(
                    f"Transaction at index {index} is missing required field: '{required_field}'."
                )

        # 2. Validate date field
        date_val = tx["date"]
        if date_val is None or (isinstance(date_val, str) and not date_val.strip()):
            raise ValueError(f"Transaction at index {index} contains an empty 'date' value.")

        # 3. Validate and normalize category field
        category_val = tx["category"]
        if not isinstance(category_val, str):
            raise ValueError(
                f"Transaction at index {index} category must be a string; received {type(category_val).__name__}."
            )
        normalized_category = category_val.strip()
        if not normalized_category:
            raise ValueError(
                f"Transaction at index {index} contains an empty or whitespace-only category: '{category_val}'."
            )

        # 4. Parse and validate amount
        amount = _parse_amount(tx["amount"])

        # 5. Accumulate totals
        total_count += 1
        total_amount += amount
        category_totals[normalized_category] = (
            category_totals.get(normalized_category, Decimal("0")) + amount
        )

    return TransactionSummary(
        total_transactions=total_count,
        total_amount=total_amount,
        category_totals=category_totals,
    )

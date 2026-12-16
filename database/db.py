import logging
import math
import sqlite3
from contextlib import contextmanager
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path


logger = logging.getLogger(__name__)
DB_PATH = Path(__file__).resolve().parent / "finance.db"
_CENT = Decimal("0.01")


def get_connection(db_path=None):
    """Open the configured database, or an explicitly supplied database file."""
    return sqlite3.connect(Path(db_path) if db_path is not None else DB_PATH)


@contextmanager
def _managed_connection(db_path=None):
    connection = None
    try:
        connection = get_connection(db_path)
        yield connection
        connection.commit()
    except sqlite3.Error:
        if connection is not None:
            connection.rollback()
        logger.exception("SQLite operation failed")
        raise
    except Exception:
        if connection is not None:
            connection.rollback()
        raise
    finally:
        if connection is not None:
            connection.close()


def _positive_amount(value, field_name):
    try:
        amount = Decimal(str(value).strip())
    except (AttributeError, InvalidOperation, TypeError, ValueError) as error:
        raise ValueError(f"{field_name} must be a valid amount.") from error

    if not amount.is_finite():
        raise ValueError(f"{field_name} must be finite.")
    if amount <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")

    try:
        rounded = amount.quantize(_CENT)
        result = float(rounded)
    except (InvalidOperation, OverflowError, ValueError) as error:
        raise ValueError(f"{field_name} is outside the supported range.") from error

    if rounded != amount or not math.isfinite(result):
        raise ValueError(f"{field_name} must be a finite amount with at most two decimal places.")
    if Decimal(str(result)) != rounded:
        raise ValueError(
            f"{field_name} cannot be represented safely with the current money storage."
        )

    return result


def _money(value):
    if value is None:
        return 0.0
    return float(Decimal(str(value)).quantize(_CENT, rounding=ROUND_HALF_UP))


def _iso_date(value, field_name):
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.") from error
    if parsed.isoformat() != value:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")
    return parsed


def _iso_month(value):
    if not isinstance(value, str) or len(value) != 7 or value[4] != "-":
        raise ValueError("Month must use YYYY-MM format.")
    try:
        parsed = date.fromisoformat(f"{value}-01")
    except ValueError as error:
        raise ValueError("Month must use YYYY-MM format.") from error
    if parsed.strftime("%Y-%m") != value:
        raise ValueError("Month must use YYYY-MM format.")
    return value


def create_tables(db_path=None):
    with _managed_connection(db_path) as connection:
        cursor = connection.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_type TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT DEFAULT '',
                transaction_date TEXT NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                monthly_limit REAL NOT NULL,
                month TEXT NOT NULL,
                UNIQUE(category, month)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS savings_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                goal_name TEXT NOT NULL,
                target_amount REAL NOT NULL,
                saved_amount REAL DEFAULT 0,
                target_date TEXT
            )
        """)


def add_transaction(
    transaction_type,
    category,
    amount,
    description="",
    transaction_date=None
):
    if not isinstance(transaction_type, str):
        raise ValueError("Invalid transaction type.")
    transaction_type = transaction_type.strip().capitalize()
    if transaction_type not in ("Income", "Expense"):
        raise ValueError("Invalid transaction type.")
    if not isinstance(category, str) or not category.strip():
        raise ValueError("Category is required.")

    amount = _positive_amount(amount, "Amount")
    if transaction_date is None:
        transaction_date = date.today().isoformat()
    else:
        _iso_date(transaction_date, "Transaction date")

    with _managed_connection() as connection:
        connection.execute("""
            INSERT INTO transactions (
                transaction_type, category, amount, description, transaction_date
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            transaction_type,
            category.strip(),
            amount,
            description or "",
            transaction_date
        ))


def get_transactions():
    with _managed_connection() as connection:
        return connection.execute("""
            SELECT id, transaction_type, category, amount, description, transaction_date
            FROM transactions
            ORDER BY transaction_date DESC, id DESC
        """).fetchall()


def delete_transaction(transaction_id):
    with _managed_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM transactions WHERE id = ?",
            (transaction_id,)
        )
        return cursor.rowcount > 0


def get_financial_summary():
    with _managed_connection() as connection:
        income, expenses = connection.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0)
            FROM transactions
        """).fetchone()

    income = _money(income)
    expenses = _money(expenses)
    return income, expenses, _money(income - expenses)


def set_budget(category, monthly_limit, month):
    if not isinstance(category, str) or not category.strip():
        raise ValueError("Category is required.")
    monthly_limit = _positive_amount(monthly_limit, "Budget")
    month = _iso_month(month)

    with _managed_connection() as connection:
        connection.execute("""
            INSERT INTO budgets (category, monthly_limit, month)
            VALUES (?, ?, ?)
            ON CONFLICT(category, month)
            DO UPDATE SET monthly_limit = excluded.monthly_limit
        """, (category.strip(), monthly_limit, month))


def get_budgets(month):
    month = _iso_month(month)
    with _managed_connection() as connection:
        rows = connection.execute("""
            SELECT b.id, b.category, b.monthly_limit, COALESCE(SUM(t.amount), 0)
            FROM budgets b
            LEFT JOIN transactions t
                ON t.category = b.category
                AND t.transaction_type = 'Expense'
                AND substr(t.transaction_date, 1, 7) = b.month
            WHERE b.month = ?
            GROUP BY b.id, b.category, b.monthly_limit
            ORDER BY b.category
        """, (month,)).fetchall()
    return [
        (budget_id, category, _money(limit), _money(spent))
        for budget_id, category, limit, spent in rows
    ]


def delete_budget(budget_id):
    with _managed_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM budgets WHERE id = ?",
            (budget_id,)
        )
        return cursor.rowcount > 0


def add_savings_goal(goal_name, target_amount, target_date=None):
    if not isinstance(goal_name, str) or not goal_name.strip():
        raise ValueError("Goal name is required.")
    target_amount = _positive_amount(target_amount, "Target amount")
    if target_date:
        _iso_date(target_date, "Target date")

    with _managed_connection() as connection:
        connection.execute("""
            INSERT INTO savings_goals (goal_name, target_amount, saved_amount, target_date)
            VALUES (?, ?, 0, ?)
        """, (goal_name.strip(), target_amount, target_date))


def get_savings_goals():
    with _managed_connection() as connection:
        rows = connection.execute("""
            SELECT id, goal_name, target_amount, saved_amount, target_date
            FROM savings_goals
            ORDER BY id DESC
        """).fetchall()
    return [
        (goal_id, name, _money(target), _money(saved), target_date)
        for goal_id, name, target, saved, target_date in rows
    ]


def add_savings_contribution(goal_id, amount):
    amount = _positive_amount(amount, "Contribution")

    with _managed_connection() as connection:
        connection.execute("BEGIN IMMEDIATE")
        goal = connection.execute("""
            SELECT target_amount, saved_amount
            FROM savings_goals
            WHERE id = ?
        """, (goal_id,)).fetchone()
        if goal is None:
            raise ValueError("Savings goal not found.")

        target, saved = (_money(value) for value in goal)
        applied = min(amount, max(target - saved, 0.0))
        if applied:
            connection.execute("""
                UPDATE savings_goals
                SET saved_amount = MIN(target_amount, saved_amount + ?)
                WHERE id = ?
            """, (applied, goal_id))
        return applied


def delete_savings_goal(goal_id):
    with _managed_connection() as connection:
        cursor = connection.execute(
            "DELETE FROM savings_goals WHERE id = ?",
            (goal_id,)
        )
        return cursor.rowcount > 0


def get_report_data(start_date, end_date):
    start = _iso_date(start_date, "Start date")
    end = _iso_date(end_date, "End date")
    if start > end:
        raise ValueError("Start date cannot be after end date.")

    with _managed_connection() as connection:
        income, expenses = connection.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0),
                COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0)
            FROM transactions
            WHERE transaction_date BETWEEN ? AND ?
        """, (start_date, end_date)).fetchone()
        categories = connection.execute("""
            SELECT category, SUM(amount)
            FROM transactions
            WHERE transaction_type = 'Expense'
              AND transaction_date BETWEEN ? AND ?
            GROUP BY category
            ORDER BY SUM(amount) DESC
        """, (start_date, end_date)).fetchall()
        transactions = connection.execute("""
            SELECT id, transaction_type, category, amount, description, transaction_date
            FROM transactions
            WHERE transaction_date BETWEEN ? AND ?
            ORDER BY transaction_date DESC, id DESC
        """, (start_date, end_date)).fetchall()

    income = _money(income)
    expenses = _money(expenses)
    return {
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "income": income,
        "expenses": expenses,
        "balance": _money(income - expenses),
        "categories": [(category, _money(amount)) for category, amount in categories],
        "transactions": [
            (*row[:3], _money(row[3]), *row[4:])
            for row in transactions
        ]
    }

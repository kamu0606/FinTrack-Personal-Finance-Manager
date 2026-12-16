
import sqlite3
from pathlib import Path
from datetime import date


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

DB_PATH = Path(__file__).resolve().parent / "finance.db"


def get_connection():

    conn = sqlite3.connect(DB_PATH)
    return conn


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

def create_tables():

    conn = get_connection()
    cursor = conn.cursor()

    # Transactions table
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

    # Budgets table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS budgets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL,
            monthly_limit REAL NOT NULL,
            month TEXT NOT NULL,
            UNIQUE(category, month)
        )
    """)

    # Savings goals table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS savings_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            goal_name TEXT NOT NULL,
            target_amount REAL NOT NULL,
            saved_amount REAL DEFAULT 0,
            target_date TEXT
        )
    """)

    conn.commit()
    conn.close()


# ==========================================
# ADD INCOME / EXPENSE
# ==========================================

def add_transaction(
    transaction_type,
    category,
    amount,
    description="",
    transaction_date=None
):

    transaction_type = transaction_type.strip().capitalize()
    category = category.strip()
    amount = float(amount)

    if transaction_type not in ("Income", "Expense"):
        raise ValueError("Invalid transaction type.")

    if not category:
        raise ValueError("Category is required.")

    if amount <= 0:
        raise ValueError("Amount must be greater than zero.")

    if transaction_date is None:
        transaction_date = date.today().isoformat()

    # Validate date
    date.fromisoformat(transaction_date)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO transactions (
            transaction_type,
            category,
            amount,
            description,
            transaction_date
        )
        VALUES (?, ?, ?, ?, ?)
    """, (
        transaction_type,
        category,
        amount,
        description,
        transaction_date
    ))

    conn.commit()
    conn.close()


# ==========================================
# GET ALL TRANSACTIONS
# ==========================================

def get_transactions():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            transaction_type,
            category,
            amount,
            description,
            transaction_date
        FROM transactions
        ORDER BY transaction_date DESC, id DESC
    """)

    transactions = cursor.fetchall()

    conn.close()

    return transactions


# ==========================================
# DELETE TRANSACTION
# ==========================================

def delete_transaction(transaction_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM transactions
        WHERE id = ?
    """, (transaction_id,))

    deleted = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return deleted


# ==========================================
# FINANCIAL SUMMARY
# ==========================================

def get_financial_summary():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            COALESCE(
                SUM(
                    CASE
                        WHEN transaction_type = 'Income'
                        THEN amount
                        ELSE 0
                    END
                ), 0
            ),

            COALESCE(
                SUM(
                    CASE
                        WHEN transaction_type = 'Expense'
                        THEN amount
                        ELSE 0
                    END
                ), 0
            )

        FROM transactions
    """)

    income, expenses = cursor.fetchone()

    conn.close()

    balance = income - expenses

    return income, expenses, balance


# ==========================================
# BUDGET MANAGEMENT
# ==========================================

def set_budget(category, monthly_limit, month):

    category = category.strip()
    monthly_limit = float(monthly_limit)

    if not category:
        raise ValueError("Category is required.")

    if monthly_limit <= 0:
        raise ValueError("Budget must be greater than zero.")

    try:
        date.fromisoformat(month + "-01")
    except ValueError:
        raise ValueError("Month must use YYYY-MM format.")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO budgets (
            category,
            monthly_limit,
            month
        )
        VALUES (?, ?, ?)

        ON CONFLICT(category, month)
        DO UPDATE SET
            monthly_limit = excluded.monthly_limit
    """, (category, monthly_limit, month))

    conn.commit()
    conn.close()


def get_budgets(month):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            b.id,
            b.category,
            b.monthly_limit,
            COALESCE(SUM(t.amount), 0)

        FROM budgets b

        LEFT JOIN transactions t
            ON t.category = b.category
            AND t.transaction_type = 'Expense'
            AND substr(t.transaction_date, 1, 7) = b.month

        WHERE b.month = ?

        GROUP BY
            b.id,
            b.category,
            b.monthly_limit

        ORDER BY b.category
    """, (month,))

    budgets = cursor.fetchall()

    conn.close()

    return budgets


def delete_budget(budget_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM budgets
        WHERE id = ?
    """, (budget_id,))

    deleted = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return deleted


# ==========================================
# SAVINGS GOALS
# ==========================================

def add_savings_goal(
    goal_name,
    target_amount,
    target_date=None
):

    goal_name = goal_name.strip()
    target_amount = float(target_amount)

    if not goal_name:
        raise ValueError("Goal name is required.")

    if target_amount <= 0:
        raise ValueError("Target amount must be greater than zero.")

    if target_date:
        date.fromisoformat(target_date)

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO savings_goals (
            goal_name,
            target_amount,
            saved_amount,
            target_date
        )
        VALUES (?, ?, 0, ?)
    """, (
        goal_name,
        target_amount,
        target_date
    ))

    conn.commit()
    conn.close()


def get_savings_goals():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            id,
            goal_name,
            target_amount,
            saved_amount,
            target_date

        FROM savings_goals

        ORDER BY id DESC
    """)

    goals = cursor.fetchall()

    conn.close()

    return goals


def add_savings_contribution(goal_id, amount):

    amount = float(amount)

    if amount <= 0:
        raise ValueError("Contribution must be greater than zero.")

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE savings_goals

        SET saved_amount = MIN(
            target_amount,
            saved_amount + ?
        )

        WHERE id = ?
    """, (amount, goal_id))

    updated = cursor.rowcount > 0

    conn.commit()
    conn.close()

    if not updated:
        raise ValueError("Savings goal not found.")


def delete_savings_goal(goal_id):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM savings_goals
        WHERE id = ?
    """, (goal_id,))

    deleted = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return deleted


# ==========================================
# FINANCIAL REPORTS
# ==========================================

def get_report_data(start_date, end_date):

    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if start > end:
        raise ValueError("Start date cannot be after end date.")

    conn = get_connection()
    cursor = conn.cursor()

    # Income and expenses
    cursor.execute("""
        SELECT

            COALESCE(
                SUM(
                    CASE
                        WHEN transaction_type = 'Income'
                        THEN amount
                        ELSE 0
                    END
                ), 0
            ),

            COALESCE(
                SUM(
                    CASE
                        WHEN transaction_type = 'Expense'
                        THEN amount
                        ELSE 0
                    END
                ), 0
            )

        FROM transactions

        WHERE transaction_date BETWEEN ? AND ?
    """, (start_date, end_date))

    income, expenses = cursor.fetchone()

    # Category-wise expenses
    cursor.execute("""
        SELECT
            category,
            SUM(amount)

        FROM transactions

        WHERE transaction_type = 'Expense'
          AND transaction_date BETWEEN ? AND ?

        GROUP BY category

        ORDER BY SUM(amount) DESC
    """, (start_date, end_date))

    categories = cursor.fetchall()

    # Transaction history
    cursor.execute("""
        SELECT
            id,
            transaction_type,
            category,
            amount,
            description,
            transaction_date

        FROM transactions

        WHERE transaction_date BETWEEN ? AND ?

        ORDER BY transaction_date DESC, id DESC
    """, (start_date, end_date))

    transactions = cursor.fetchall()

    conn.close()

    return {
        "income": income,
        "expenses": expenses,
        "balance": income - expenses,
        "categories": categories,
        "transactions": transactions
    }


# ==========================================
# INITIALIZE DATABASE
# ==========================================

create_tables()

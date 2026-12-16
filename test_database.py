import csv
import logging
import sqlite3
from types import SimpleNamespace

import pytest

from database import db
from modules import finance_pages
from utils.export import export_report_csv, export_report_pdf


@pytest.fixture
def database(tmp_path, monkeypatch):
    database_path = tmp_path / "test-finance.sqlite"
    monkeypatch.setattr(db, "DB_PATH", database_path)
    db.create_tables()
    return database_path


def test_transaction_insert_and_financial_totals(database):
    db.add_transaction("income", " Salary ", "1200.10", "Pay", "2026-01-05")
    db.add_transaction("Expense", "Food", "200.05", "Groceries", "2026-01-06")

    transactions = db.get_transactions()
    assert len(transactions) == 2
    assert transactions[0][1:] == (
        "Expense", "Food", 200.05, "Groceries", "2026-01-06"
    )
    assert db.get_financial_summary() == (1200.1, 200.05, 1000.05)


def test_budget_calculation_is_limited_to_category_and_month(database):
    db.set_budget("Food", "500.00", "2026-01")
    db.add_transaction("Expense", "Food", "30.25", transaction_date="2026-01-10")
    db.add_transaction("Expense", "Food", "10.75", transaction_date="2026-02-01")
    db.add_transaction("Expense", "Travel", "40.00", transaction_date="2026-01-11")

    budgets = db.get_budgets("2026-01")
    assert len(budgets) == 1
    assert budgets[0][1:] == ("Food", 500.0, 30.25)

    db.set_budget("Food", "600", "2026-01")
    assert db.get_budgets("2026-01")[0][2:] == (600.0, 30.25)


def test_savings_contribution_reports_actual_capped_amount(database):
    db.add_savings_goal("Emergency fund", "100.00")
    goal_id = db.get_savings_goals()[0][0]

    assert db.add_savings_contribution(goal_id, "60.00") == 60.0
    assert db.add_savings_contribution(goal_id, "75.00") == 40.0
    assert db.add_savings_contribution(goal_id, "5.00") == 0.0
    assert db.get_savings_goals()[0][3] == 100.0


def test_missing_savings_goal_is_reported(database):
    with pytest.raises(ValueError, match="goal not found"):
        db.add_savings_contribution(9999, "10.00")


def test_report_includes_only_transactions_in_inclusive_date_range(database):
    db.add_transaction("Income", "Salary", "1000", transaction_date="2026-03-01")
    db.add_transaction("Expense", "Food", "45.25", transaction_date="2026-03-10")
    db.add_transaction("Expense", "Food", "20.75", transaction_date="2026-03-31")
    db.add_transaction("Expense", "Travel", "300", transaction_date="2026-04-01")

    report = db.get_report_data("2026-03-01", "2026-03-31")

    assert report["start_date"] == "2026-03-01"
    assert report["end_date"] == "2026-03-31"
    assert report["income"] == 1000.0
    assert report["expenses"] == 66.0
    assert report["balance"] == 934.0
    assert report["categories"] == [("Food", 66.0)]
    assert len(report["transactions"]) == 3
    assert all(row[5].startswith("2026-03-") for row in report["transactions"])


@pytest.mark.parametrize(
    "invalid_amount",
    [
        "NaN", "Infinity", "-Infinity", float("nan"), float("inf"),
        0, -1, "1.001", "1000000000000000.01", None
    ]
)
def test_invalid_money_values_are_rejected_across_features(database, invalid_amount):
    db.add_savings_goal("Goal", "100")
    goal_id = db.get_savings_goals()[0][0]
    operations = (
        lambda: db.add_transaction("Expense", "Food", invalid_amount),
        lambda: db.set_budget("Food", invalid_amount, "2026-01"),
        lambda: db.add_savings_goal("Another goal", invalid_amount),
        lambda: db.add_savings_contribution(goal_id, invalid_amount)
    )

    for operation in operations:
        with pytest.raises(ValueError):
            operation()

    assert db.get_transactions() == []
    assert len(db.get_budgets("2026-01")) == 0
    assert len(db.get_savings_goals()) == 1
    assert db.get_savings_goals()[0][3] == 0.0


def test_invalid_transaction_and_report_dates_are_rejected(database):
    with pytest.raises(ValueError, match="Transaction date"):
        db.add_transaction("Expense", "Food", "1.00", transaction_date="2026-02-30")
    with pytest.raises(ValueError, match="Start date cannot be after end date"):
        db.get_report_data("2026-02-02", "2026-02-01")
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        db.get_report_data("2026-2-01", "2026-02-28")


def test_database_errors_are_logged_and_propagated(tmp_path, monkeypatch, caplog):
    missing_parent_db = tmp_path / "missing-parent" / "finance.sqlite"
    monkeypatch.setattr(db, "DB_PATH", missing_parent_db)

    with caplog.at_level(logging.ERROR, logger="database.db"):
        with pytest.raises(sqlite3.OperationalError):
            db.get_transactions()

    assert "SQLite operation failed" in caplog.text


def test_budget_refresh_shows_database_failure_not_empty_state(monkeypatch, caplog):
    class Widget:
        def destroy(self):
            return None

    class BudgetList:
        def __init__(self):
            self.children = [Widget()]

        def winfo_children(self):
            return self.children

    labels = []

    class Label:
        def __init__(self, _parent, **kwargs):
            labels.append(kwargs["text"])

        def pack(self, **_kwargs):
            return None

    def unavailable(_month):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(finance_pages, "get_budgets", unavailable)
    monkeypatch.setattr(finance_pages.ctk, "CTkLabel", Label)
    page = SimpleNamespace(
        budget_list=BudgetList(),
        month=SimpleNamespace(get=lambda: "2026-01")
    )

    with caplog.at_level(logging.ERROR, logger="modules.finance_pages"):
        finance_pages.BudgetPage.refresh(page)

    assert labels == ["Unable to load budgets: database unavailable"]
    assert "Unable to refresh budgets" in caplog.text


def test_savings_ui_reports_the_amount_actually_applied(monkeypatch):
    class InputDialog:
        def __init__(self, **_kwargs):
            return None

        def get_input(self):
            return "50.00"

    messages = []
    monkeypatch.setattr(finance_pages.ctk, "CTkInputDialog", InputDialog)
    monkeypatch.setattr(
        finance_pages,
        "add_savings_contribution",
        lambda _goal_id, _amount: 12.5
    )
    monkeypatch.setattr(
        finance_pages.messagebox,
        "showinfo",
        lambda _title, message: messages.append(message)
    )
    page = SimpleNamespace(refresh=lambda: None)

    finance_pages.SavingsPage.add_contribution(page, 1)

    assert messages == ["₹12.50 was added to the savings goal."]


def test_csv_export_contains_period_and_current_report_values(tmp_path):
    output = tmp_path / "report.csv"
    report = {
        "start_date": "2026-03-01",
        "end_date": "2026-03-31",
        "income": 1000.0,
        "expenses": 45.25,
        "balance": 954.75,
        "categories": [("Food", 45.25)],
        "transactions": [(1, "Expense", "Food", 45.25, "", "2026-03-10")]
    }

    export_report_csv(report, output)

    with output.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))
    assert ["Period", "2026-03-01 to 2026-03-31"] in rows
    assert ["Income", "1000.0"] in rows


@pytest.mark.parametrize(
    ("export_method", "exporter_name"),
    [
        (finance_pages.ReportsPage.export_csv, "export_report_csv"),
        (finance_pages.ReportsPage.export_pdf, "export_report_pdf")
    ]
)
def test_report_exports_refresh_stale_snapshot(
    database, tmp_path, monkeypatch, export_method, exporter_name
):
    db.add_transaction("Income", "Salary", "250.00", transaction_date="2026-04-15")
    latest = {}

    page = SimpleNamespace(
        report_data={"start_date": "stale", "end_date": "stale"},
        start_date=SimpleNamespace(get=lambda: "2026-04-01"),
        end_date=SimpleNamespace(get=lambda: "2026-04-30")
    )

    def generate_report():
        page.report_data = db.get_report_data(
            page.start_date.get(),
            page.end_date.get()
        )
        return True

    page.generate_report = generate_report
    monkeypatch.setattr(
        finance_pages.filedialog,
        "asksaveasfilename",
        lambda **_kwargs: str(tmp_path / f"report.{exporter_name[-3:]}")
    )
    monkeypatch.setattr(finance_pages.messagebox, "showinfo", lambda *_args: None)
    monkeypatch.setattr(
        finance_pages,
        exporter_name,
        lambda data, _path: latest.update(data)
    )

    export_method(page)

    assert latest["start_date"] == "2026-04-01"
    assert latest["end_date"] == "2026-04-30"
    assert latest["income"] == 250.0


def test_pdf_export_writes_a_pdf(tmp_path):
    pytest.importorskip("reportlab")
    output = tmp_path / "report.pdf"
    report = {
        "start_date": "2026-03-01",
        "end_date": "2026-03-31",
        "income": 1000.0,
        "expenses": 45.25,
        "balance": 954.75,
        "categories": [("Food", 45.25)],
        "transactions": [(1, "Expense", "Food", 45.25, "", "2026-03-10")]
    }

    export_report_pdf(report, output)

    assert output.read_bytes().startswith(b"%PDF")

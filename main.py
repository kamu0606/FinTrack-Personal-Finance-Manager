
import logging

import customtkinter as ctk
from tkinter import messagebox

# Database functions
from database.db import (
    create_tables,
    get_financial_summary,
    get_transactions
)

# Transaction module
from modules.transactions import TransactionManager

# Finance modules
from modules.finance_pages import (
    BudgetPage,
    SavingsPage,
    ReportsPage
)


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")
logger = logging.getLogger(__name__)


class FinTrackApp(ctk.CTk):

    def __init__(self):

        super().__init__()

        self.title("FinTrack - Personal Finance Manager")
        self.geometry("1250x780")
        self.minsize(1050, 680)

        self.configure(fg_color="#101827")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.pages = {}
        self.nav_buttons = {}
        self.page_summaries = {}
        self.transaction_pages = {}

        self.current_page = "Dashboard"

        # Build application
        self.create_sidebar()
        self.create_main_area()
        self.create_pages()

        # Show dashboard
        self.show_page("Dashboard")

    # ==========================================
    # SIDEBAR
    # ==========================================

    def create_sidebar(self):

        self.sidebar = ctk.CTkFrame(
            self,
            width=235,
            corner_radius=0,
            fg_color="#172337"
        )

        self.sidebar.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        self.sidebar.grid_propagate(False)

        # Logo

        ctk.CTkLabel(
            self.sidebar,
            text="FinTrack",
            font=("Arial", 29, "bold"),
            text_color="#60A5FA"
        ).pack(pady=(35, 5))

        ctk.CTkLabel(
            self.sidebar,
            text="PERSONAL FINANCE",
            font=("Arial", 10),
            text_color="#94A3B8"
        ).pack(pady=(0, 35))

        # Navigation menu

        menu_items = [
            ("Dashboard", "▦"),
            ("Income", "↗"),
            ("Expenses", "↘"),
            ("Budget", "◷"),
            ("Savings Goals", "◎"),
            ("Reports", "▤")
        ]

        for page_name, symbol in menu_items:

            button = ctk.CTkButton(
                self.sidebar,
                text=f"{symbol}    {page_name}",
                anchor="w",
                height=45,
                corner_radius=8,
                fg_color="transparent",
                hover_color="#263A55",
                text_color="#E2E8F0",
                font=("Arial", 14),
                command=lambda p=page_name: self.show_page(p)
            )

            button.pack(
                fill="x",
                padx=15,
                pady=5
            )

            self.nav_buttons[page_name] = button

        # Add Income

        ctk.CTkButton(
            self.sidebar,
            text="+ Add Income",
            height=42,
            fg_color="#059669",
            hover_color="#047857",
            command=lambda: self.open_transaction("Income")
        ).pack(
            fill="x",
            padx=18,
            pady=(30, 8)
        )

        # Add Expense

        ctk.CTkButton(
            self.sidebar,
            text="+ Add Expense",
            height=42,
            fg_color="#DC2626",
            hover_color="#B91C1C",
            command=lambda: self.open_transaction("Expense")
        ).pack(
            fill="x",
            padx=18,
            pady=5
        )

        # Footer

        ctk.CTkLabel(
            self.sidebar,
            text="FinTrack v2.0\nManage your money wisely.",
            text_color="#64748B",
            font=("Arial", 11)
        ).pack(
            side="bottom",
            pady=25
        )

    # ==========================================
    # MAIN AREA
    # ==========================================

    def create_main_area(self):

        self.main_area = ctk.CTkFrame(
            self,
            fg_color="#101827",
            corner_radius=0
        )

        self.main_area.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=25,
            pady=20
        )

        self.main_area.grid_columnconfigure(
            0,
            weight=1
        )

        self.main_area.grid_rowconfigure(
            0,
            weight=1
        )

    # ==========================================
    # CREATE PAGE CONTAINER
    # ==========================================

    def create_page_container(self):

        page = ctk.CTkFrame(
            self.main_area,
            fg_color="transparent"
        )

        page.grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        return page

    # ==========================================
    # PAGE HEADING
    # ==========================================

    def create_heading(self, parent, title, subtitle):

        ctk.CTkLabel(
            parent,
            text=title,
            font=("Arial", 28, "bold"),
            text_color="#F8FAFC"
        ).pack(
            anchor="w",
            pady=(10, 5)
        )

        ctk.CTkLabel(
            parent,
            text=subtitle,
            font=("Arial", 13),
            text_color="#94A3B8"
        ).pack(
            anchor="w",
            pady=(0, 25)
        )

    # ==========================================
    # CREATE ALL SIX PAGES
    # ==========================================

    def create_pages(self):

        # 1. Dashboard

        self.pages["Dashboard"] = (
            self.create_dashboard_page()
        )

        # 2. Income

        self.pages["Income"] = (
            self.create_transaction_page("Income")
        )

        # 3. Expenses

        self.pages["Expenses"] = (
            self.create_transaction_page("Expense")
        )

        # 4. Budget

        self.pages["Budget"] = BudgetPage(
            self.main_area
        )

        self.pages["Budget"].grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        # 5. Savings Goals

        self.pages["Savings Goals"] = SavingsPage(
            self.main_area
        )

        self.pages["Savings Goals"].grid(
            row=0,
            column=0,
            sticky="nsew"
        )

        # 6. Reports

        self.pages["Reports"] = ReportsPage(
            self.main_area
        )

        self.pages["Reports"].grid(
            row=0,
            column=0,
            sticky="nsew"
        )

    # ==========================================
    # DASHBOARD PAGE
    # ==========================================

    def create_dashboard_page(self):

        page = self.create_page_container()

        self.create_heading(
            page,
            "Financial Dashboard",
            "Welcome to your personal financial overview."
        )

        # Summary cards container

        self.card_frame = ctk.CTkFrame(
            page,
            fg_color="transparent"
        )

        self.card_frame.pack(fill="x")

        self.card_frame.grid_columnconfigure(
            (0, 1, 2),
            weight=1
        )

        # Balance card

        self.balance_label = self.create_card(
            self.card_frame,
            "Total Balance",
            "₹0.00",
            "#60A5FA",
            0
        )

        # Income card

        self.income_label = self.create_card(
            self.card_frame,
            "Total Income",
            "₹0.00",
            "#34D399",
            1
        )

        # Expense card

        self.expense_label = self.create_card(
            self.card_frame,
            "Total Expenses",
            "₹0.00",
            "#F87171",
            2
        )

        # Recent transactions heading

        ctk.CTkLabel(
            page,
            text="Recent Transactions",
            font=("Arial", 20, "bold"),
            text_color="#F8FAFC"
        ).pack(
            anchor="w",
            pady=(30, 12)
        )

        # Transaction list

        self.dashboard_list = ctk.CTkScrollableFrame(
            page,
            fg_color="#172337",
            corner_radius=15
        )

        self.dashboard_list.pack(
            fill="both",
            expand=True
        )

        return page

    # ==========================================
    # SUMMARY CARD
    # ==========================================

    def create_card(
        self,
        parent,
        title,
        value,
        color,
        column
    ):

        card = ctk.CTkFrame(
            parent,
            fg_color="#172337",
            corner_radius=15,
            height=125
        )

        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=7,
            pady=5
        )

        card.grid_propagate(False)

        ctk.CTkLabel(
            card,
            text=title,
            font=("Arial", 13),
            text_color="#94A3B8"
        ).pack(
            anchor="w",
            padx=18,
            pady=(20, 8)
        )

        value_label = ctk.CTkLabel(
            card,
            text=value,
            font=("Arial", 23, "bold"),
            text_color=color
        )

        value_label.pack(
            anchor="w",
            padx=18
        )

        return value_label

    # ==========================================
    # INCOME AND EXPENSE PAGES
    # ==========================================

    def create_transaction_page(self, transaction_type):

        page = self.create_page_container()

        self.create_heading(
            page,
            f"{transaction_type} Management",
            f"View and manage your {transaction_type.lower()} records."
        )

        # Summary card

        summary = ctk.CTkFrame(
            page,
            fg_color="#172337",
            corner_radius=12
        )

        summary.pack(
            fill="x",
            pady=(0, 20)
        )

        ctk.CTkLabel(
            summary,
            text=f"Total {transaction_type}",
            text_color="#94A3B8",
            font=("Arial", 13)
        ).pack(
            anchor="w",
            padx=18,
            pady=(15, 5)
        )

        color = (
            "#34D399"
            if transaction_type == "Income"
            else "#F87171"
        )

        amount_label = ctk.CTkLabel(
            summary,
            text="₹0.00",
            font=("Arial", 24, "bold"),
            text_color=color
        )

        amount_label.pack(
            anchor="w",
            padx=18,
            pady=(0, 15)
        )

        self.page_summaries[transaction_type] = amount_label

        # Add transaction button

        ctk.CTkButton(
            page,
            text=f"+ Add {transaction_type}",
            height=40,
            command=lambda t=transaction_type: self.open_transaction(t)
        ).pack(
            anchor="e",
            pady=(0, 15)
        )

        ctk.CTkLabel(
            page,
            text=f"{transaction_type} History",
            font=("Arial", 19, "bold")
        ).pack(
            anchor="w",
            pady=(5, 10)
        )

        # Records

        transaction_list = ctk.CTkScrollableFrame(
            page,
            fg_color="#172337",
            corner_radius=12
        )

        transaction_list.pack(
            fill="both",
            expand=True
        )

        self.transaction_pages[transaction_type] = (
            transaction_list
        )

        return page

    # ==========================================
    # NAVIGATION
    # ==========================================

    def show_page(self, page_name):

        if page_name not in self.pages:
            return

        self.current_page = page_name

        # Raise selected page

        self.pages[page_name].tkraise()

        # Highlight selected sidebar item

        for name, button in self.nav_buttons.items():

            if name == page_name:

                button.configure(
                    fg_color="#263A55",
                    text_color="#60A5FA"
                )

            else:

                button.configure(
                    fg_color="transparent",
                    text_color="#E2E8F0"
                )

        # Refresh data

        self.refresh_all()

    # ==========================================
    # OPEN TRANSACTION FORM
    # ==========================================

    def open_transaction(self, transaction_type):

        TransactionManager(
            self,
            transaction_type,
            self.refresh_all
        )

    # ==========================================
    # DISPLAY TRANSACTIONS
    # ==========================================

    def display_transactions(self, parent, transactions):

        # Clear previous records

        for widget in parent.winfo_children():
            widget.destroy()

        if not transactions:

            ctk.CTkLabel(
                parent,
                text="No transactions found.",
                text_color="#94A3B8",
                font=("Arial", 13)
            ).pack(pady=30)

            return

        # Display records

        for transaction in transactions:

            (
                transaction_id,
                transaction_type,
                category,
                amount,
                description,
                transaction_date
            ) = transaction

            row = ctk.CTkFrame(
                parent,
                fg_color="#263A50",
                corner_radius=8
            )

            row.pack(
                fill="x",
                padx=5,
                pady=5
            )

            color = (
                "#34D399"
                if transaction_type == "Income"
                else "#F87171"
            )

            sign = (
                "+"
                if transaction_type == "Income"
                else "-"
            )

            details = (
                f"{category} | {description or 'No description'}"
                f"\n{transaction_date}"
            )

            ctk.CTkLabel(
                row,
                text=details,
                justify="left",
                anchor="w",
                font=("Arial", 12),
                text_color="#E2E8F0"
            ).pack(
                side="left",
                padx=15,
                pady=12
            )

            ctk.CTkLabel(
                row,
                text=f"{sign}₹{amount:,.2f}",
                font=("Arial", 14, "bold"),
                text_color=color
            ).pack(
                side="right",
                padx=15
            )

    # ==========================================
    # REFRESH ALL MODULES
    # ==========================================

    def refresh_all(self):

        try:

            # Get financial summary

            income, expenses, balance = (
                get_financial_summary()
            )

            # Update dashboard

            self.balance_label.configure(
                text=f"₹{balance:,.2f}"
            )

            self.income_label.configure(
                text=f"₹{income:,.2f}"
            )

            self.expense_label.configure(
                text=f"₹{expenses:,.2f}"
            )

            # Get all transactions

            transactions = get_transactions()

            # Separate transactions

            income_records = [
                t for t in transactions
                if t[1] == "Income"
            ]

            expense_records = [
                t for t in transactions
                if t[1] == "Expense"
            ]

            # Refresh dashboard

            self.display_transactions(
                self.dashboard_list,
                transactions[:10]
            )

            # Refresh income page

            self.display_transactions(
                self.transaction_pages["Income"],
                income_records
            )

            # Refresh expense page

            self.display_transactions(
                self.transaction_pages["Expense"],
                expense_records
            )

            # Update summary amounts

            self.page_summaries["Income"].configure(
                text=f"₹{income:,.2f}"
            )

            self.page_summaries["Expense"].configure(
                text=f"₹{expenses:,.2f}"
            )

            # Refresh budget

            self.pages["Budget"].refresh()

            # Refresh savings goals

            self.pages["Savings Goals"].refresh()

            # Refresh reports

            self.pages["Reports"].generate_report()

        except Exception as error:

            logger.exception("Dashboard refresh failed")

            messagebox.showerror(
                "Refresh Error",
                f"Unable to refresh financial data:\n{error}"
            )


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    create_tables()
    app = FinTrackApp()

    app.mainloop()

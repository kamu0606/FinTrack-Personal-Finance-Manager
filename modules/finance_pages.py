
import customtkinter as ctk
from tkinter import messagebox, filedialog
from datetime import date
import csv

from database.db import (
    set_budget,
    get_budgets,
    delete_budget,
    add_savings_goal,
    get_savings_goals,
    add_savings_contribution,
    delete_savings_goal,
    get_report_data
)


# ==========================================
# COMMON PAGE STYLE
# ==========================================

BG = "#101827"
CARD = "#172337"
ACCENT = "#60A5FA"
GREEN = "#34D399"
RED = "#F87171"


def make_heading(parent, title, subtitle):

    ctk.CTkLabel(
        parent,
        text=title,
        font=("Arial", 27, "bold")
    ).pack(anchor="w", pady=(10, 5))

    ctk.CTkLabel(
        parent,
        text=subtitle,
        text_color="#94A3B8",
        font=("Arial", 13)
    ).pack(anchor="w", pady=(0, 20))


# ==========================================
# BUDGET PAGE
# ==========================================

class BudgetPage(ctk.CTkFrame):

    def __init__(self, parent):

        super().__init__(parent, fg_color="transparent")

        self.month = ctk.StringVar(
            value=date.today().strftime("%Y-%m")
        )

        make_heading(
            self,
            "Budget Management",
            "Set monthly spending limits and monitor your expenses."
        )

        # Input section

        form = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=12
        )

        form.pack(fill="x", pady=10)

        ctk.CTkLabel(
            form,
            text="Monthly Budget",
            font=("Arial", 18, "bold")
        ).pack(anchor="w", padx=18, pady=(15, 10))

        self.category = ctk.CTkOptionMenu(
            form,
            values=[
                "Food", "Travel", "Shopping",
                "Bills", "Health", "Education", "Other"
            ],
            width=220
        )

        self.category.pack(
            anchor="w", padx=18, pady=6
        )

        self.amount = ctk.CTkEntry(
            form,
            placeholder_text="Budget amount (₹)",
            width=220
        )

        self.amount.pack(
            anchor="w", padx=18, pady=6
        )

        self.month_entry = ctk.CTkEntry(
            form,
            textvariable=self.month,
            width=220,
            placeholder_text="YYYY-MM"
        )

        self.month_entry.pack(
            anchor="w", padx=18, pady=6
        )

        ctk.CTkButton(
            form,
            text="Save Budget",
            command=self.save_budget
        ).pack(
            anchor="w", padx=18, pady=15
        )

        ctk.CTkLabel(
            self,
            text="Budget Overview",
            font=("Arial", 19, "bold")
        ).pack(anchor="w", pady=(20, 10))

        self.budget_list = ctk.CTkScrollableFrame(
            self,
            fg_color=CARD,
            corner_radius=12
        )

        self.budget_list.pack(
            fill="both", expand=True
        )

        self.refresh()

    def save_budget(self):

        try:

            month = self.month_entry.get().strip()

            # Validate month
            date.fromisoformat(month + "-01")

            set_budget(
                self.category.get(),
                float(self.amount.get()),
                month
            )

            messagebox.showinfo(
                "Success",
                "Budget saved successfully!"
            )

            self.amount.delete(0, "end")
            self.refresh()

        except ValueError as error:

            messagebox.showerror(
                "Invalid Input",
                str(error)
            )

        except Exception as error:

            messagebox.showerror(
                "Error",
                str(error)
            )

    def refresh(self):

        for widget in self.budget_list.winfo_children():
            widget.destroy()

        try:
            budgets = get_budgets(self.month.get())
        except Exception:
            budgets = []

        if not budgets:

            ctk.CTkLabel(
                self.budget_list,
                text="No budgets set for this month.",
                text_color="#94A3B8"
            ).pack(pady=25)

            return

        for budget_id, category, limit, spent in budgets:

            remaining = limit - spent

            progress = min(spent / limit, 1.0)

            card = ctk.CTkFrame(
                self.budget_list,
                fg_color="#263A50",
                corner_radius=10
            )

            card.pack(
                fill="x",
                padx=8,
                pady=7
            )

            top = ctk.CTkFrame(
                card,
                fg_color="transparent"
            )

            top.pack(fill="x", padx=15, pady=(12, 5))

            ctk.CTkLabel(
                top,
                text=category,
                font=("Arial", 15, "bold")
            ).pack(side="left")

            ctk.CTkLabel(
                top,
                text=f"Budget: ₹{limit:,.2f}",
                text_color=ACCENT
            ).pack(side="right")

            ctk.CTkProgressBar(
                card,
                progress_color=RED if spent > limit else GREEN
            ).pack(fill="x", padx=15, pady=8)

            bar = card.winfo_children()[-1]
            bar.set(progress)

            status = (
                f"Overspent by ₹{abs(remaining):,.2f}"
                if remaining < 0
                else f"Remaining: ₹{remaining:,.2f}"
            )

            ctk.CTkLabel(
                card,
                text=f"Spent: ₹{spent:,.2f}  |  {status}",
                text_color=RED if remaining < 0 else GREEN
            ).pack(anchor="w", padx=15, pady=(3, 10))

            ctk.CTkButton(
                card,
                text="Delete Budget",
                width=110,
                height=28,
                fg_color="#991B1B",
                hover_color="#7F1D1D",
                command=lambda bid=budget_id: self.remove_budget(bid)
            ).pack(anchor="e", padx=15, pady=(0, 10))

    def remove_budget(self, budget_id):

        if messagebox.askyesno(
            "Confirm",
            "Delete this budget?"
        ):

            delete_budget(budget_id)
            self.refresh()


# ==========================================
# SAVINGS GOALS PAGE
# ==========================================

class SavingsPage(ctk.CTkFrame):

    def __init__(self, parent):

        super().__init__(parent, fg_color="transparent")

        make_heading(
            self,
            "Savings Goals",
            "Create goals, save money and track your progress."
        )

        form = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=12
        )

        form.pack(fill="x", pady=10)

        ctk.CTkLabel(
            form,
            text="Create a Savings Goal",
            font=("Arial", 18, "bold")
        ).pack(anchor="w", padx=18, pady=(15, 10))

        self.goal_name = ctk.CTkEntry(
            form,
            placeholder_text="Goal name (e.g. New Laptop)",
            width=300
        )

        self.goal_name.pack(
            anchor="w", padx=18, pady=6
        )

        self.target = ctk.CTkEntry(
            form,
            placeholder_text="Target amount (₹)",
            width=300
        )

        self.target.pack(
            anchor="w", padx=18, pady=6
        )

        self.target_date = ctk.CTkEntry(
            form,
            placeholder_text="Target date (YYYY-MM-DD, optional)",
            width=300
        )

        self.target_date.pack(
            anchor="w", padx=18, pady=6
        )

        ctk.CTkButton(
            form,
            text="Create Goal",
            command=self.create_goal
        ).pack(
            anchor="w", padx=18, pady=15
        )

        ctk.CTkLabel(
            self,
            text="Your Savings Goals",
            font=("Arial", 19, "bold")
        ).pack(anchor="w", pady=(20, 10))

        self.goal_list = ctk.CTkScrollableFrame(
            self,
            fg_color=CARD,
            corner_radius=12
        )

        self.goal_list.pack(
            fill="both", expand=True
        )

        self.refresh()

    def create_goal(self):

        try:

            name = self.goal_name.get().strip()
            target = float(self.target.get())

            target_date = self.target_date.get().strip() or None

            if target_date:
                date.fromisoformat(target_date)

            add_savings_goal(
                name,
                target,
                target_date
            )

            messagebox.showinfo(
                "Success",
                "Savings goal created!"
            )

            self.goal_name.delete(0, "end")
            self.target.delete(0, "end")
            self.target_date.delete(0, "end")

            self.refresh()

        except ValueError as error:

            messagebox.showerror(
                "Invalid Input",
                str(error)
            )

        except Exception as error:

            messagebox.showerror(
                "Error",
                str(error)
            )

    def refresh(self):

        for widget in self.goal_list.winfo_children():
            widget.destroy()

        goals = get_savings_goals()

        if not goals:

            ctk.CTkLabel(
                self.goal_list,
                text="No savings goals created yet.",
                text_color="#94A3B8"
            ).pack(pady=25)

            return

        for goal in goals:

            goal_id, name, target, saved, target_date = goal

            progress = min(saved / target, 1.0)

            card = ctk.CTkFrame(
                self.goal_list,
                fg_color="#263A50",
                corner_radius=10
            )

            card.pack(
                fill="x",
                padx=8,
                pady=8
            )

            ctk.CTkLabel(
                card,
                text=name,
                font=("Arial", 17, "bold")
            ).pack(anchor="w", padx=15, pady=(12, 5))

            ctk.CTkLabel(
                card,
                text=f"Saved ₹{saved:,.2f} / ₹{target:,.2f}"
            ).pack(anchor="w", padx=15, pady=5)

            progress_bar = ctk.CTkProgressBar(
                card,
                progress_color=GREEN
            )

            progress_bar.pack(
                fill="x", padx=15, pady=8
            )

            progress_bar.set(progress)

            ctk.CTkLabel(
                card,
                text=f"{progress * 100:.1f}% completed"
                + (f"  |  Target: {target_date}" if target_date else ""),
                text_color=GREEN
            ).pack(anchor="w", padx=15, pady=5)

            if saved >= target:

                ctk.CTkLabel(
                    card,
                    text="Goal completed!",
                    text_color=GREEN
                ).pack(anchor="w", padx=15, pady=5)

            else:

                ctk.CTkButton(
                    card,
                    text="Add Savings",
                    width=130,
                    command=lambda gid=goal_id: self.add_contribution(gid)
                ).pack(anchor="w", padx=15, pady=5)

            ctk.CTkButton(
                card,
                text="Delete Goal",
                width=110,
                height=28,
                fg_color="#991B1B",
                hover_color="#7F1D1D",
                command=lambda gid=goal_id: self.remove_goal(gid)
            ).pack(anchor="e", padx=15, pady=(5, 12))

    def add_contribution(self, goal_id):

        dialog = ctk.CTkInputDialog(
            text="Enter savings contribution (₹):",
            title="Add Savings"
        )

        amount = dialog.get_input()

        if amount is None:
            return

        try:

            add_savings_contribution(
                goal_id,
                float(amount)
            )

            messagebox.showinfo(
                "Success",
                "Savings contribution added!"
            )

            self.refresh()

        except (ValueError, TypeError) as error:

            messagebox.showerror(
                "Invalid Amount",
                str(error)
            )

    def remove_goal(self, goal_id):

        if messagebox.askyesno(
            "Confirm",
            "Delete this savings goal?"
        ):

            delete_savings_goal(goal_id)
            self.refresh()


# ==========================================
# REPORTS PAGE
# ==========================================

class ReportsPage(ctk.CTkFrame):

    def __init__(self, parent):

        super().__init__(parent, fg_color="transparent")

        today = date.today()

        first_day = today.replace(day=1)

        make_heading(
            self,
            "Financial Reports",
            "Analyze your income, expenses and financial performance."
        )

        form = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=12
        )

        form.pack(fill="x", pady=10)

        ctk.CTkLabel(
            form,
            text="Report Period",
            font=("Arial", 18, "bold")
        ).pack(anchor="w", padx=18, pady=(15, 10))

        self.start_date = ctk.CTkEntry(
            form,
            width=220,
            placeholder_text="Start date YYYY-MM-DD"
        )

        self.start_date.insert(0, first_day.isoformat())
        self.start_date.pack(anchor="w", padx=18, pady=5)

        self.end_date = ctk.CTkEntry(
            form,
            width=220,
            placeholder_text="End date YYYY-MM-DD"
        )

        self.end_date.insert(0, today.isoformat())
        self.end_date.pack(anchor="w", padx=18, pady=5)

        ctk.CTkButton(
            form,
            text="Generate Report",
            command=self.generate_report
        ).pack(anchor="w", padx=18, pady=12)

        self.summary_frame = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=12
        )

        self.summary_frame.pack(
            fill="both", expand=True, pady=15
        )

        self.report_text = ctk.CTkTextbox(
            self.summary_frame,
            font=("Arial", 14),
            fg_color="transparent"
        )

        self.report_text.pack(
            fill="both", expand=True, padx=15, pady=15
        )

        buttons = ctk.CTkFrame(
            self,
            fg_color="transparent"
        )

        buttons.pack(fill="x", pady=10)

        ctk.CTkButton(
            buttons,
            text="Export CSV",
            command=self.export_csv
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            buttons,
            text="Export PDF",
            command=self.export_pdf
        ).pack(side="left", padx=5)

        self.report_data = None

        self.generate_report()

    def generate_report(self):

        try:

            start = date.fromisoformat(
                self.start_date.get().strip()
            )

            end = date.fromisoformat(
                self.end_date.get().strip()
            )

            if start > end:
                raise ValueError(
                    "Start date cannot be after end date."
                )

            self.report_data = get_report_data(
                start.isoformat(),
                end.isoformat()
            )

            data = self.report_data

            self.report_text.configure(state="normal")
            self.report_text.delete("1.0", "end")

            self.report_text.insert(
                "end",
                "FINANCIAL SUMMARY\n"
                "================================\n\n"
                f"Period: {start} to {end}\n\n"
                f"Total Income: ₹{data['income']:,.2f}\n"
                f"Total Expenses: ₹{data['expenses']:,.2f}\n"
                f"Net Balance: ₹{data['balance']:,.2f}\n\n"
                "CATEGORY-WISE EXPENSES\n"
                "================================\n\n"
            )

            if data["categories"]:

                for category, amount in data["categories"]:

                    self.report_text.insert(
                        "end",
                        f"{category}: ₹{amount:,.2f}\n"
                    )

            else:

                self.report_text.insert(
                    "end",
                    "No expenses found.\n"
                )

            self.report_text.insert(
                "end",
                f"\nTotal Transactions: {len(data['transactions'])}\n"
            )

            self.report_text.configure(state="disabled")

        except ValueError as error:

            messagebox.showerror(
                "Invalid Date",
                str(error)
            )

    def export_csv(self):

        if not self.report_data:
            self.generate_report()

        if not self.report_data:
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
            initialfile="FinTrack_Report.csv"
        )

        if not path:
            return

        try:

            data = self.report_data

            with open(path, "w", newline="", encoding="utf-8-sig") as file:

                writer = csv.writer(file)

                writer.writerow(["FINTRACK FINANCIAL REPORT"])
                writer.writerow(["Income", data["income"]])
                writer.writerow(["Expenses", data["expenses"]])
                writer.writerow(["Net Balance", data["balance"]])
                writer.writerow([])

                writer.writerow(["Category", "Expense Amount"])

                for category, amount in data["categories"]:
                    writer.writerow([category, amount])

                writer.writerow([])
                writer.writerow([
                    "ID", "Type", "Category",
                    "Amount", "Description", "Date"
                ])

                writer.writerows(data["transactions"])

            messagebox.showinfo(
                "Success",
                "CSV report exported successfully!"
            )

        except Exception as error:

            messagebox.showerror("Export Error", str(error))

    def export_pdf(self):

        if not self.report_data:
            self.generate_report()

        if not self.report_data:
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")],
            initialfile="FinTrack_Report.pdf"
        )

        if not path:
            return

        try:

            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import (
                SimpleDocTemplate,
                Paragraph,
                Spacer,
                Table,
                TableStyle
            )
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet

            data = self.report_data

            document = SimpleDocTemplate(
                path,
                pagesize=A4
            )

            styles = getSampleStyleSheet()

            elements = [
                Paragraph("FinTrack Financial Report", styles["Title"]),
                Spacer(1, 20),
                Paragraph(
                    f"Income: Rs. {data['income']:,.2f}",
                    styles["Normal"]
                ),
                Paragraph(
                    f"Expenses: Rs. {data['expenses']:,.2f}",
                    styles["Normal"]
                ),
                Paragraph(
                    f"Net Balance: Rs. {data['balance']:,.2f}",
                    styles["Normal"]
                ),
                Spacer(1, 20),
                Paragraph("Category-wise Expenses", styles["Heading2"])
            ]

            table_data = [["Category", "Amount"]]

            for category, amount in data["categories"]:
                table_data.append([
                    category,
                    f"Rs. {amount:,.2f}"
                ])

            table = Table(table_data)

            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263A50")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 8)
            ]))

            elements.append(table)

            elements.append(Spacer(1, 20))

            elements.append(
                Paragraph("Transaction History", styles["Heading2"])
            )

            transaction_data = [[
                "Date", "Type", "Category", "Amount"
            ]]

            for row in data["transactions"]:
                transaction_data.append([
                    row[5],
                    row[1],
                    row[2],
                    f"Rs. {row[3]:,.2f}"
                ])

            transaction_table = Table(
                transaction_data,
                repeatRows=1
            )

            transaction_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263A50")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("PADDING", (0, 0), (-1, -1), 6)
            ]))

            elements.append(transaction_table)

            document.build(elements)

            messagebox.showinfo(
                "Success",
                "PDF report exported successfully!"
            )

        except ImportError:

            messagebox.showerror(
                "Missing Library",
                "Install ReportLab using:\n"
                "python3 -m pip install reportlab"
            )

        except Exception as error:

            messagebox.showerror(
                "PDF Export Error",
                str(error)
            )

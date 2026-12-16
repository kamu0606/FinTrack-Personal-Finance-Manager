
import customtkinter as ctk
from tkinter import messagebox
from datetime import date
import logging

from database.db import add_transaction


logger = logging.getLogger(__name__)


class TransactionManager:

    def __init__(self, parent, transaction_type, refresh_callback):

        self.parent = parent
        self.transaction_type = transaction_type
        self.refresh_callback = refresh_callback

        self.window = ctk.CTkToplevel(parent)

        self.window.title(f"Add {transaction_type}")
        self.window.geometry("450x550")
        self.window.resizable(False, False)

        self.window.configure(fg_color="#101827")

        self.create_form()

        self.window.transient(parent)
        self.window.grab_set()

    def create_form(self):

        title = ctk.CTkLabel(
            self.window,
            text=f"Add {self.transaction_type}",
            font=("Arial", 25, "bold")
        )
        title.pack(pady=(25, 20))

        # Category
        ctk.CTkLabel(
            self.window,
            text="Category",
            font=("Arial", 14)
        ).pack(anchor="w", padx=40)

        categories = (
            ["Salary", "Freelancing", "Business", "Investment", "Other"]
            if self.transaction_type == "Income"
            else ["Food", "Travel", "Shopping", "Bills", "Health", "Education", "Other"]
        )

        self.category = ctk.CTkOptionMenu(
            self.window,
            values=categories,
            width=360
        )
        self.category.pack(pady=(5, 15))

        # Amount
        ctk.CTkLabel(
            self.window,
            text="Amount (₹)",
            font=("Arial", 14)
        ).pack(anchor="w", padx=40)

        self.amount = ctk.CTkEntry(
            self.window,
            placeholder_text="Enter amount",
            width=360,
            height=40
        )
        self.amount.pack(pady=(5, 15))

        # Date
        ctk.CTkLabel(
            self.window,
            text="Date (YYYY-MM-DD)",
            font=("Arial", 14)
        ).pack(anchor="w", padx=40)

        self.transaction_date = ctk.CTkEntry(
            self.window,
            width=360,
            height=40
        )
        self.transaction_date.insert(0, date.today().isoformat())
        self.transaction_date.pack(pady=(5, 15))

        # Description
        ctk.CTkLabel(
            self.window,
            text="Description",
            font=("Arial", 14)
        ).pack(anchor="w", padx=40)

        self.description = ctk.CTkEntry(
            self.window,
            placeholder_text="Enter description",
            width=360,
            height=40
        )
        self.description.pack(pady=(5, 25))

        # Save button
        save_button = ctk.CTkButton(
            self.window,
            text="Save Transaction",
            width=360,
            height=45,
            font=("Arial", 15, "bold"),
            command=self.save_transaction
        )
        save_button.pack()

    def save_transaction(self):

        try:

            amount = self.amount.get().strip()

            transaction_date = self.transaction_date.get().strip()

            date.fromisoformat(transaction_date)

            add_transaction(
                self.transaction_type,
                self.category.get(),
                amount,
                self.description.get(),
                transaction_date
            )

            messagebox.showinfo(
                "Success",
                f"{self.transaction_type} saved successfully!"
            )

            self.refresh_callback()
            self.window.destroy()

        except ValueError as error:

            messagebox.showerror("Invalid Input", str(error))

        except Exception as error:

            logger.exception("Unable to save transaction")
            messagebox.showerror("Error", str(error))

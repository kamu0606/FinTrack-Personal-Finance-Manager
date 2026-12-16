
from database.db import (
    add_transaction,
    get_transactions,
    get_financial_summary
)

# Add sample income
add_transaction(
    "Income",
    "Salary",
    30000,
    "Monthly salary",
    "2026-12-15"
)

# Add sample expense
add_transaction(
    "Expense",
    "Food",
    2500,
    "Food expenses",
    "2026-12-15"
)

# Display transactions
print("\nTRANSACTION HISTORY")

for transaction in get_transactions():
    print(transaction)

# Display financial summary
income, expenses, balance = get_financial_summary()

print("\nFINANCIAL SUMMARY")
print("Income:", income)
print("Expenses:", expenses)
print("Balance:", balance)

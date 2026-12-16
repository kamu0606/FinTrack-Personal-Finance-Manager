import csv


def export_report_csv(data, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["FINTRACK FINANCIAL REPORT"])
        writer.writerow(["Period", f"{data['start_date']} to {data['end_date']}"])
        writer.writerow(["Income", data["income"]])
        writer.writerow(["Expenses", data["expenses"]])
        writer.writerow(["Net Balance", data["balance"]])
        writer.writerow([])
        writer.writerow(["Category", "Expense Amount"])
        writer.writerows(data["categories"])
        writer.writerow([])
        writer.writerow([
            "ID", "Type", "Category", "Amount", "Description", "Date"
        ])
        writer.writerows(data["transactions"])


def export_report_pdf(data, path):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle
    )

    document = SimpleDocTemplate(str(path), pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("FinTrack Financial Report", styles["Title"]),
        Paragraph(
            f"Period: {data['start_date']} to {data['end_date']}",
            styles["Normal"]
        ),
        Spacer(1, 20),
        Paragraph(f"Income: Rs. {data['income']:,.2f}", styles["Normal"]),
        Paragraph(f"Expenses: Rs. {data['expenses']:,.2f}", styles["Normal"]),
        Paragraph(f"Net Balance: Rs. {data['balance']:,.2f}", styles["Normal"]),
        Spacer(1, 20),
        Paragraph("Category-wise Expenses", styles["Heading2"])
    ]

    category_data = [["Category", "Amount"]]
    category_data.extend(
        (category, f"Rs. {amount:,.2f}")
        for category, amount in data["categories"]
    )
    category_table = Table(category_data)
    category_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263A50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8)
    ]))
    elements.append(category_table)
    elements.extend([
        Spacer(1, 20),
        Paragraph("Transaction History", styles["Heading2"])
    ])

    transactions = [["Date", "Type", "Category", "Amount"]]
    transactions.extend(
        (row[5], row[1], row[2], f"Rs. {row[3]:,.2f}")
        for row in data["transactions"]
    )
    transaction_table = Table(transactions, repeatRows=1)
    transaction_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#263A50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("PADDING", (0, 0), (-1, -1), 6)
    ]))
    elements.append(transaction_table)
    document.build(elements)

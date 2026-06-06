"""Expense tracker - track expenses with categories and reports."""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

# Default data file
DATA_DIR = Path.home() / ".devkit"
DATA_FILE = DATA_DIR / "expenses.json"

def ensure_data_dir():
    """Create data directory if it doesn't exist."""
    DATA_DIR.mkdir(exist_ok=True)

def load_expenses():
    """Load expenses from JSON file."""
    ensure_data_dir()
    if DATA_FILE.exists():
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_expenses(expenses):
    """Save expenses to JSON file."""
    ensure_data_dir()
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(expenses, f, indent=2, ensure_ascii=False)

def format_amount(amount, currency="USD"):
    """Format amount with currency symbol."""
    symbols = {
        "USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥",
        "IDR": "Rp", "CNY": "¥", "KRW": "₩", "INR": "₹",
        "BRL": "R$", "THB": "฿", "VND": "₫", "PHP": "₱",
    }
    symbol = symbols.get(currency, currency + " ")
    return f"{symbol}{amount:,.2f}"

@click.group()
def expense():
    """Track expenses with categories."""
    pass

@expense.command()
@click.argument("amount", type=float)
@click.argument("description")
@click.option("-c", "--category", default="General", help="Expense category", show_default=True)
@click.option("--currency", default="USD", help="Currency code", show_default=True)
def add(amount, description, category, currency):
    """Add a new expense."""
    if amount <= 0:
        console.print("[red]Error: Amount must be positive[/red]")
        return

    expenses = load_expenses()
    expense_entry = {
        "id": len(expenses) + 1,
        "amount": amount,
        "description": description,
        "category": category,
        "currency": currency,
        "date": datetime.now().isoformat(),
    }
    expenses.append(expense_entry)
    save_expenses(expenses)

    console.print(f"[green]Done! Added expense:[/green]")
    console.print(f"  {description}: {format_amount(amount, currency)} ({category})")

@expense.command()
@click.option("-n", "--last", default=10, help="Number of recent expenses to show", show_default=True)
@click.option("-c", "--category", help="Filter by category")
@click.option("--currency", help="Filter by currency")
def list(last, category, currency):
    """List recent expenses."""
    expenses = load_expenses()

    if not expenses:
        console.print("[yellow]No expenses recorded yet.[/yellow]")
        return

    # Apply filters
    filtered = expenses
    if category:
        filtered = [e for e in filtered if e["category"].lower() == category.lower()]
    if currency:
        filtered = [e for e in filtered if e["currency"].upper() == currency.upper()]

    if not filtered:
        console.print("[yellow]No expenses match the filters.[/yellow]")
        return

    # Show last N expenses
    recent = filtered[-last:]

    table = Table(title="Recent Expenses")
    table.add_column("ID", justify="right", width=4)
    table.add_column("Date", style="cyan")
    table.add_column("Description")
    table.add_column("Category", style="dim")
    table.add_column("Amount", justify="right", style="green")

    for exp in recent:
        date = datetime.fromisoformat(exp["date"]).strftime("%Y-%m-%d %H:%M")
        table.add_row(
            str(exp["id"]),
            date,
            exp["description"],
            exp["category"],
            format_amount(exp["amount"], exp.get("currency", "USD"))
        )

    console.print(table)

    # Summary
    total = sum(e["amount"] for e in filtered)
    console.print(f"\n[dim]Total: {format_amount(total)} ({len(filtered)} expenses)[/dim]")

@expense.command()
@click.option("-p", "--period", type=click.Choice(["today", "week", "month", "year", "all"]), default="month", help="Time period", show_default=True)
@click.option("--currency", help="Filter by currency")
def summary(period, currency):
    """Show expense summary by category."""
    expenses = load_expenses()

    if not expenses:
        console.print("[yellow]No expenses recorded yet.[/yellow]")
        return

    # Filter by time period
    now = datetime.now()
    if period == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == "week":
        start = now - timedelta(days=7)
    elif period == "month":
        start = now - timedelta(days=30)
    elif period == "year":
        start = now - timedelta(days=365)
    else:
        start = datetime.min

    filtered = [e for e in expenses if datetime.fromisoformat(e["date"]) >= start]

    if currency:
        filtered = [e for e in filtered if e["currency"].upper() == currency.upper()]

    if not filtered:
        console.print("[yellow]No expenses in this period.[/yellow]")
        return

    # Group by category
    by_category = defaultdict(float)
    for exp in filtered:
        by_category[exp["category"]] += exp["amount"]

    # Display
    period_labels = {
        "today": "Today",
        "week": "Last 7 Days",
        "month": "Last 30 Days",
        "year": "Last Year",
        "all": "All Time",
    }

    console.print(Panel(f"[bold]Expense Summary - {period_labels[period]}[/bold]", style="blue"))

    table = Table(title="By Category")
    table.add_column("Category", style="cyan")
    table.add_column("Amount", justify="right", style="green")
    table.add_column("Percentage", justify="right")
    table.add_column("Bar")

    total = sum(by_category.values())
    max_amount = max(by_category.values()) if by_category else 1

    for cat, amount in sorted(by_category.items(), key=lambda x: x[1], reverse=True):
        pct = (amount / total * 100) if total > 0 else 0
        bar_len = int((amount / max_amount) * 20)
        bar = "#" * bar_len + "-" * (20 - bar_len)

        # Use first currency found in expenses for display
        currency_code = next((e.get("currency", "USD") for e in filtered), "USD")
        table.add_row(cat, format_amount(amount, currency_code), f"{pct:.1f}%", f"[cyan]{bar}[/cyan]")

    console.print(table)

    # Total
    currency_code = next((e.get("currency", "USD") for e in filtered), "USD")
    console.print(f"\n[bold]Total: [green]{format_amount(total, currency_code)}[/green][/bold]")
    console.print(f"[dim]Transactions: {len(filtered)}[/dim]")

@expense.command()
@click.argument("expense_id", type=int)
def delete(expense_id):
    """Delete an expense by ID."""
    expenses = load_expenses()

    # Find expense
    expense_to_delete = None
    for exp in expenses:
        if exp["id"] == expense_id:
            expense_to_delete = exp
            break

    if not expense_to_delete:
        console.print(f"[red]Error: Expense with ID {expense_id} not found[/red]")
        return

    # Confirm deletion
    console.print(f"Expense: {expense_to_delete['description']} - {format_amount(expense_to_delete['amount'], expense_to_delete.get('currency', 'USD'))}")
    if click.confirm("Delete this expense?"):
        expenses.remove(expense_to_delete)
        save_expenses(expenses)
        console.print(f"[green]Done! Deleted expense {expense_id}[/green]")

@expense.command()
@click.option("--format", "export_format", type=click.Choice(["csv", "json"]), default="csv", help="Export format", show_default=True)
@click.option("-o", "--output", help="Output file path")
def export(export_format, output):
    """Export expenses to CSV or JSON."""
    expenses = load_expenses()

    if not expenses:
        console.print("[yellow]No expenses to export.[/yellow]")
        return

    if not output:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = f"expenses_{timestamp}.{export_format}"

    if export_format == "csv":
        import csv
        with open(output, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Date", "Description", "Category", "Amount", "Currency"])
            for exp in expenses:
                date = datetime.fromisoformat(exp["date"]).strftime("%Y-%m-%d %H:%M:%S")
                writer.writerow([exp["id"], date, exp["description"], exp["category"], exp["amount"], exp.get("currency", "USD")])
    else:
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(expenses, f, indent=2, ensure_ascii=False)

    console.print(f"[green]Done! Exported {len(expenses)} expenses to {output}[/green]")

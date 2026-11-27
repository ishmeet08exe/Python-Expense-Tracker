"""Expense Tracker - simple and safe. Works on Python 3.6+.  Run: python tracker.py"""
import calendar
import json
import os
from collections import defaultdict
from datetime import date, datetime

FILE = "expenses.json"
CURRENCY = "Rs."
CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Other"]
WARN_AT = 0.8  # warn when 80% of a budget is used


# ---------- saving and loading ----------
def load():
    if os.path.exists(FILE):
        try:
            with open(FILE, encoding="utf-8") as f:
                return json.load(f)
        except (ValueError, OSError):
            print("  (Could not read the save file - starting fresh.)")
    return {"expenses": [], "budgets": {}}


def save(data):
    try:
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except OSError:
        print("  (Warning: could not save to disk.)")


# ---------- small helpers ----------
def money(x):
    return "{} {:,.2f}".format(CURRENCY, x)


def bar(fraction, width=20):
    filled = max(0, min(width, int(round(fraction * width))))
    return "[" + "#" * filled + "-" * (width - filled) + "]"


def ask_amount(prompt):
    while True:
        try:
            value = float(input(prompt).replace(",", ""))
            if 0 < value < float("inf"):
                return value
        except ValueError:
            pass
        print("  Please enter a positive number, e.g. 250 or 99.50")


def ask_category():
    print("  " + "   ".join("{}) {}".format(i, c) for i, c in enumerate(CATEGORIES, 1)))
    while True:
        choice = input("Category number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(CATEGORIES):
            return CATEGORIES[int(choice) - 1]
        print("  Pick a number from the list.")


def ask_date():
    while True:
        raw = input("Date YYYY-MM-DD (press Enter for today): ").strip()
        if not raw:
            return date.today().isoformat()
        try:
            return datetime.strptime(raw, "%Y-%m-%d").date().isoformat()
        except ValueError:
            print("  Use the format YYYY-MM-DD, e.g. 2026-11-27")


def month_spent(data, category):
    month = date.today().strftime("%Y-%m")
    return sum(e["amount"] for e in data["expenses"]
               if e["date"].startswith(month) and e["category"] == category)


# ---------- features ----------
def add_record(data, amount, category, note, day):
    new_id = max([e["id"] for e in data["expenses"]] + [0]) + 1
    data["expenses"].append({"id": new_id, "amount": amount, "category": category,
                             "note": note, "date": day})
    save(data)
    return new_id


def add_expense(data):
    amount = ask_amount("Amount: ")
    category = ask_category()
    note = input("Note (optional): ").strip() or "-"
    day = ask_date()
    new_id = add_record(data, amount, category, note, day)
    print("  Saved #{}: {} on {}".format(new_id, money(amount), category))

    limit = data["budgets"].get(category)
    if limit:  # live budget warning
        ratio = month_spent(data, category) / limit
        if ratio >= 1:
            print("  !! You are OVER your {} budget ({:.0%} used)".format(category, ratio))
        elif ratio >= WARN_AT:
            print("  ! Careful: {:.0%} of your {} budget is used".format(ratio, category))


def view_expenses(data):
    recent = sorted(data["expenses"], key=lambda e: (e["date"], e["id"]), reverse=True)[:10]
    if not recent:
        print("  No expenses yet. Choose 1 to add one, or 6 to load sample data.")
        return
    print("  {:>3}  {:<10}  {:<10}  {:<20}  {:>14}".format("ID", "Date", "Category", "Note", "Amount"))
    for e in recent:
        print("  {:>3}  {:<10}  {:<10}  {:<20}  {:>14}".format(
            e["id"], e["date"], e["category"], e["note"][:20], money(e["amount"])))


def show_report(data):
    today = date.today()
    month = today.strftime("%Y-%m")
    items = [e for e in data["expenses"] if e["date"].startswith(month)]
    if not items:
        print("  No expenses this month yet.")
        return
    totals = defaultdict(float)
    for e in items:
        totals[e["category"]] += e["amount"]
    total = sum(totals.values())
    days_in_month = calendar.monthrange(today.year, today.month)[1]
    daily = total / today.day

    print("\n  === {} report ===".format(today.strftime("%B %Y")))
    print("  Total spent    : {}".format(money(total)))
    print("  Daily average  : {}".format(money(daily)))
    print("  On pace for    : {} by month-end\n".format(money(daily * days_in_month)))
    for cat, amt in sorted(totals.items(), key=lambda kv: -kv[1]):
        print("  {:<10} {} {:>4.0%}  {}".format(cat, bar(amt / total), amt / total, money(amt)))
    if data["budgets"]:
        print("\n  Budgets:")
    for cat, limit in data["budgets"].items():
        ratio = totals.get(cat, 0) / limit
        flag = "OVER" if ratio >= 1 else "CLOSE" if ratio >= WARN_AT else "OK"
        print("  {:<10} {} {:>4.0%} of {}  {}".format(cat, bar(ratio), ratio, money(limit), flag))


def set_budget(data):
    category = ask_category()
    data["budgets"][category] = ask_amount("Monthly budget for {}: ".format(category))
    save(data)
    print("  {} budget saved.".format(category))


def delete_expense(data):
    raw = input("ID to delete: ").strip()
    before = len(data["expenses"])
    data["expenses"] = [e for e in data["expenses"] if str(e["id"]) != raw]
    if len(data["expenses"]) < before:
        save(data)
        print("  Deleted.")
    else:
        print("  No expense with that ID.")


def load_sample(data):
    today = date.today().isoformat()
    for category, amount, note in [("Food", 250, "Lunch"), ("Transport", 120, "Auto fare"),
                                   ("Food", 600, "Groceries"), ("Shopping", 1500, "T-shirt"),
                                   ("Bills", 800, "Mobile recharge")]:
        add_record(data, amount, category, note, today)
    data["budgets"]["Food"] = 1000
    save(data)
    print("  Sample data added (and a Food budget of 1000). Now try options 2 and 3!")


MENU = {
    "1": ("Add expense", add_expense),
    "2": ("View recent expenses", view_expenses),
    "3": ("Monthly report", show_report),
    "4": ("Set a category budget", set_budget),
    "5": ("Delete expense", delete_expense),
    "6": ("Load sample data (to try the app)", load_sample),
}


def main():
    data = load()
    try:
        while True:
            print("\n=== EXPENSE TRACKER ===")
            for key, (label, _) in MENU.items():
                print("  {}. {}".format(key, label))
            print("  0. Exit")
            choice = input("Choose: ").strip()
            if choice == "0":
                break
            if choice in MENU:
                MENU[choice][1](data)
            else:
                print("  Please choose a number from the menu.")
    except (EOFError, KeyboardInterrupt):
        print("\n  (No keyboard input available. Run this in a terminal: python tracker.py)")
    print("Goodbye! Your data is saved.")


if __name__ == "__main__":
    main()
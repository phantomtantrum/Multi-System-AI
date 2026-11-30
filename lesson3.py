import json, os
from datetime import date
from agent import Agent, tool

FILE = "expenses.json"
CATEGORIES = "їжа, транспорт, розваги, житло, інше"


def load() -> list:
    if not os.path.exists(FILE):
        return []
    with open(FILE, encoding="utf-8") as f:
        return json.load(f)


def save(expenses: list):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(expenses, f, indent=4, ensure_ascii=False)


def matches(expense: dict, category: str) -> bool:
    return category.lower() in ("усі", "все") or expense["category"].lower() == category.lower()


@tool("Записує витрату. Використовуй, коли користувач каже про покупку або оплату.",
      amount="Сума числом, наприклад 150.50",
      category=f"Одна з категорій: {CATEGORIES}",
      note="Що саме купили, коротко",
      day="Дата у форматі РРРР-ММ-ДД")
def add_expense(amount, category, note, day):
    expenses = load()
    expenses.append({"date": day, "amount": float(amount),
                     "category": category.lower(), "note": note})
    save(expenses)
    return f"Записано: {float(amount)} грн, {category}, {note}, {day}"


@tool("Показує список витрат", category=f"Категорія ({CATEGORIES}) або 'усі'")
def list_expenses(category):
    found = [e for e in load() if matches(e, category)]
    if not found:
        return "Витрат не знайдено."
    return "\n".join(f"{e['category']}: {e['amount']} грн ({e['note']})"
                     for e in found)


@tool("Рахує суму витрат", category=f"Категорія ({CATEGORIES}) або 'усі'")
def get_total(category):
    found = [e for e in load() if matches(e, category)]
    return f"{sum(e['amount'] for e in found)} грн, записів: {len(found)}"


bookkeeper = Agent("bookkeeper", tools=[add_expense, list_expenses, get_total],
    instructions=(
        f"Ти кишеньковий бухгалтер. Сьогодні {date.today()}. "
        f"Категорії лише ці: {CATEGORIES}. "
        "Якщо сума не названа — перепитай, не вигадуй. "
        "Дані бери тільки з інструментів."))

while True:
    text = input("[~]phntmch: ")
    if text.lower() in ("exit", "quit"):
        break
    print("Agent:", bookkeeper.run(text))
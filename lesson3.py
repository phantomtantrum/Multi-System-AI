# lesson3.py
from agent import Agent, tool
import json
import os




@tool("Повертає поточну погоду в місті", city="Назва міста")
def get_weather(city: str) -> str:
    fake = {"київ": "+3°C, хмарно", "львів": "+1°C, дощ"}
    return fake.get(city.lower(), "немає даних")


@tool("Обчислює арифметичний вираз", expression="Наприклад (2+3)*4")
def calculate(expression: str) -> str:
    allowed = set("0123456789+-*/(). ")
    if not set(expression) <= allowed:
        raise ValueError("недопустимі символи")
    return str(eval(expression))

@tool("Додає витрату у файл", amount="Сума в гривнях", category="Категорія, наприклад Магазин", note="Це опис, тобто description")
def add_expense(amount: float, category: str, note: str = "") -> str:
    """Додає нову витрату у файл expenses.json.
    Використовуй цей інструмент, коли користувач повідомляє про покупку або витрату грошей.

    Args:
        amount: Сума витрати (число, наприклад 150.50).
        category: Категорія витрати (наприклад: Продукти, Транспорт, Кафе).
        note: Додатковий опис або примітка до витрати.
    """
    expense = {
        "amount": amount,
        "category": category,
        "note": note
    }
    filename = "expenses.json"

    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as file:
            expenses = json.load(file)
    else:
        expenses = []

    expenses.append(expense)

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(expenses, file, indent=4, ensure_ascii=False)

    return f"Витрату додано: {amount} ({category}) — {note}"

@tool("Повертає список витрат")
def list_expenses(category: str) -> str:
    filename = "expenses.json"

    if not os.path.exists(filename):
        print("Файл expenses.json ще не створено.")
    else:
        with open(filename, "r", encoding="utf-8") as file:
            expenses = json.load(file)

        if not expenses:
            print("Список витрат порожній.")
        else:
            for i, item in enumerate(expenses, start=1):
                return print(f"{i}. {item['category']}: {item['amount']} ({item['note']})")



qwerty = Agent("assistant", "Ти помічник. Використовуй інструменти, не вигадуй дані.",
                  tools=[add_expense])
while True:
    text = input("[~]phntmch: ")
    if text.lower() in ("exit", "quit"):
        break
    print("Agent: ", qwerty.run(text))
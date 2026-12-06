"""Спільна довготривала пам'ять для всіх агентів.

Тут живуть: сховище (memory.json), інструменти для агентів,
а також два службові агенти — підсумовувач і бібліотекар.
Імпортують цей модуль і assistant.py, і interview.py.
"""
import json
import os
import shutil
from datetime import date

from agent import Agent, tool

FILE = "memory.json"
MAX_FACTS = 30
CATEGORIES = ["навчання", "робота", "особисте", "інше"]


# ============================================================
# Сховище
# ============================================================
def load() -> dict:
    if not os.path.exists(FILE):
        return {"facts": [], "reminders": []}
    with open(FILE, encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):  # старий формат з попередньої версії — список фактів
        data = {"facts": [{**m, "category": m.get("category", "інше")} for m in data],
                "reminders": []}
    data.setdefault("facts", [])
    data.setdefault("reminders", [])
    return data


def save(data: dict):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def next_id(items: list) -> int:
    return max((item["id"] for item in items), default=0) + 1


def normalize_category(category: str) -> str:
    c = category.strip().lower()
    return c if c in CATEGORIES else "інше"


def add_fact(fact: str, category: str = "інше") -> int:
    data = load()
    new_id = next_id(data["facts"])
    data["facts"].append({"id": new_id, "fact": fact,
                          "category": normalize_category(category),
                          "date": str(date.today())})
    save(data)
    return new_id


def add_reminder(day: str, text: str) -> int:
    date.fromisoformat(day)  # кине ValueError, якщо формат не РРРР-ММ-ДД
    data = load()
    new_id = next_id(data["reminders"])
    data["reminders"].append({"id": new_id, "date": day, "text": text, "done": False})
    save(data)
    return new_id


def due_reminders() -> list:
    """Невиконані нагадування на сьогодні або прострочені."""
    today = str(date.today())  # ISO-дати можна порівнювати як рядки
    return [r for r in load()["reminders"] if not r["done"] and r["date"] <= today]


# ============================================================
# Пошук і відображення
# ============================================================
def _stem(word: str) -> str:
    """Дуже груба «основа» слова: перші 5 літер. Київ/Києві, Python/Python'і."""
    return word.lower().strip(".,!?:;«»\"'()[]")[:5]


STOP_STEMS = {"корис", "він", "вона", "його", "який", "яка", "щодо", "після"}  # є майже в кожному факті


def _stems(text: str) -> set:
    return {_stem(w) for w in text.split() if len(w) >= 3} - STOP_STEMS


def search_facts(query: str) -> list:
    wanted = _stems(query)
    return [f for f in load()["facts"] if wanted & _stems(f["fact"])]


def facts_block(facts: list | None = None) -> str:
    """Факти, згруповані за категоріями."""
    if facts is None:
        facts = load()["facts"]
    if not facts:
        return "(порожньо)"
    lines = []
    for cat in CATEGORIES:
        items = [f for f in facts if f["category"] == cat]
        if items:
            lines.append(f"{cat.capitalize()}:")
            lines += [f"  [{f['id']}] ({f['date']}) {f['fact']}" for f in items]
    return "\n".join(lines)


def reminders_block(reminders: list | None = None) -> str:
    if reminders is None:
        reminders = [r for r in load()["reminders"] if not r["done"]]
    if not reminders:
        return "(немає)"
    return "\n".join(f"  [{r['id']}] {r['date']}: {r['text']}" for r in reminders)


# ============================================================
# Інструменти для агентів
# ============================================================
@tool("Запам'ятовує надовго важливий факт про користувача: ім'я, місто, робота, "
      "проєкти, навчання, вподобання, плани. Не зберігай дрібниці й тимчасове.",
      fact="Факт одним реченням від третьої особи, напр. 'Користувач вчить C#'",
      category="Одна з категорій: " + ", ".join(CATEGORIES))
def remember(fact, category):
    new_id = add_fact(fact, category)
    return f"Запам'ятав [{new_id}] ({normalize_category(category)}): {fact}"


@tool("Забуває факт, який застарів, неправильний або який користувач просить забути.",
      fact_id="Номер факту, напр. 3")
def forget(fact_id):
    fact_id = str(fact_id).strip("[] ")
    data = load()
    left = [f for f in data["facts"] if str(f["id"]) != fact_id]
    if len(left) == len(data["facts"]):
        raise ValueError(f"факту [{fact_id}] немає")
    data["facts"] = left
    save(data)
    return f"Забув [{fact_id}]"


@tool("Шукає в пам'яті факти про користувача за ключовими словами. "
      "Викликай перед відповіддю на будь-яке особисте питання.",
      query="Кілька ключових слів, напр. 'місто переїзд' або 'Python співбесіда'")
def recall(query):
    found = search_facts(query)
    return facts_block(found) if found else "Нічого не знайдено. Спробуй інші або простіші слова."


@tool("Створює нагадування на конкретну дату.",
      day="Дата у форматі РРРР-ММ-ДД", text="Що нагадати")
def set_reminder(day, text):
    new_id = add_reminder(day, text)
    return f"Нагадування [{new_id}] на {day}: {text}"


@tool("Позначає нагадування виконаним, коли користувач каже, що зробив це або воно вже неактуальне.",
      reminder_id="Номер нагадування")
def complete_reminder(reminder_id):
    data = load()
    for r in data["reminders"]:
        if str(r["id"]) == str(reminder_id).strip("[] "):
            r["done"] = True
            save(data)
            return f"Нагадування [{r['id']}] виконано: {r['text']}"
    raise ValueError(f"нагадування [{reminder_id}] немає")


WRITE_TOOLS = [remember, forget, set_reminder, complete_reminder]


# ============================================================
# Службові агенти
# ============================================================
def parse_list(text: str) -> list:
    start, end = text.find("["), text.rfind("]")
    return json.loads(text[start:end + 1])


summarizer = Agent("summarizer", verbose=False, instructions=(
    "Ти отримуєш стенограму розмови і список уже збережених фактів. Знайди важливі факти "
    "про користувача, яких ще НЕМАЄ в списку. Кожен факт — одне речення від третьої особи. "
    f"Категорії: {', '.join(CATEGORIES)}. "
    'Відповідай ЛИШЕ JSON-списком: [{"fact": "...", "category": "..."}] або [] якщо нового немає.'
))

librarian = Agent("librarian", verbose=False, instructions=(
    "Ти впорядковуєш пам'ять асистента. Об'єднай дублікати, прибери застаріле "
    "(якщо новіший факт суперечить старому — лиши новіший), залиш до 20 найважливіших. "
    f"Нічого не вигадуй. Категорії: {', '.join(CATEGORIES)}. "
    'Відповідай ЛИШЕ JSON-списком: [{"fact": "...", "category": "..."}]'
))


def summarize_session(transcript: list):
    """При виході: зберегти факти, які асистент пропустив."""
    if not transcript:
        return
    print("📝 Підсумовую розмову...")
    summarizer.reset()
    try:
        new_facts = parse_list(summarizer.run(
            "Уже збережено:\n" + facts_block() + "\n\nСтенограма:\n" + "\n".join(transcript)))
    except ValueError:
        print("   (підсумовувач не повернув JSON — пропускаю)")
        return
    for item in new_facts:
        add_fact(item["fact"], item.get("category", "інше"))
        print(f"   + [{item.get('category', 'інше')}] {item['fact']}")


def consolidate():
    """На старті: якщо фактів забагато — стиснути."""
    data = load()
    if len(data["facts"]) <= MAX_FACTS:
        return
    print("🧹 Бібліотекар впорядковує пам'ять...")
    shutil.copy(FILE, "memory.backup.json")  # страховка перед перезаписом
    librarian.reset()
    try:
        items = parse_list(librarian.run(json.dumps(data["facts"], ensure_ascii=False)))
    except ValueError:
        print("   (бібліотекар не повернув JSON — пам'ять не змінено)")
        return
    before = len(data["facts"])
    data["facts"] = [{"id": i, "fact": it["fact"],
                      "category": normalize_category(it.get("category", "інше")),
                      "date": str(date.today())}
                     for i, it in enumerate(items, 1)]
    save(data)
    print(f"   було {before} фактів, стало {len(items)}")

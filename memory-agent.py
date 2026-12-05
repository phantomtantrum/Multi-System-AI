# memory_agent.py
import json, os, shutil
from datetime import date
from agent import Agent, tool

FILE = "memory.json"
MAX_MEMORIES = 30


# ---------- сховище ----------
def load() -> list:
    if not os.path.exists(FILE):
        return []
    with open(FILE, encoding="utf-8") as f:
        return json.load(f)


def save(memories: list):
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(memories, f, indent=2, ensure_ascii=False)


def add_fact(fact: str) -> int:
    memories = load()
    new_id = max((m["id"] for m in memories), default=0) + 1
    memories.append({"id": new_id, "fact": fact, "date": str(date.today())})
    save(memories)
    return new_id


def parse_list(text: str) -> list:
    start, end = text.find("["), text.rfind("]")
    return json.loads(text[start:end + 1])


# ---------- інструменти асистента ----------
@tool("Запам'ятовує надовго важливий факт про користувача: ім'я, місто, робота, "
      "проєкти, вподобання, плани. Не зберігай дрібниці й тимчасове.",
      fact="Факт одним реченням від третьої особи, напр. 'Користувач вчить C#'")
def remember(fact):
    return f"Запам'ятав [{add_fact(fact)}]: {fact}"


@tool("Забуває факт, який застарів, неправильний або який користувач просить забути.",
      fact_id="Номер факту, напр. 3")
def forget(fact_id):
    memories = load()
    left = [m for m in memories if str(m["id"]) != str(fact_id).strip("[] ")]
    if len(left) == len(memories):
        raise ValueError(f"факту [{fact_id}] немає")
    save(left)
    return f"Забув [{fact_id}]"


# ---------- агенти ----------
def memory_block() -> str:
    memories = load()
    if not memories:
        return "Поки що ти нічого не знаєш про користувача."
    return "\n".join(f"[{m['id']}] ({m['date']}) {m['fact']}" for m in memories)


def make_assistant() -> Agent:
    return Agent("assistant", tools=[remember, forget], verbose=True, instructions=(
        f"Ти особистий помічник з довготривалою пам'яттю. Сьогодні {date.today()}.\n\n"
        f"Що ти пам'ятаєш про користувача з минулих розмов:\n{memory_block()}\n\n"
        "Правила:\n"
        "- використовуй ці знання природно, не перелічуй їх без потреби;\n"
        "- дізнався щось нове й важливе — виклич remember;\n"
        "- новий факт суперечить старому (переїхав, змінив роботу) — спершу forget старий, потім remember новий;\n"
        "- користувач просить щось забути — забудь і підтвердь."
    ))


summarizer = Agent("summarizer", verbose=False, instructions=(
    "Ти отримуєш стенограму розмови і список уже збережених фактів. Знайди важливі "
    "факти про користувача, яких ще НЕМАЄ в списку. Кожен — одне речення від третьої особи. "
    "Відповідай ЛИШЕ JSON-списком рядків, або [] якщо нового немає."
))

librarian = Agent("librarian", verbose=False, instructions=(
    "Ти впорядковуєш пам'ять асистента. Об'єднай дублікати, прибери застаріле "
    "(якщо новіший факт суперечить старому — лиши новіший), залиш до 20 найважливіших. "
    "Нічого не вигадуй. Відповідай ЛИШЕ JSON-списком рядків."
))


def consolidate():
    memories = load()
    if len(memories) <= MAX_MEMORIES:
        return
    print("🧹 Бібліотекар впорядковує пам'ять...")
    shutil.copy(FILE, "memory.backup.json")          # страховка перед перезаписом
    facts = parse_list(librarian.run(json.dumps(memories, ensure_ascii=False)))
    save([{"id": i, "fact": f, "date": str(date.today())} for i, f in enumerate(facts, 1)])
    print(f"   було {len(memories)} фактів, стало {len(facts)}")


def summarize_session(transcript: list):
    if not transcript:
        return
    print("📝 Підсумовую розмову...")
    try:
        new_facts = parse_list(summarizer.run(
            "Уже збережено:\n" + memory_block() + "\n\nСтенограма:\n" + "\n".join(transcript)))
    except ValueError:
        return
    for fact in new_facts:
        print(f"   + {fact}")
        add_fact(fact)


# ---------- головний цикл ----------
consolidate()
assistant = make_assistant()
transcript = []
print(f"Фактів у пам'яті: {len(load())}. Команди: /пам'ять, exit")

while True:
    text = input("\n[~]phntmch: ").strip()
    if text.lower() in ("exit", "quit"):
        summarize_session(transcript)
        break
    if text == "/пам'ять":
        print(memory_block())
        continue
    answer = assistant.run(text)
    print("Agent:", answer)
    transcript += [f"Користувач: {text}", f"Асистент: {answer}"]
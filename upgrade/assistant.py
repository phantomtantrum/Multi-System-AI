"""Особистий асистент з довготривалою пам'яттю.

Запуск:
    python assistant.py          # режим insert: уся пам'ять у промпті
    python assistant.py search   # режим search: пам'ять лише через recall
"""
import sys
from datetime import date

import memory as mem
from agent import Agent

MODE = sys.argv[1] if len(sys.argv) > 1 else "insert"

RULES = (
    "Правила:\n"
    "- використовуй знання про користувача природно, не перелічуй їх без потреби;\n"
    "- дізнався щось нове й важливе — виклич remember з правильною категорією;\n"
    "- новий факт суперечить старому (переїхав, змінив роботу) — спершу forget старий, потім remember новий;\n"
    "- користувач просить щось забути — забудь і підтвердь;\n"
    "- просить нагадати — set_reminder; каже, що зробив — complete_reminder."
)


def make_assistant(mode: str) -> Agent:
    if mode == "search":
        n = len(mem.load()["facts"])
        knowledge = (f"У твоїй пам'яті {n} фактів про користувача, але зараз ти їх не бачиш. "
                     "Перш ніж відповідати на будь-що особисте, виклич recall з ключовими словами. "
                     "Якщо нічого не знайшов — спробуй інші слова.")
        tools = mem.WRITE_TOOLS + [mem.recall]
    else:
        knowledge = f"Що ти пам'ятаєш про користувача:\n{mem.facts_block()}"
        tools = mem.WRITE_TOOLS

    return Agent("assistant", tools=tools, verbose=True, max_steps=15, instructions=(
        f"Ти особистий помічник з довготривалою пам'яттю. Сьогодні {date.today()}.\n\n"
        f"{knowledge}\n\n"
        f"Активні нагадування:\n{mem.reminders_block()}\n\n"
        f"{RULES}"
    ))


def main():
    mem.consolidate()
    assistant = make_assistant(MODE)
    transcript = []

    print(f"Режим: {MODE}. Фактів у пам'яті: {len(mem.load()['facts'])}.")
    print("Команди: /пам'ять, /нагадування, exit")

    # Нагадування на сьогодні — асистент починає розмову сам
    if mem.due_reminders():
        greeting = assistant.run("Почни розмову: коротко привітайся і нагадай про "
                                 "нагадування, у яких дата сьогодні або вже минула.")
        print("\nAgent:", greeting)
        transcript.append(f"Асистент: {greeting}")

    while True:
        text = input("\n[~]phntmch: ").strip()
        if not text:
            continue
        if text.lower() in ("exit", "quit"):
            mem.summarize_session(transcript)
            break
        if text == "/пам'ять":
            print(mem.facts_block())
            continue
        if text == "/нагадування":
            print(mem.reminders_block())
            continue

        answer = assistant.run(text)
        print("Agent:", answer)
        transcript += [f"Користувач: {text}", f"Асистент: {answer}"]


if __name__ == "__main__":
    main()

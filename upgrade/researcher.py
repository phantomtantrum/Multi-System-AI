"""Дослідник з реальним інтернетом.

Планувальник ділить тему на підпитання - дослідники паралельно шукають
у мережі (вбудований web search Claude) - автор пише звіт з посиланнями.

Запуск: python researcher.py

"""
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from agent import Agent, client, MODEL, MAX_TOKENS

N_QUESTIONS = 3
WEB_SEARCH = {"type": "web_search_20250305", "name": "web_search", "max_uses": 3}

RESEARCHER_PROMPT = (
    f"Ти дослідник. Сьогодні {date.today()}. Знайди відповідь на питання через веб-пошук. "
    "Шукай свіжі дані; якщо англійською знайдеться більше — шукай англійською. "
    "Відповідай українською, 1–2 абзаци, лише факти з джерел, з числами й датами. "
    "Якщо джерела суперечать одне одному — так і скажи."
)


def parse_list(text: str) -> list:
    start, end = text.find("["), text.rfind("]")
    return json.loads(text[start:end + 1])


# ---------- агент-дослідник з веб-пошуком ----------
def research(question: str) -> dict:
    """Шукає в інтернеті й повертає відповідь, джерела та пошукові запити."""
    messages = [{"role": "user", "content": question}]
    texts, sources, queries = [], {}, []

    for _ in range(5):  # запас на pause_turn
        response = client.messages.create(
            model=MODEL, max_tokens=MAX_TOKENS, system=RESEARCHER_PROMPT,
            messages=messages, tools=[WEB_SEARCH])

        for block in response.content:
            if block.type == "server_tool_use":            # Claude сам вирішив шукати
                queries.append(block.input.get("query", ""))
            elif block.type == "text":
                texts.append(block.text)
                for c in (block.citations or []):            # звідки взято цей шматок тексту
                    sources[c.url] = c.title

        if response.stop_reason != "pause_turn":            # звичайне завершення
            break
        # довгий хід поставлено на паузу — повертаємо відповідь без змін і просимо продовжити
        messages.append({"role": "assistant", "content": response.content})

    return {"question": question, "answer": "".join(texts).strip(),
            "sources": sources, "queries": queries}


# ---------- агенти без інструментів ----------
planner = Agent("planner", verbose=False, instructions=(
    f"Ти плануєш дослідження. Розбий тему на рівно {N_QUESTIONS} конкретні підпитання, "
    "які разом дають повну картину і на які можна знайти відповідь в інтернеті. "
    "Відповідай ЛИШЕ JSON-списком рядків."
))

writer = Agent("writer", verbose=False, instructions=(
    "Ти автор аналітичних звітів. Із матеріалів дослідників напиши звіт у Markdown українською: "
    "короткий висновок (2–3 речення), потім розділи з підзаголовками. "
    "Посилайся на джерела ЛИШЕ номерами у квадратних дужках, які є в матеріалах, напр. [2]. "
    "Не вигадуй джерел і фактів, яких немає в матеріалах. Список джерел наприкінці НЕ пиши."
))


def main():
    topic = input("Тема дослідження: ").strip()
    if not topic:
        return

    # 1. План
    print("\n🗺  Планувальник розбиває тему...")
    plan = parse_list(planner.run(topic))[:N_QUESTIONS]
    for i, q in enumerate(plan, 1):
        print(f"   {i}. {q}")

    # 2. Паралельне дослідження
    print("\n🔎 Дослідники шукають в інтернеті...")
    with ThreadPoolExecutor() as pool:
        findings = list(pool.map(research, plan))

    # 3. Спільна нумерація джерел — її робить код, а не модель
    numbered = {}  # url -> (номер, назва)
    for f in findings:
        for url, title in f["sources"].items():
            if url not in numbered:
                numbered[url] = (len(numbered) + 1, title)
        print(f"   • {f['question'][:60]}...  запитів: {len(f['queries'])}, джерел: {len(f['sources'])}")

    material = ""
    for f in findings:
        refs = "\n".join(f"[{numbered[u][0]}] {t}" for u, t in f["sources"].items())
        material += f"## {f['question']}\n{f['answer']}\nДжерела:\n{refs or '(немає)'}\n\n"

    # 4. Звіт
    print("\n✍️  Автор пише звіт...")
    report = writer.run(f"Тема: {topic}\n\nМатеріали дослідників:\n\n{material}")

    sources_md = "\n".join(f"{n}. [{title}]({url})" for url, (n, title) in numbered.items())
    total_searches = sum(len(f["queries"]) for f in findings)

    slug = re.sub(r"\W+", "_", topic.lower()).strip("_")[:40]
    filename = f"report_{slug}_{date.today()}.md"
    with open(filename, "w", encoding="utf-8") as fh:
        fh.write(f"# {topic}\n\n*{date.today()} · пошукових запитів: {total_searches}*\n\n")
        fh.write(f"{report}\n\n## Джерела\n\n{sources_md or '(немає)'}\n")

    print(f"\n{report}\n\n## Джерела\n{sources_md}")
    print(f"\n💾 Звіт збережено: {filename}  (пошукових запитів: {total_searches})")


if __name__ == "__main__":
    main()
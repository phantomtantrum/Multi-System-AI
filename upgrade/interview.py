
import json
from datetime import date, timedelta

import memory as mem
from agent import Agent

N_QUESTIONS = 5
SHOW_FEEDBACK = False   # True — показувати оцінку після кожної відповіді
REPEAT_AFTER_DAYS = 7


def parse_json(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


def read_answer() -> str:
    """Багаторядкова відповідь (щоб можна було писати код). Порожній рядок — кінець."""
    print("\nВаша відповідь (порожній рядок — завершити):")
    lines = []
    while (line := input()) != "":
        lines.append(line)
    return "\n".join(lines) or "(кандидат не відповів)"


def main():
    topic = input("Тема (Python, C#, ООП, SQL, AI-агенти...): ").strip() or "Python"
    level = input("Рівень (junior / middle): ").strip() or "junior"

    # ---- що ми вже знаємо з минулих разів ----
    past = [f for f in mem.search_facts(topic) if f["category"] == "навчання"]
    past_text = mem.facts_block(past) if past else "Це перша співбесіда з цієї теми."
    if past:
        print(f"\n📚 З пам'яті ({len(past)} записів):\n{past_text}")

    interviewer = Agent("interviewer", verbose=False, instructions=(
        f"Ти технічний інтерв'юер. Співбесіда на позицію {level} розробника, тема: {topic}. "
        "Став ОДНЕ питання за раз, коротко, без підказок і без відповіді. "
        "Можеш одним реченням природно відреагувати на попередню відповідь, "
        "але НЕ оцінюй її і не кажи, правильна вона чи ні. Не повторюй питань. "
        "Чергуй типи: теорія; «що виведе цей код» (з коротким фрагментом коду); практична ситуація.\n\n"
        f"Що відомо про кандидата з минулих співбесід:\n{past_text}\n"
        "Якщо там є слабкі місця — постав щонайменше 2 питання саме на ці теми."
    ))

    evaluator = Agent("evaluator", verbose=False, instructions=(
        f"Ти суворий, але справедливий експерт з теми {topic}. Оціни відповідь кандидата рівня {level}. "
        "Відповідай ЛИШЕ JSON: "
        '{"score": 0-10, "good": "що правильно", "missing": "чого бракує або що неправильно", '
        '"ideal": "правильна відповідь, 1-3 речення", "next": "easier" | "same" | "harder"}'
    ))

    coach = Agent("coach", verbose=False, instructions=(
        "Ти ментор-програміст. За результатами співбесіди напиши звіт у Markdown: "
        "загальне враження, сильні сторони, прогалини, 3 конкретні теми, які варто підтягнути, "
        "і план навчання на тиждень (по днях). Якщо є дані з минулих співбесід — "
        "порівняй: що покращилось, що ні. Будь чесним, але підбадьорливим."
    ))

    analyst = Agent("analyst", verbose=False, instructions=(
        "За результатами співбесіди визнач до 3 найслабших тем кандидата. "
        "Кожна тема — 2-6 слів, конкретно (напр. 'декоратори з параметрами', а не 'Python'). "
        "Відповідай ЛИШЕ JSON-списком рядків."
    ))

    # ---- співбесіда ----
    next_word = {"easier": "простіше", "same": "такої ж складності", "harder": "складніше"}
    results = []
    prompt = "Привітайся одним реченням і постав перше питання середньої складності."

    for i in range(1, N_QUESTIONS + 1):
        question = interviewer.run(prompt)
        print(f"\n[{i}/{N_QUESTIONS}] Інтерв'юер: {question}")
        answer = read_answer()

        evaluator.reset()  # кожна відповідь оцінюється незалежно
        try:
            grade = parse_json(evaluator.run(f"Питання:\n{question}\n\nВідповідь кандидата:\n{answer}"))
        except (ValueError, KeyError):
            grade = {"score": 0, "good": "", "missing": "оцінювач не повернув JSON",
                     "ideal": "", "next": "same"}
        results.append({"question": question, "answer": answer, **grade})

        if SHOW_FEEDBACK:
            print(f"   ↳ {grade['score']}/10. {grade['missing']}")

        prompt = (f"Кандидат відповів:\n«{answer}»\n\n"
                  f"Постав наступне питання, {next_word.get(grade.get('next'), 'такої ж складності')}.")

    total = sum(r["score"] for r in results)
    max_total = N_QUESTIONS * 10
    results_json = json.dumps(results, ensure_ascii=False, indent=2)
    print(f"\n=== Результат: {total}/{max_total} ===")

    # ---- звіт ----
    print("Ментор пише звіт...")
    report = coach.run(f"Тема: {topic}, рівень: {level}.\n\n"
                       f"Минулі співбесіди:\n{past_text}\n\nРезультати сьогодні:\n{results_json}")

    filename = f"interview_{topic.lower().replace(' ', '_')}_{date.today()}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"# Співбесіда: {topic} ({level}) — {date.today()}\n\n")
        f.write(f"**Бали:** {total}/{max_total}\n\n{report}\n\n## Розбір питань\n\n")
        for i, r in enumerate(results, 1):
            f.write(f"### {i}. {r['question']}\n\n"
                    f"**Ваша відповідь:**\n\n{r['answer']}\n\n"
                    f"**Оцінка:** {r['score']}/10 — {r['missing']}\n\n"
                    f"**Правильна відповідь:** {r['ideal']}\n\n")
    print(f"\n{report}\n\nЗвіт збережено: {filename}")

    # ---- запис у спільну пам'ять ----
    mem.add_fact(f"Співбесіда з {topic} ({level}) {date.today()}: {total}/{max_total} балів", "навчання")
    try:
        weak = mem.parse_list(analyst.run(results_json))
    except ValueError:
        weak = []
    for w in weak:
        mem.add_fact(f"Слабке місце в {topic}: {w}", "навчання")

    repeat_day = str(date.today() + timedelta(days=REPEAT_AFTER_DAYS))
    mem.add_reminder(repeat_day, f"Повторна співбесіда з {topic}"
                     + (f" — перевірити: {', '.join(weak)}" if weak else ""))

    print("\n💾 Записано в пам'ять:")
    print(f"   • результат {total}/{max_total}")
    for w in weak:
        print(f"   • слабке місце: {w}")
    print(f"   • нагадування на {repeat_day}")


if __name__ == "__main__":
    main()
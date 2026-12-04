# interview.py
import json
from datetime import date
from agent import Agent

N_QUESTIONS = 5
SHOW_FEEDBACK = False      # True — показувати оцінку після кожної відповіді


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


topic = input("Тема (Python, C#, ООП, SQL, AI-агенти...): ").strip() or "Python"
level = input("Рівень (junior / middle): ").strip() or "junior"

interviewer = Agent("interviewer", verbose=False, instructions=(
    f"Ти технічний інтерв'юер. Співбесіда на позицію {level} розробника, тема: {topic}. "
    "Став ОДНЕ питання за раз, коротко, без підказок і без відповіді. "
    "Можеш одним реченням природно відреагувати на попередню відповідь, "
    "але НЕ оцінюй її і не кажи, правильна вона чи ні. Не повторюй питань. "
    "Чергуй типи: теорія; «що виведе цей код» (з коротким фрагментом коду); практична ситуація."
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
    "і план навчання на тиждень (по днях). Будь чесним, але підбадьорливим."
))

NEXT = {"easier": "простіше", "same": "такої ж складності", "harder": "складніше"}
results = []
prompt = "Привітайся одним реченням і постав перше питання середньої складності."

for i in range(1, N_QUESTIONS + 1):
    question = interviewer.run(prompt)
    print(f"\n[{i}/{N_QUESTIONS}] Інтерв'юер: {question}")
    answer = read_answer()

    evaluator.reset()                          # кожна відповідь оцінюється незалежно
    try:
        grade = parse_json(evaluator.run(f"Питання:\n{question}\n\nВідповідь кандидата:\n{answer}"))
    except (ValueError, KeyError):
        grade = {"score": 0, "good": "", "missing": "оцінювач не повернув JSON",
                 "ideal": "", "next": "same"}
    results.append({"question": question, "answer": answer, **grade})

    if SHOW_FEEDBACK:
        print(f"   ↳ {grade['score']}/10. {grade['missing']}")

    # прихований агент керує видимим:
    prompt = f"Кандидат відповів:\n«{answer}»\n\nПостав наступне питання, {NEXT.get(grade['next'], 'такої ж складності')}."

total = sum(r["score"] for r in results)
print(f"\n=== Результат: {total}/{N_QUESTIONS * 10} ===")
print("Ментор пише звіт...")

report = coach.run(f"Тема: {topic}, рівень: {level}.\nРезультати:\n"
                   + json.dumps(results, ensure_ascii=False, indent=2))

filename = f"interview_{topic.lower()}_{date.today()}.md"
with open(filename, "w", encoding="utf-8") as f:
    f.write(f"# Співбесіда: {topic} ({level}) — {date.today()}\n\n")
    f.write(f"**Бали:** {total}/{N_QUESTIONS * 10}\n\n{report}\n\n## Розбір питань\n\n")
    for i, r in enumerate(results, 1):
        f.write(f"### {i}. {r['question']}\n\n"
                f"**Ваша відповідь:**\n\n{r['answer']}\n\n"
                f"**Оцінка:** {r['score']}/10 — {r['missing']}\n\n"
                f"**Правильна відповідь:** {r['ideal']}\n\n")

print(f"\n{report}\n\nЗвіт збережено: {filename}")
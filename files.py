# organizer.py
import shutil
from datetime import datetime
from pathlib import Path
from agent import Agent, tool

# Спершу тестова папка! Скопіюйте туди 10–20 різних файлів.
BASE = (Path.home() / "Desktop" / "test-sort").resolve()
approve_all = False


def inside_base(path: Path) -> bool:
    """Чи лежить шлях усередині робочої папки (захист від '../')."""
    return path.resolve().is_relative_to(BASE)


@tool("Показує файли в робочій папці: назва | розширення | розмір | дата зміни.")
def list_files():
    rows = []
    for p in sorted(BASE.iterdir()):
        if p.is_file() and not p.name.startswith("."):      # пропускаємо .DS_Store тощо
            size_kb = p.stat().st_size / 1024
            changed = datetime.fromtimestamp(p.stat().st_mtime).date()
            rows.append(f"{p.name} | {p.suffix or 'без розширення'} | {size_kb:.0f} КБ | {changed}")
    if not rows:
        return "Файлів немає."
    return f"Файлів: {len(rows)}\n" + "\n".join(rows[:200])


@tool("Переміщує ОДИН файл у підпапку (створює її, якщо треба). "
      "Використовуй лише після того, як користувач погодив план.",
      filename="Точна назва файлу зі списку list_files",
      folder="Назва підпапки, наприклад Документи")
def move_file(filename, folder):
    global approve_all
    source = BASE / filename
    target_dir = BASE / folder

    # --- перевірки в коді, а не в промпті ---
    if Path(filename).name != filename or not source.is_file():
        raise ValueError(f"файлу '{filename}' немає в робочій папці")
    if not inside_base(target_dir) or target_dir.resolve() == BASE:
        raise ValueError("підпапка має бути всередині робочої папки")
    target = target_dir / filename
    if target.exists():
        raise ValueError(f"у '{folder}' вже є файл '{filename}', не перезаписую")

    # --- підтвердження людиною ---
    if not approve_all:
        answer = input(f"  Перемістити {filename} -> {folder}/ ? [y / n / a = усі]: ").strip().lower()
        if answer == "a":
            approve_all = True
        elif answer != "y":
            return "Користувач відхилив це переміщення."

    target_dir.mkdir(exist_ok=True)
    shutil.move(str(source), str(target))
    return f"Переміщено: {filename} -> {folder}/"


organizer = Agent(
    "organizer",
    tools=[list_files, move_file],
    max_steps=60,
    instructions=(
        "Ти помічник з упорядкування файлів. Працюєш лише з однією папкою.\n"
        "Порядок роботи:\n"
        "1) виклич list_files;\n"
        "2) запропонуй план: які підпапки створити і які файли куди підуть. Групуй за типом: "
        "Документи, Зображення, Відео, Музика, Архіви, Інсталятори, Код, Інше;\n"
        "3) зупинись і чекай, поки користувач погодить або змінить план;\n"
        "4) лише після згоди переміщуй файли через move_file.\n"
        "Нічого не видаляй. Якщо переміщення відхилено — пропусти файл. "
        "Наприкінці коротко підсумуй, що зроблено."
    ),
)

if not BASE.is_dir():
    raise SystemExit(f"Створіть папку {BASE} і покладіть туди кілька файлів.")

print(f"Робоча папка: {BASE}\n(exit — вийти)")
while True:
    text = input("\n[~]phntmch: ")
    if text.lower() in ("exit", "quit"):
        break
    print("Agent:", organizer.run(text))
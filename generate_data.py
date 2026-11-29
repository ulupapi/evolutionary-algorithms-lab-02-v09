"""Генератор синтетических исходных данных расписания."""
import argparse
import json
from pathlib import Path
from random import Random

from experiment_io import write_json

SLOTS = ("Пн 09:00–10:30", "Пн 10:45–12:15", "Вт 09:00–10:30", "Вт 10:45–12:15")
SUBJECTS = (
    "Математический анализ", "Математическая логика", "Физика", "Теория вероятностей",
    "Базы данных", "Дискретная математика", "Алгоритмы", "Дифференциальные уравнения",
    "Методы оптимизации", "Линейная алгебра", "Программирование", "Теория графов",
    "Анализ данных", "Инженерная графика", "Архитектура ЭВМ", "Электродинамика",
    "Операционные системы", "Экономика", "Численные методы", "Комбинаторика",
    "Сети", "Статистика", "Математическое моделирование", "Теория автоматов",
)


def generate(seed):
    rng = Random(seed)
    rooms = [{"id": room, "building": building, "capacity": capacity}
             for room, building, capacity in (
                 ("А-101", 0, 24), ("В-108", 2, 34), ("Б-205", 1, 44),
                 ("А-212", 0, 54), ("В-301", 2, 64), ("Б-310", 1, 76),
             )]
    classes = []
    for slot in range(len(SLOTS)):
        anchors = rng.sample(rooms, len(rooms))
        for room in anchors:
            index = len(classes)
            classes.append({
                "id": f"C{index + 1:02}",
                "title": SUBJECTS[index],
                "slot": slot,
                "attendance": rng.randint(max(12, room["capacity"] - 26), room["capacity"] - 2),
                "preferred_building": rng.randrange(3),
            })
    return {"seed": seed, "slots": SLOTS, "rooms": rooms, "classes": classes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int)
    args = parser.parse_args()
    if args.seed is None:
        settings = json.loads(Path(__file__).with_name("config.json").read_text(encoding="utf-8"))
        args.seed = settings["data_seed"]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.out, generate(args.seed))


if __name__ == "__main__":
    main()

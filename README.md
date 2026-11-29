# ЛР 2. Назначение аудиторий

**Одинцов Илья · Б24-517 · Вариант 9**

## Установка и запуск

Результаты рассчитаны с Python 3.13.12. В терминале из папки этой работы:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python run.py --out repro
```

В Windows команды установки и запуска:

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run.py --out repro
```

Запуск без параметров записывает полную серию в `results/`. Для повторения одного запуска:

```bash
.venv/bin/python run.py --seed 10115 --out repro_single
```

Основные параметры и все 20 seed приведены в `config.json`. Другую конфигурацию этой постановки можно передать через `--config path/to/config.json`. Значения целевых функций, векторы и траектории воспроизводятся при тех же данных и параметрах. Время выполнения зависит от компьютера.

## Состав

- [Отчёт](LR02_report.pdf) с постановкой, схемой, примерами допустимости и полным расписанием.
- `data/instance.json` содержит 24 занятия, 6 аудиторий и 4 слота. В каждом слоте по 6 занятий, что даёт 60 пар одновременных занятий с запретом на общую аудиторию. Seed генерации 10215.
- `algorithm.py` реализует модель, ограничения, ГА и случайный допустимый поиск.
- `run.py` запускает четыре сочетания кроссовера и обработки ограничений и случайный допустимый поиск. В каждом из пяти условий по 20 запусков и 7 504 оценки на запуск.
- `results/runs.csv`, `results/summary.csv`, `results/convergence.csv` и `results/comparison.png` содержат метрики запусков, траектории и сравнение.
- `results/best_schedule.csv` содержит лучшее расписание ГА. В `results/exact_schedule.csv` находится результат независимого точного перебора. В `results/validation_examples.json` приведены два допустимых и два недопустимых полных решения. В `results/best_solutions.json` указаны параметры найденных решений.

Порядок аудиторий в каждом полном векторе соответствует порядку занятий в `data/instance.json`. Чтобы повторно сгенерировать исходный файл отдельно:

```bash
.venv/bin/python generate_data.py --out regenerated/instance.json
```

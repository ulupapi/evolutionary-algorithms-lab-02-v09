"""Воспроизводит серии, проверочные примеры и расписание ЛР 2."""
import json
from pathlib import Path
from random import Random
from statistics import mean
from time import perf_counter

from algorithm import RoomProblem, run_ga, run_random
from experiment_io import arguments, chart_style, statistics, write_csv, write_json

METHODS = {
    "repair_uniform": ("repair", "uniform", "Ремонт · равномерный"),
    "repair_slot": ("repair", "slot", "Ремонт · по слотам"),
    "penalty_uniform": ("penalty", "uniform", "Штраф · равномерный"),
    "penalty_slot": ("penalty", "slot", "Штраф · по слотам"),
    "random": (None, None, "Случайные допустимые"),
}
COLORS = ("#168879", "#335ba9", "#a55721", "#8753a2", "#64778a")


def schedule(problem, genome):
    buildings = ("А", "Б", "В")
    for i, assigned in enumerate(genome):
        lesson, room = problem.classes[i], problem.rooms[assigned]
        yield {
            "slot": problem.data["slots"][lesson["slot"]], "class": lesson["id"],
            "subject": lesson["title"], "students": lesson["attendance"], "room": room["id"],
            "capacity": room["capacity"], "preferred": buildings[lesson["preferred_building"]],
            "cost": problem.costs[i][assigned],
        }


def validation_examples(problem, exact):
    alternate = problem.feasible_assignment(Random(problem.data["seed"]))
    duplicate = list(exact)
    same_slot = problem.slots[0]
    duplicate[same_slot[-1]] = exact[same_slot[0]]
    invalid_capacity = list(exact)
    first, second = next(
        (i, j) for slot in problem.slots for i in slot for j in slot
        if problem.shortage[i][exact[j]] > 0
    )
    invalid_capacity[first], invalid_capacity[second] = exact[second], exact[first]
    result = {}
    for key, genome in (("feasible_1", exact), ("feasible_2", alternate),
                        ("room_conflict", duplicate), ("capacity_violation", invalid_capacity)):
        cost, capacity, conflicts = problem.evaluate(genome)
        result[key] = {"feasible": not (capacity or conflicts), "cost": cost, "capacity": capacity,
                       "room_conflict_pairs": conflicts,
                       "rooms_by_class": [problem.rooms[r]["id"] for r in genome]}
    result["room_conflict"]["changed"] = [
        problem.classes[same_slot[-1]]["id"], problem.rooms[exact[same_slot[0]]]["id"],
        problem.classes[same_slot[0]]["id"],
    ]
    result["capacity_violation"]["swapped"] = [problem.classes[first]["id"], problem.classes[second]["id"]]
    return result


def export_plot(out, histories, exact_cost):
    chart_style()
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(1, 2, figsize=(10.0, 3.7), layout="constrained")
    for (method, (_, _, label)), color in zip(METHODS.items(), COLORS):
        values = list(zip(*histories[method]))
        axes[0].plot([mean(row[0] for row in rows) for rows in values],
                     label=label, color=color)
        pre_repair = [mean(row[1] / row[3] for row in rows) * 100 for rows in values]
        axes[1].plot(pre_repair, color=color)
    axes[0].axhline(exact_cost, color="#2b3947", linestyle=":", label="Точный минимум")
    axes[0].set_ylabel("Лучшее допустимое J, усл. ед.")
    axes[1].set_ylabel("Допустимые до обработки, %")
    axes[1].set_ylim(-3, 105)
    for axis in axes:
        axis.set_xlabel("Поколение / блок выборки")
        axis.grid(True)
    axes[0].legend(fontsize=7.6, loc="upper right")
    figure.savefig(out / "comparison.png")
    plt.close(figure)


def main():
    directory = Path(__file__).resolve().parent
    out, config = arguments(directory, __doc__)
    source = directory / config.get("data_file", "data/instance.json")
    problem = RoomProblem(json.loads(source.read_text(encoding="utf-8")))
    exact = problem.exact_assignment()
    exact_cost, _, _ = problem.evaluate(exact)
    runs, traces = [], []
    solutions = {}
    histories = {method: [] for method in METHODS}
    for method, (constraints, operator, _) in METHODS.items():
        for seed in config["seeds"]:
            start = perf_counter()
            if method == "random":
                genome, history = run_random(problem, config, seed)
            else:
                genome, history = run_ga(problem, config, constraints, operator, seed)
            elapsed = perf_counter() - start
            totals = [sum(col) for col in zip(*history)]
            row = {"method": method, "seed": seed, "best_feasible_cost": history[-1][0],
                   "gap_to_exact": history[-1][0] - exact_cost, "evaluations": totals[3],
                   "feasible_raw_fraction": totals[1] / totals[3],
                   "feasible_scored_fraction": totals[2] / totals[3], "seconds": elapsed}
            runs.append(row)
            histories[method].append(history)
            if method not in solutions or row["best_feasible_cost"] < solutions[method]["best_feasible_cost"]:
                solutions[method] = {**row, "room_indices": genome}
            steps = 0
            for generation, (cost, raw, feasible, size) in enumerate(history):
                steps += size
                traces.append({"method": method, "seed": seed, "generation": generation,
                               "evaluations": steps, "best_feasible_cost": cost,
                               "raw_feasible": raw, "scored_feasible": feasible, "batch": size})

    write_csv(out / "runs.csv", runs)
    write_csv(out / "convergence.csv", traces)
    summary = []
    for method in METHODS:
        rows = [r for r in runs if r["method"] == method]
        summary.append({
            "method": method, "n": len(rows),
            **statistics(r["best_feasible_cost"] for r in rows),
            "exact_hits": sum(r["gap_to_exact"] == 0 for r in rows),
            "mean_feasible_raw": mean(r["feasible_raw_fraction"] for r in rows),
            "mean_feasible_scored": mean(r["feasible_scored_fraction"] for r in rows),
            "mean_seconds": mean(r["seconds"] for r in rows),
        })
    write_csv(out / "summary.csv", summary)
    best = min((solution for name, solution in solutions.items() if name != "random"),
               key=lambda r: (r["best_feasible_cost"], r["method"], r["seed"]))
    write_csv(out / "best_schedule.csv", schedule(problem, best["room_indices"]))
    write_csv(out / "exact_schedule.csv", schedule(problem, exact))
    write_json(out / "best_solutions.json", {
        "best_ga": best, "exact_cost": exact_cost, "exact_room_indices": exact,
        "penalty_per_violation": problem.penalty, "by_method": solutions,
    })
    write_json(out / "validation_examples.json", validation_examples(problem, exact))
    export_plot(out, histories, exact_cost)


if __name__ == "__main__":
    main()

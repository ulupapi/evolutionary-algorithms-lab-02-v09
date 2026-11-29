"""Назначение аудиторий, проверка ограничений и варианты генетического алгоритма."""
from itertools import permutations
from random import Random


class RoomProblem:
    def __init__(self, data):
        self.data = data
        self.rooms = data["rooms"]
        self.classes = data["classes"]
        self.slots = [
            sorted((i for i, c in enumerate(self.classes) if c["slot"] == slot),
                   key=lambda i: (-self.classes[i]["attendance"], i))
            for slot in range(len(data["slots"]))
        ]
        self.shortage = [
            [max(0, c["attendance"] - r["capacity"]) for r in self.rooms]
            for c in self.classes
        ]
        self.eligible = [
            [r for r, shortage in enumerate(row) if shortage == 0] for row in self.shortage
        ]
        self.costs = [
            [self.pair_cost(c, r) for r in self.rooms] for c in self.classes
        ]
        self.penalty = 1 + sum(max(row) for row in self.costs)

    @staticmethod
    def pair_cost(lesson, room):
        surplus = max(0, room["capacity"] - lesson["attendance"])
        distance = abs(room["building"] - lesson["preferred_building"])
        return 2 * surplus + surplus**2 // 8 + 12 * distance

    def violations(self, genome):
        capacity = sum(self.shortage[i][r] > 0 for i, r in enumerate(genome))
        conflicts = 0
        for slot in self.slots:
            occupancy = [0] * len(self.rooms)
            for i in slot:
                room = genome[i]
                conflicts += occupancy[room]
                occupancy[room] += 1
        return capacity, conflicts

    def evaluate(self, genome):
        cost = sum(row[room] for row, room in zip(self.costs, genome))
        capacity, conflicts = self.violations(genome)
        return cost, capacity, conflicts

    def feasible_assignment(self, rng, preferred=None):
        # Larger groups have a subset of the rooms eligible for smaller groups.
        genome = [0] * len(self.classes)
        for slot in self.slots:
            used = set()
            for i in slot:
                candidates = [r for r in self.eligible[i] if r not in used]
                if not candidates:
                    raise ValueError("Нет допустимого назначения аудиторий")
                if preferred is not None and preferred[i] in candidates:
                    genome[i] = preferred[i]
                else:
                    genome[i] = rng.choice(candidates)
                used.add(genome[i])
        return tuple(genome)

    def exact_assignment(self):
        # Независимый ориентир. Алгоритм поиска его не использует.
        genome = [0] * len(self.classes)
        for slot in self.slots:
            candidates = (
                (sum(self.costs[i][r] for i, r in zip(slot, assignment)), assignment)
                for assignment in permutations(range(len(self.rooms)), len(slot))
                if all(self.shortage[i][r] == 0 for i, r in zip(slot, assignment))
            )
            _, best = min(candidates)
            for i, r in zip(slot, best):
                genome[i] = r
        return tuple(genome)


def crossover(first, second, slots, mode, rng):
    child = list(first)
    if mode == "uniform":
        for index in range(len(child)):
            if rng.random() < 0.5:
                child[index] = second[index]
    else:
        for slot in slots:
            if rng.random() < 0.5:
                for index in slot:
                    child[index] = second[index]
    return child


def mutate(child, rooms, probability, rng):
    for i in range(len(child)):
        if rng.random() < probability:
            room = rng.randrange(rooms - 1)
            child[i] = room + (room >= child[i])


def tournament(pool, contenders, rng):
    return min((rng.choice(pool) for _ in range(contenders)), key=lambda item: item[0])[1]


def run_ga(problem, config, constraints, operator, seed):
    rng = Random(seed)
    repair_rng = Random(seed ^ 0xA77)
    size, elite = config["population"], config["elite"]
    rooms, lessons = len(problem.rooms), len(problem.classes)
    history = []

    def evaluate_child(raw):
        if constraints == "repair":
            raw_feasible = problem.violations(raw) == (0, 0)
            genome = problem.feasible_assignment(repair_rng, raw)
            cost, capacity, conflicts = problem.evaluate(genome)
        else:
            genome = tuple(raw)
            cost, capacity, conflicts = problem.evaluate(genome)
            raw_feasible = not (capacity or conflicts)
        violation_count = capacity + conflicts
        fitness = cost + problem.penalty * violation_count
        return fitness, genome, cost, violation_count, raw_feasible

    def add_step(batch, pool):
        best = pool[0]
        history.append((best[2], sum(row[4] for row in batch),
                        sum(row[3] == 0 for row in batch), len(batch)))

    # По одному одинаковому допустимому назначению в каждой стартовой популяции.
    initial = [problem.feasible_assignment(rng)]
    initial.extend(tuple(rng.randrange(rooms) for _ in range(lessons)) for _ in range(size - 1))
    pool = sorted(evaluate_child(genome) for genome in initial)
    add_step(pool, pool)

    for _ in range(config["generations"]):
        batch = []
        for _ in range(size - elite):
            first = tournament(pool, config["tournament"], rng)
            second = tournament(pool, config["tournament"], rng)
            child = (crossover(first, second, problem.slots, operator, rng)
                     if rng.random() < config["crossover_probability"] else list(first))
            mutate(child, rooms, config["mutation_probability"], rng)
            batch.append(evaluate_child(child))
        pool = sorted(pool[:elite] + batch)
        add_step(batch, pool)

    return pool[0][1], history


def run_random(problem, config, seed):
    rng = Random(seed)
    history = []
    best = None
    for step in range(config["generations"] + 1):
        count = config["population"] - (config["elite"] if step else 0)
        for _ in range(count):
            genome = problem.feasible_assignment(rng)
            cost, _, _ = problem.evaluate(genome)
            if best is None or cost < best[0]:
                best = cost, genome
        history.append((best[0], count, count, count))
    return best[1], history

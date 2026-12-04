from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


BASE_PATH = Path(__file__).with_name("knowledge.txt")
IMPLICATIONS = {"mamdani": min, "larsen": lambda a, b: a * b}
METHODS = {
    "k1": "К1 — агрегация отношений до max–min композиции",
    "composition": "К2 — max–min композиция по правилам",
    "truth": "Уровни истинности",
}
AGGREGATIONS = {"max": max, "probor": lambda a, b: a + b - a * b}


def membership(x, triangle):
    a, b, c = triangle
    if x == b:
        return 1.0
    if x <= a or x >= c:
        return 0.0
    if x < b:
        return (x - a) / (b - a)
    return (c - x) / (c - b)


def grid(bounds, step):
    start, end = bounds
    count = math.ceil((end - start) / step)
    return [start + i * (end - start) / count for i in range(count + 1)]


def load_base(path=BASE_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def centroid(points, curve):
    # Trapezoidal quadrature on a uniform grid. The common step cancels.
    weights = [curve[0] / 2, *curve[1:-1], curve[-1] / 2]
    mass = sum(weights)
    return sum(y * w for y, w in zip(points, weights)) / mass if mass else None


def infer(base, system, values, method, implication, aggregation, radius=15):
    model = base["systems"][system]
    inputs = [base["variables"][key] for key in model["inputs"]]
    output = base["variables"][model["output"]]
    if len(values) != len(inputs):
        raise ValueError(f"Ожидается входных значений: {len(inputs)}.")
    for value, variable in zip(values, inputs):
        lo, hi = variable["range"]
        if not math.isfinite(value) or not lo <= value <= hi:
            raise ValueError(f"{variable['name']}: введите число от {lo} до {hi}.")
    if method != "truth" and len(inputs) != 1:
        raise ValueError("Композиционный режим рассчитан на один вход.")
    if not math.isfinite(radius) or radius < 0:
        raise ValueError("Ширина наблюдения должна быть конечной и неотрицательной.")

    step = base["grid"]
    points = grid(output["range"], step)
    operation = IMPLICATIONS[implication]
    combine = AGGREGATIONS[aggregation]
    curve = [0.0] * len(points)
    levels = []

    if method != "truth":
        x0 = values[0]
        xs = grid(inputs[0]["range"], step) if radius else [x0]
        # Include the peak even if the input falls between grid nodes.
        if radius and x0 not in xs:
            xs.append(x0)
        observation = [membership(x, (x0 - radius, x0, x0 + radius)) for x in xs]

    relations = []
    for rule in model["rules"]:
        antecedents = [var["terms"][term] for var, term in zip(inputs, rule["if"], strict=True)]
        consequent = output["terms"][rule["then"]]
        beta = [membership(y, consequent) for y in points]
        if method != "truth":
            antecedent = [membership(x, antecedents[0]) for x in xs]
            overlap = list(zip(observation, antecedent))
            level = max(min(obs, a) for obs, a in overlap)
            if method == "k1":
                relations.append((antecedent, beta))
                levels.append(level)
                continue
            # К2. Сначала композиция для каждого правила.
            contribution = [
                max(min(obs, operation(a, b)) for obs, a in overlap)
                for b in beta
            ]
        else:
            level = min(membership(x, term) for x, term in zip(values, antecedents))
            contribution = [operation(level, b) for b in beta]
        levels.append(level)
        curve = [combine(a, b) for a, b in zip(curve, contribution)]

    if method == "k1":
        # К1. Сначала объединяем отношения в каждой точке (x, y).
        relation = [[0.0] * len(points) for _ in xs]
        for antecedent, beta in relations:
            for x_index, a in enumerate(antecedent):
                relation[x_index] = [
                    combine(value, operation(a, b))
                    for value, b in zip(relation[x_index], beta)
                ]
        curve = [
            max(min(obs, row[y_index]) for obs, row in zip(observation, relation))
            for y_index in range(len(points))
        ]

    return centroid(points, curve), levels, points, curve


def display(base, system, values, method, implication, aggregation, radius):
    score, levels, _, _ = infer(base, system, values, method, implication, aggregation, radius)
    model = base["systems"][system]
    print("\n" + " | ".join(
        f"{base['variables'][key]['name']} = {value:g}" for key, value in zip(model["inputs"], values)
    ))
    print(f"{METHODS[method]} | {implication} | {aggregation}")
    if method != "truth":
        print(f"Полуширина нечёткого наблюдения: {radius:g}")
    label = "Пересечения с наблюдением" if method != "truth" else "Уровни истинности"
    print(label + ": " + ", ".join(f"R{i}={a:.3f}" for i, a in enumerate(levels, 1)))
    print(f"Готовность к публикации: {score:.2f} из 100" if score is not None
          else "Готовность не определена: итоговое множество пусто.")


def show_demo(base, radius):
    print("Часть 1. Один вход — три механизма вывода")
    for method in ("k1", "composition", "truth"):
        display(base, "one", base["systems"]["one"]["demo"], method,
                "mamdani", "max", radius)

    print("\nЧасть 2. Три входа — сравнение двух импликаций")
    for implication in IMPLICATIONS:
        display(base, "three", base["systems"]["three"]["demo"], "truth",
                implication, "max", radius)


def main():
    parser = argparse.ArgumentParser(description="Лабораторная работа № 3. Нечёткий вывод.")
    parser.add_argument("--base", type=Path, default=BASE_PATH, help="текстовая база знаний")
    parser.add_argument("--system", choices=("one", "three"), default="one")
    parser.add_argument("--method", choices=METHODS, default="truth")
    parser.add_argument("--implication", choices=IMPLICATIONS, default="mamdani")
    parser.add_argument("--aggregation", choices=AGGREGATIONS, default="max")
    parser.add_argument("--radius", type=float, default=15, help="полуширина наблюдения")
    parser.add_argument("--values", nargs="+", type=float, help="входные баллы")
    args = parser.parse_args()
    try:
        base = load_base(args.base)
        if args.values is None:
            show_demo(base, args.radius)
        else:
            display(base, args.system, args.values, args.method, args.implication,
                    args.aggregation, args.radius)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(2, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()

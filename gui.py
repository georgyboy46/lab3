import tkinter as tk
from tkinter import ttk

from main import infer, load_base


def main():
    base = load_base()
    root = tk.Tk()
    root.title("Лабораторная № 3 — готовность контента к публикации")
    root.minsize(680, 490)
    panel = ttk.Frame(root, padding=18)
    panel.pack(fill="both", expand=True)
    panel.columnconfigure(1, weight=1)

    def select(row, label, choices):
        ttk.Label(panel, text=label).grid(row=row, column=0, sticky="w", pady=4)
        box = ttk.Combobox(panel, values=list(choices), state="readonly")
        box.grid(row=row, column=1, sticky="ew", padx=(14, 0))
        box.current(0)
        return box

    models = {"Три оценки": "three", "Только текст": "one"}
    methods = {"Уровни истинности": "truth", "К1 — сначала объединить отношения": "k1",
               "К2 — сначала рассчитать каждое правило": "composition"}
    implications = {"Мамдани": "mamdani", "Ларсен": "larsen"}
    aggregations = {"Максимум": "max", "Вероятностное ИЛИ": "probor"}

    model = select(0, "Модель", models)
    entries = []
    for row, (label, value) in enumerate(zip(("Текст", "Картинка", "План публикации"),
                                             base["systems"]["three"]["demo"]), 1):
        ttk.Label(panel, text=f"{label} (0–100)").grid(row=row, column=0, sticky="w", pady=4)
        entry = ttk.Entry(panel)
        entry.insert(0, str(value))
        entry.grid(row=row, column=1, sticky="ew", padx=(14, 0))
        entries.append(entry)
    method = select(4, "Механизм", methods)
    implication = select(5, "Импликация", implications)
    aggregation = select(6, "Агрегация", aggregations)

    result = tk.StringVar(value="Нажми «Рассчитать», чтобы увидеть общий балл.")
    rules = tk.StringVar()

    def update_model(event=None):
        single = models[model.get()] == "one"
        for entry in entries[1:]:
            entry.configure(state="disabled" if single else "normal")
        method.configure(values=list(methods) if single else ["Уровни истинности"])
        if not single:
            method.current(0)
        result.set("Нажми «Рассчитать», чтобы увидеть общий балл.")
        rules.set("")

    def calculate():
        system = models[model.get()]
        used = entries[:1] if system == "one" else entries
        try:
            values = [float(entry.get().strip().replace(",", ".")) for entry in used]
        except ValueError:
            result.set("Введи числовые оценки от 0 до 100.")
            rules.set("")
            return
        try:
            mode = methods[method.get()]
            score, levels, _, _ = infer(base, system, values, mode,
                                         implications[implication.get()], aggregations[aggregation.get()])
        except ValueError as error:
            result.set(str(error))
            rules.set("")
            return
        if score is None:
            result.set("Итоговое множество пусто.")
        else:
            score_text = f"{score:.2f}".replace(".", ",")
            result.set(f"Готовность к публикации — {score_text} из 100")
        label = "Уровни истинности правил" if mode == "truth" else "Пересечения с наблюдением"
        rules.set(label + "\n" + "    ".join(f"R{i}={value:.3f}" for i, value in enumerate(levels, 1)))

    ttk.Button(panel, text="Рассчитать", command=calculate).grid(
        row=7, column=0, columnspan=2, sticky="ew", pady=(14, 12))
    ttk.Label(panel, textvariable=result, font=("Segoe UI", 14, "bold")).grid(
        row=8, column=0, columnspan=2, sticky="w")
    ttk.Label(panel, textvariable=rules, wraplength=610).grid(
        row=9, column=0, columnspan=2, sticky="w", pady=(8, 0))
    model.bind("<<ComboboxSelected>>", update_model)
    root.bind("<Return>", lambda event: calculate())
    update_model()
    root.mainloop()


if __name__ == "__main__":
    main()

import argparse
import csv
from dataclasses import fields

from model import LABELS, METHODS, Params, method_error, solve, summary

NAMES = {
    "population": "Населення", "infected0": "Інфікованих на старті", "r0": "R0",
    "incubation": "Інкубація, днів", "duration": "Хвороба, днів",
    "mortality": "Летальність, %", "vaccination": "Вакцинація, %/день",
    "quarantine_day": "Карантин з дня", "quarantine_eff": "Ефект карантину, %",
    "days": "Період, днів",
}


def save_csv(path, times, states):
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["День"] + LABELS)
        for t, state in zip(times, states):
            writer.writerow([round(t, 3)] + [round(x, 2) for x in state])


def report(p, method, h, times, states):
    lines = [f"{k}: {v:,.0f}".replace(",", " ") for k, v in summary(times, states).items()]
    lines.append(f"Похибка ({method}, h={h}): {method_error(p, method, h):.3g} %")
    return "\n".join(lines)


def run_cli(args):
    p = Params(**{f.name: getattr(args, f.name) for f in fields(Params)})
    method = "Ейлера" if args.method == "euler" else "Рунге-Кутти 4"
    times, states = solve(p, method, args.step)
    print(report(p, method, args.step, times, states))
    if args.output:
        save_csv(args.output, times, states)
        print("Збережено:", args.output)


def daily(values, times):
    """Приріст за добу."""
    return [0.0] + [(values[k] - values[k - 1]) / (times[k] - times[k - 1])
                    for k in range(1, len(values))]


def chart_data(times, states):
    s, e, i, r, d, v = (list(column) for column in zip(*states))
    cases = [sum(x[1:5]) for x in states]  # усі, хто заразився
    onset = [x[2] + x[3] + x[4] for x in states]  # ті, хто захворів
    cfr = [100 * dead / n if n else 0 for dead, n in zip(d, onset)]
    return {
        "sick": ("Хворі зараз", [("Інфіковані", i, "#e03131"), ("Латентні", e, "#f59f00")]),
        "new": ("Нові зараження за добу", [("Заразилися", daily(cases, times), "#d9480f")]),
        "dead": ("Померлі (всього)", [("Померли", d, "#495057")]),
        "daily_dead": ("Смерті за добу", [("Смерті", daily(d, times), "#862e9c")]),
        "cfr": ("Летальність, %", [("Летальність", cfr, "#c2255c")]),
        "people": ("Стан населення", [("Сприйнятливі", s, "#1c7ed6"),
                   ("Одужали", r, "#2f9e44"), ("Вакциновані", v, "#9c36b5")]),
    }


TABS = {"Огляд": ["sick", "people", "new", "cfr"], "Захворюваність": ["sick", "new"],
        "Летальність": ["cfr", "dead", "daily_dead"], "Населення": ["people"]}


def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
    from matplotlib.figure import Figure
    from matplotlib.ticker import EngFormatter
    from locations import LOCATIONS
    from matplotlib import rcParams

    rcParams.update({"font.size": 8, "axes.titlesize": 10, "legend.fontsize": 8})

    bg, ink, accent = "#eef3f7", "#17324d", "#1971c2"
    root = tk.Tk()
    root.title("Чисельне моделювання вірусного захворювання")
    root.geometry("1280x800")
    root.configure(bg=bg)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=bg, foreground=ink, font=("Segoe UI", 10))
    style.configure("TButton", background=accent, foreground="white", padding=7)
    style.map("TButton", background=[("active", "#1864ab")])
    style.configure("TNotebook.Tab", padding=(14, 6))
    style.map("TNotebook.Tab", background=[("selected", "white")])
    style.configure("Card.TLabel", background="white", padding=10, font=("Segoe UI", 11, "bold"))

    panel = ttk.Frame(root, padding=12)
    panel.pack(side="left", fill="y")

    place_box = ttk.LabelFrame(panel, text="Місце", padding=8)
    place_box.pack(fill="x")
    boxes = []
    for title in ("Країна", "Область / місто", "Місто / район", "Район міста"):
        ttk.Label(place_box, text=title).pack(anchor="w")
        box = ttk.Combobox(place_box, state="readonly", width=30)
        box.pack(fill="x", pady=(0, 4))
        boxes.append(box)

    param_box = ttk.LabelFrame(panel, text="Параметри", padding=8)
    param_box.pack(fill="x", pady=8)
    entries = {}
    for row, f in enumerate(fields(Params)):
        ttk.Label(param_box, text=NAMES[f.name]).grid(row=row, column=0, sticky="w")
        entry = ttk.Entry(param_box, width=11)
        entry.insert(0, str(f.default))
        entry.grid(row=row, column=1, sticky="e", pady=1)
        entries[f.name] = entry
    row = len(entries)
    method = tk.StringVar(value="Рунге-Кутти 4")
    step = tk.StringVar(value="0.5")
    for label, var, values in (("Метод", method, list(METHODS)),
                               ("Крок h, днів", step, ["0.1", "0.25", "0.5", "1"])):
        ttk.Label(param_box, text=label).grid(row=row, column=0, sticky="w")
        ttk.Combobox(param_box, textvariable=var, values=values, width=14,
                     state="readonly").grid(row=row, column=1, pady=1)
        row += 1

    main_area = ttk.Frame(root, padding=(0, 12, 12, 12))
    main_area.pack(side="right", fill="both", expand=True)
    cards_frame = ttk.Frame(main_area)
    cards_frame.pack(fill="x")
    cards = []
    for column in range(4):
        card = ttk.Label(cards_frame, style="Card.TLabel", anchor="center", justify="center")
        card.grid(row=0, column=column, sticky="ew", padx=4)
        cards_frame.columnconfigure(column, weight=1)
        cards.append(card)
    info = ttk.Label(main_area)
    info.pack(anchor="w", pady=4)
    tabs = ttk.Notebook(main_area)
    tabs.pack(fill="both", expand=True)
    figures = {}
    for name in TABS:
        frame = ttk.Frame(tabs)
        tabs.add(frame, text=name)
        figure = Figure(dpi=90, layout="constrained")
        canvas = FigureCanvasTkAgg(figure, master=frame)
        NavigationToolbar2Tk(canvas, frame)
        canvas.get_tk_widget().pack(fill="both", expand=True)
        figures[name] = (figure, canvas)
    result = {}

    def calculate():
        try:
            values = {k: float(e.get().replace(",", ".").replace(" ", ""))
                      for k, e in entries.items()}
            values["days"] = int(values["days"])
            p, h = Params(**values), float(step.get())
            times, states = solve(p, method.get(), h)
            error = method_error(p, method.get(), h)
        except (ValueError, OverflowError) as problem:
            messagebox.showerror("Помилка введення", str(problem))
            return
        result.update(times=times, states=states)
        for card, (title, value) in zip(cards, summary(times, states).items()):
            card.config(text=f"{title}\n{value:,.0f}".replace(",", " "))
        place = " → ".join(b.get() for b in boxes if b.get() not in ("", "Уся територія"))
        info.config(text=f"{place}   |   похибка методу: {error:.3g} %")
        data = chart_data(times, states)
        for name, keys in TABS.items():
            figure, canvas = figures[name]
            figure.clear()
            columns = 2 if len(keys) == 4 else 1
            for index, key in enumerate(keys):
                axes = figure.add_subplot(-(-len(keys) // columns), columns, index + 1)
                title, lines = data[key]
                for label, series, color in lines:
                    axes.plot(times, series, label=label, color=color, linewidth=2)
                axes.set_title(title, color=ink)
                axes.set_xlabel("Дні")
                axes.yaxis.set_major_formatter(EngFormatter(sep=""))
                axes.grid(alpha=0.25)
                axes.spines[["top", "right"]].set_visible(False)
                if len(lines) > 1:
                    axes.legend()
            canvas.draw()

    def choose(level):
        """Оновлює нижчі списки та населення після вибору місця."""
        node, population = LOCATIONS, None
        for index, box in enumerate(boxes):
            names = [k for k in node if k != "_"] if isinstance(node, dict) else []
            options = names if index == 0 else (["Уся територія"] + names if names else [])
            box.config(values=options, state="readonly" if options else "disabled")
            if index > level or box.get() not in options:
                box.set(options[0] if options else "")
            node = node.get(box.get()) if box.get() in names else None
            if node is not None:
                population = node["_"] if isinstance(node, dict) else node
        entries["population"].delete(0, "end")
        entries["population"].insert(0, str(population))
        calculate()

    for level, box in enumerate(boxes):
        box.bind("<<ComboboxSelected>>", lambda event, n=level: choose(n))

    def export():
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if path and result:
            try:
                save_csv(path, result["times"], result["states"])
            except OSError as problem:
                messagebox.showerror("Не вдалося зберегти", str(problem))

    ttk.Button(panel, text="Розрахувати", command=calculate).pack(fill="x", pady=2)
    ttk.Button(panel, text="Зберегти CSV", command=export).pack(fill="x")
    choose(0)
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description="Моделювання епідемії (SEIRD)")
    parser.add_argument("--cli", action="store_true", help="режим без вікна")
    for f in fields(Params):
        parser.add_argument("--" + f.name, type=type(f.default) if f.name == "days" else float,
                            default=f.default, help=NAMES[f.name].replace("%", "%%"))
    parser.add_argument("--method", choices=["rk4", "euler"], default="rk4")
    parser.add_argument("--step", type=float, default=0.5)
    parser.add_argument("--output", help="файл CSV (лише з --cli)")
    args = parser.parse_args()
    if args.cli:
        try:
            run_cli(args)
        except (ValueError, OSError) as error:
            parser.error(str(error))
    else:
        run_gui()


if __name__ == "__main__":
    main()

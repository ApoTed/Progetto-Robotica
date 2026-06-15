"""FASE 4 - Analisi di tempo di calcolo e memoria occupata per configurazione.

TEMPO: letto dai CSV gia' prodotti (results/classic_results.csv,
halfsize_results.csv), misurato SENZA tracemalloc (accurato, campione grande).
MEMORIA: misurata con tracemalloc su un insieme rappresentativo (tracemalloc
falsa i tempi, quindi le due misure sono tenute separate).

Produce figure (fig5/fig6) e la tabella results/mem_time.md.
Eseguire con il Python del virtualenv:
  ..\\.venv\\Scripts\\python.exe mem_time_analysis.py
"""

import csv
import glob
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from offline_sim import run_offline

FIG_DIR = "results/figures"
CONFIGS = [("A", "full"), ("B", "full"), ("A", "min"), ("B", "min"), ("C", "-")]
CLASSIC = [
    "bos92.txt", "japan2004.txt", "alljapan-016-1995-exp-fin.txt",
    "Portugal-2025-Final.txt", "uk2025-spring-classic.txt",
    "86.txt", "AAMC18Maze.txt", "alljapan-001-1980.txt",
]


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------- TEMPO (da CSV)
def time_from_csv():
    """Tempo medio (ms) per (size, config, exploration) dai CSV puliti."""
    data = {}
    for path, default_size in [("results/classic_results.csv", "16x16"),
                               ("results/halfsize_results.csv", None)]:
        for r in csv.DictReader(open(path, encoding="utf-8")):
            if r["reached_goal"] != "True":
                continue
            size = default_size or ("32x32" if _num(r["reachable_cells"]) > 300 else "16x16")
            key = (size, r["config"], r["exploration"])
            data.setdefault(key, []).append(_num(r["time_s"]))
    return data


# --------------------------------------------------------- MEMORIA (tracemalloc)
class _Silent:
    def __enter__(self):
        self._old = sys.stderr
        sys.stderr = open(os.devnull, "w")
        return self

    def __exit__(self, *a):
        sys.stderr.close()
        sys.stderr = self._old


def memory_runs():
    files = [os.path.join("..", "mazefiles", "classic", m) for m in CLASSIC]
    files += sorted(glob.glob(os.path.join("..", "mazefiles", "halfsize", "*.txt")))[:8]
    rows = []
    for path in files:
        for cfg, expl in [("A", "full"), ("B", "full"), ("A", "min"),
                          ("B", "min"), ("C", "min")]:
            with _Silent():
                r = run_offline(path, cfg, expl, measure_mem=True)
            if not r["reached_goal"] and cfg != "C":
                continue
            r["size"] = "32x32" if r["reachable_cells"] > 300 else "16x16"
            rows.append(r)
    return rows


# --------------------------------------------------------------------- OUTPUT
def make_table(tdata, mrows):
    lines = ["# Tempo e memoria per configurazione (Fase 4)\n"]
    lines.append("- **Tempo**: medio sui dataset completi (CSV, senza tracemalloc).")
    lines.append("- **Memoria**: picco (tracemalloc) su un insieme rappresentativo.\n")
    lines.append("| size | config | tempo medio (ms) | memoria picco (KB) | lavoro flood | turni speed |")
    lines.append("|---|---|---|---|---|---|")
    for size in ("16x16", "32x32"):
        for cfg, expl in CONFIGS:
            csv_expl = "min" if cfg == "C" else expl
            tkey = (size, cfg, "-" if cfg == "C" else expl)
            ts = tdata.get(tkey, [])
            msel = [r for r in mrows if r["size"] == size and r["config"] == cfg
                    and r["exploration"] == csv_expl]
            if not ts and not msel:
                continue
            t = 1000 * np.mean(ts) if ts else float("nan")
            mem = np.mean([r["peak_mem_kb"] for r in msel]) if msel else float("nan")
            work = np.mean([r["explore_work"] for r in msel if r["explore_work"]]) \
                if any(r["explore_work"] for r in msel) else float("nan")
            st = [r["speed_turns"] for r in msel if r["speed_turns"] not in (None, "")]
            turns = np.mean(st) if st else float("nan")
            lines.append("| {} | {}/{} | {:.2f} | {:.0f} | {:.0f} | {:.1f} |".format(
                size, cfg, expl, t, mem, work, turns))
    out = "\n".join(lines) + "\n"
    open("results/mem_time.md", "w", encoding="utf-8").write(out)
    print(out)


def make_figures(tdata, mrows):
    os.makedirs(FIG_DIR, exist_ok=True)

    # Fig 5: tempo medio per configurazione (barre), 16x16 vs 32x32
    fig, ax = plt.subplots(figsize=(7, 4))
    labels = ["A/full", "B/full", "A/min", "B/min"]
    x = np.arange(len(labels))
    for i, size in enumerate(["16x16", "32x32"]):
        vals = [1000 * np.mean(tdata.get((size, l.split("/")[0], l.split("/")[1]), [float("nan")]))
                for l in labels]
        ax.bar(x + (i - 0.5) * 0.4, vals, 0.4, label=size)
    ax.set_yscale("log")
    ax.set_xticks(x); ax.set_xticklabels(labels)
    ax.set_ylabel("tempo medio (ms, scala log)")
    ax.set_title("Tempo di esecuzione per configurazione")
    ax.legend(title="dimensione")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig5_tempo.png"), dpi=130)
    plt.close(fig)

    # Fig 6: memoria picco per dimensione e configurazione
    fig, ax = plt.subplots(figsize=(7, 4))
    sizes = ["16x16", "32x32"]
    cfgs = [("A", "full"), ("B", "full"), ("C", "min")]
    x = np.arange(len(sizes)); width = 0.25
    for i, (cfg, expl) in enumerate(cfgs):
        vals = [np.mean([r["peak_mem_kb"] for r in mrows if r["size"] == s
                         and r["config"] == cfg and r["exploration"] == expl] or [0])
                for s in sizes]
        ax.bar(x + (i - 1) * width, vals, width, label="{}/{}".format(cfg, expl))
    ax.set_xticks(x); ax.set_xticklabels(sizes)
    ax.set_ylabel("memoria picco (KB)")
    ax.set_title("Memoria occupata per dimensione del labirinto")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig6_memoria.png"), dpi=130)
    plt.close(fig)


def main():
    tdata = time_from_csv()
    mrows = memory_runs()
    make_table(tdata, mrows)
    make_figures(tdata, mrows)
    print("Grafici: {}/fig5_tempo.png, fig6_memoria.png".format(FIG_DIR))


if __name__ == "__main__":
    main()

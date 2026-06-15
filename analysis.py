"""FASE 4 - Analisi dei risultati e generazione di tabelle e grafici.

Legge i CSV prodotti dai test (classic / halfsize / training) e produce:
  - results/figures/*.png  : grafici per i tre confronti;
  - results/summary.md     : tabelle riepilogative in Markdown.

Va eseguito con il Python del virtualenv (pandas + matplotlib):
  ..\\.venv\\Scripts\\python.exe analysis.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DATASETS = {
    "classic": "results/classic_results.csv",
    "halfsize": "results/halfsize_results.csv",
    "training": "results/training_results.csv",
}
FIG_DIR = "results/figures"
NUM_COLS = ["coverage", "coverage_reachable", "reachable_cells", "total_moves",
            "total_turns", "speed_moves", "speed_turns", "explore_work",
            "explore_recomputes", "time_s"]
BOOL_COLS = ["reached_goal", "solvable", "crashed", "has_isolated_cells"]


def load(name, path):
    df = pd.read_csv(path)
    for c in BOOL_COLS:
        df[c] = df[c].astype(str).str.lower().isin(["true", "1"])
    for c in NUM_COLS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["dataset"] = name
    return df


def sub(df, cfg, expl=None):
    d = df[df["config"] == cfg]
    if expl is not None:
        d = d[d["exploration"] == expl]
    return d.set_index("maze")


def merged(df):
    """Una riga per maze risolvibile, con colonne per A/B in full/min."""
    Af, Bf = sub(df, "A", "full"), sub(df, "B", "full")
    Am, Bm = sub(df, "A", "min"), sub(df, "B", "min")
    idx = [m for m in Bf.index if bool(Bf.loc[m, "reached_goal"])
           and bool(Af.loc[m, "reached_goal"])]
    out = pd.DataFrame(index=idx)
    out["Awork"] = Af.loc[idx, "explore_work"]
    out["Bwork"] = Bf.loc[idx, "explore_work"]
    out["Aturns"] = Af.loc[idx, "speed_turns"]
    out["Bturns"] = Bf.loc[idx, "speed_turns"]
    out["Amoves"] = Af.loc[idx, "speed_moves"]
    out["Bmoves"] = Bf.loc[idx, "speed_moves"]
    out["Bturns_min"] = Bm.loc[idx, "speed_turns"]
    out["tot_full"] = Bf.loc[idx, "total_moves"]
    out["tot_min"] = Bm.loc[idx, "total_moves"]
    out["work_ratio"] = out["Awork"] / out["Bwork"]
    out["turns_saved"] = out["Aturns"] - out["Bturns"]
    return out


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    data = {n: load(n, p) for n, p in DATASETS.items()}
    M = {n: merged(df) for n, df in data.items()}

    # ---- Figura 1: Confronto 1 (lavoro flood, A/B) classic vs halfsize ----
    fig, ax = plt.subplots(figsize=(6, 4))
    box = [M["classic"]["work_ratio"].dropna(), M["halfsize"]["work_ratio"].dropna()]
    ax.boxplot(box, tick_labels=["classic 16x16", "halfsize ~32x32"], showfliers=False)
    ax.set_ylabel("rapporto lavoro  classico / incrementale")
    ax.set_title("Confronto 1 - efficienza del ricalcolo flood")
    ax.axhline(1, color="grey", ls="--", lw=0.8)
    for i, b in enumerate(box, 1):
        ax.scatter(np.random.normal(i, 0.04, len(b)), b, s=8, alpha=0.4, color="steelblue")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig1_confronto1_work.png"), dpi=130)
    plt.close(fig)

    # ---- Figura 2: Confronto 2 (turni speed run A vs B) ----
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, name in zip(axes, ["classic", "halfsize"]):
        m = M[name]
        ax.scatter(m["Aturns"], m["Bturns"], s=14, alpha=0.5, color="darkorange")
        lim = [0, max(m["Aturns"].max(), m["Bturns"].max()) + 2]
        ax.plot(lim, lim, "grey", ls="--", lw=0.8)
        ax.set_xlabel("turni speed run - A (greedy)")
        ax.set_ylabel("turni speed run - B (A* costo turni)")
        ax.set_title("Confronto 2 - {}".format(name))
        ax.set_xlim(lim); ax.set_ylim(lim)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig2_confronto2_turns.png"), dpi=130)
    plt.close(fig)

    # ---- Figura 3: Confronto 3a (full vs min) su classic ----
    m = M["classic"]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].scatter(m["Bturns_min"], m["Bturns"], s=14, alpha=0.5, color="seagreen")
    lim = [0, max(m["Bturns_min"].max(), m["Bturns"].max()) + 2]
    axes[0].plot(lim, lim, "grey", ls="--", lw=0.8)
    axes[0].set_xlabel("turni speed run - esplorazione MIN")
    axes[0].set_ylabel("turni speed run - esplorazione FULL")
    axes[0].set_title("Confronto 3a - qualita' speed run")
    axes[0].set_xlim(lim); axes[0].set_ylim(lim)
    axes[1].scatter(m["tot_full"], m["tot_min"], s=14, alpha=0.5, color="seagreen")
    lim2 = [0, m["tot_full"].max() + 20]
    axes[1].plot(lim2, lim2, "grey", ls="--", lw=0.8)
    axes[1].set_xlabel("mosse totali - FULL (overhead)")
    axes[1].set_ylabel("mosse totali - MIN (overhead)")
    axes[1].set_title("Confronto 3a - overhead esplorazione")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig3_confronto3_explore.png"), dpi=130)
    plt.close(fig)

    # ---- Figura 4: Confronto 3b (baseline C) ----
    fig, ax = plt.subplots(figsize=(6, 4))
    names = list(DATASETS)
    rates = []
    for n in names:
        C = sub(data[n], "C")
        rates.append(100.0 * C["reached_goal"].mean())
    ax.bar(names, rates, color="indianred")
    for i, r in enumerate(rates):
        ax.text(i, r + 1, "{:.0f}%".format(r), ha="center")
    ax.set_ylabel("% maze in cui C raggiunge il goal")
    ax.set_title("Confronto 3b - baseline Wall Follower")
    ax.set_ylim(0, 100)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig4_confronto3_baseline.png"), dpi=130)
    plt.close(fig)

    # ---- Tabelle riepilogative ----
    lines = ["# Riepilogo risultati (Fase 4)\n"]
    lines.append("## Panoramica dataset\n")
    lines.append("| dataset | maze | risolvibili | B(full) arriva | C arriva | crash |")
    lines.append("|---|---|---|---|---|---|")
    for n in names:
        df = data[n]
        nm = df["maze"].nunique()
        solv = df[df["config"] == "B"]["solvable"].sum() // 1  # per-maze gia' unico
        solvable = df.groupby("maze")["solvable"].first().sum()
        Bf = sub(df, "B", "full")
        breach = int(Bf["reached_goal"].sum())
        C = sub(df, "C")
        creach = int(C["reached_goal"].sum())
        crash = int(df["crashed"].sum())
        lines.append("| {} | {} | {} | {} | {} | {} |".format(
            n, nm, int(solvable), breach, creach, crash))

    lines.append("\n## Confronto 1 - lavoro di ricalcolo (A classico / B incrementale)\n")
    lines.append("| dataset | work A medio | work B medio | rapporto medio | rapporto max |")
    lines.append("|---|---|---|---|---|")
    for n in names:
        r = M[n]["work_ratio"].dropna()
        if len(r) == 0:
            continue
        lines.append("| {} | {:.0f} | {:.0f} | {:.1f}x | {:.1f}x |".format(
            n, M[n]["Awork"].mean(), M[n]["Bwork"].mean(), r.mean(), r.max()))

    lines.append("\n## Confronto 2 - turni speed run (B vs A, esplorazione full)\n")
    lines.append("| dataset | B meno turni | mai peggiore | turni risparmiati (tot) | max |")
    lines.append("|---|---|---|---|---|")
    for n in names:
        d = M[n]["turns_saved"].dropna()
        if len(d) == 0:
            continue
        better = int((d > 0).sum())
        lines.append("| {} | {}/{} ({:.0%}) | {} | {:.0f} | {:.0f} |".format(
            n, better, len(d), better / len(d),
            "si" if (d < 0).sum() == 0 else "NO", d.sum(), d.max()))

    with open("results/summary.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("Generati grafici in {}/ e tabelle in results/summary.md".format(FIG_DIR))
    print("\n".join(lines))


if __name__ == "__main__":
    main()

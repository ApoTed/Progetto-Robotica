"""FASE 3 - Raccolta automatica delle metriche.

Esegue tutte le combinazioni di configurazione e strategia di esplorazione sui
labirinti selezionati (via offline_sim, che replica l'osservabilita' parziale) e
salva i risultati in results/results.csv per l'analisi della Fase 4.

  - Config A (flood classico) e B (modified + A*): entrambe le esplorazioni full/min.
  - Config C (wall follower, baseline): una sola volta (ignora l'esplorazione).

Uso:  python run_experiments.py
"""

import csv
import os

from offline_sim import run_isolated

MAZE_DIR = os.path.join("..", "mazefiles")

# Selezione dei maze: training semplici + competizione + casi limite (loop).
SELECTED = [
    "training/noloop2.txt",                  # senza loop, semplice
    "training/training-8x8-test2.txt",       # piccolo, B leggermente meglio
    "classic/86.txt",                        # competizione, percorso quasi forzato
    "classic/AAMC18Maze.txt",                # competizione, A == B
    "classic/alljapan-001-1980.txt",         # storico, A == B
    "classic/alljapan-007-1986-fin.txt",     # storico, B leggermente meglio
    "classic/bos92.txt",                     # B molto meglio (-24 turni)
    "classic/japan2004.txt",                 # B molto meglio (-31 turni)
    "classic/Portugal-2025-Final.txt",       # recente, B meglio
    "classic/alljapan-016-1995-exp-fin.txt", # B nettamente meglio (-26 turni)
    "classic/alljapan-013-1992-exp-fin.txt", # B nettamente meglio (-26 turni)
    "classic/uk2025-spring-classic.txt",     # recente, B meglio (-28 turni)
]

FIELDS = ["maze", "config", "exploration", "reached_goal", "coverage",
          "total_moves", "total_turns", "speed_moves", "speed_turns",
          "explore_recomputes", "explore_work", "crashed", "time_s"]

_FMT = "{:<28} {:<3} {:<5} {:>6} {:>6} {:>6} {:>6} {:>9}"


def _print(r):
    print(_FMT.format(
        r["maze"], r["config"], r["exploration"],
        "{:.0%}".format(r["coverage"]), r["total_moves"],
        str(r["speed_moves"]), str(r["speed_turns"]), str(r["explore_work"])))


def main():
    rows = []
    print(_FMT.format("maze", "cfg", "espl", "cov", "totM", "spM", "spT", "floodW"))
    print("-" * 78)
    for rel in SELECTED:
        path = os.path.join(MAZE_DIR, rel)
        if not os.path.exists(path):
            print("MANCANTE:", path)
            continue
        for expl in ("full", "min"):
            for cfg in ("A", "B"):
                r = run_isolated(path, cfg, expl)
                rows.append(r)
                _print(r)
        rc = run_isolated(path, "C", "min")
        rc["exploration"] = "-"
        rows.append(rc)
        _print(rc)

    os.makedirs("results", exist_ok=True)
    out = os.path.join("results", "results.csv")
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k) for k in FIELDS})
    print("\nScritto {} ({} righe).".format(out, len(rows)))


if __name__ == "__main__":
    main()

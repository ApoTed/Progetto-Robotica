"""Test su larga scala: esegue le configurazioni su TUTTI i labirinti classici
(mazefiles/classic) e salva i risultati in results/classic_results.csv.

Per ogni maze:
  - check di RISOLVIBILITA' sulla mappa completa (il goal e' raggiungibile dalla
    partenza?), indipendente dall'agente: serve a distinguere i casi "senza
    soluzione" dai fallimenti dell'agente;
  - esecuzione dell'agente in-processo (osservabilita' parziale) per le config
    A e B (esplorazione full e min) e per la baseline C.

Uso:
  python run_classic.py                       # tutti i maze classici
  python run_classic.py --limit 40            # solo i primi 40 (stima tempi)
  python run_classic.py --dir ../mazefiles/halfsize --out results/halfsize_results.csv
  python run_classic.py --dir ../mazefiles/training --out results/training_results.csv
"""

import csv
import glob
import os
import sys
import time
from collections import deque

from maze import INF
from maze_io import load_maze
from offline_sim import run_offline

CLASSIC_DIR = os.path.join("..", "mazefiles", "classic")
CONFIGS = [("A", "full"), ("B", "full"), ("A", "min"), ("B", "min"), ("C", "min")]

FIELDS = ["maze", "solvable", "config", "exploration", "reached_goal", "coverage",
          "reachable_cells", "unreachable_cells", "has_isolated_cells",
          "coverage_reachable", "total_moves", "total_turns", "speed_moves",
          "speed_turns", "explore_recomputes", "explore_work", "crashed",
          "time_s", "status"]


def is_solvable(true_maze):
    """True se il goal e' raggiungibile dalla partenza (0,0) sulla mappa completa."""
    if not true_maze.goals:
        return False
    seen = set(true_maze.goals)
    queue = deque(true_maze.goals)
    while queue:
        x, y = queue.popleft()
        for nx, ny in true_maze.get_accessible_neighbors(x, y):
            if (nx, ny) not in seen:
                seen.add((nx, ny))
                queue.append((nx, ny))
    return (0, 0) in seen


class _Silent:
    """Sopprime lo stderr (i log per-run) durante il batch."""
    def __enter__(self):
        self._old = sys.stderr
        sys.stderr = open(os.devnull, "w")
        return self

    def __exit__(self, *a):
        sys.stderr.close()
        sys.stderr = self._old


def main(argv):
    limit = None
    if "--limit" in argv:
        limit = int(argv[argv.index("--limit") + 1])
    maze_dir = argv[argv.index("--dir") + 1] if "--dir" in argv else CLASSIC_DIR
    out = (argv[argv.index("--out") + 1] if "--out" in argv
           else os.path.join("results", "classic_results.csv"))

    files = sorted(glob.glob(os.path.join(maze_dir, "*.txt")))
    if limit:
        files = files[:limit]

    rows = []
    n_solvable = 0
    n_unsolvable = 0
    errors = 0
    t0 = time.perf_counter()

    for i, path in enumerate(files):
        name = os.path.basename(path)
        try:
            solvable = is_solvable(load_maze(path))
        except Exception:
            solvable = None
        if solvable:
            n_solvable += 1
        elif solvable is False:
            n_unsolvable += 1

        for cfg, expl in CONFIGS:
            row = {"maze": name, "solvable": solvable, "config": cfg,
                   "exploration": expl, "status": "ok"}
            try:
                with _Silent():
                    r = run_offline(path, cfg, expl)
                row.update(r)
                row["exploration"] = "-" if cfg == "C" else expl
            except Exception as e:
                row["status"] = "error: {}".format(e)[:80]
                errors += 1
            rows.append(row)

        if (i + 1) % 25 == 0:
            dt = time.perf_counter() - t0
            print("  {}/{} maze ({:.1f}s, {:.2f}s/maze)".format(
                i + 1, len(files), dt, dt / (i + 1)))

    elapsed = time.perf_counter() - t0

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow(r)

    # Riepilogo
    print("\n=== Riepilogo ===")
    print("Maze testati      : {}".format(len(files)))
    print("  risolvibili     : {}".format(n_solvable))
    print("  senza soluzione : {}".format(n_unsolvable))
    print("Run totali        : {}  (errori: {})".format(len(rows), errors))
    print("Tempo totale      : {:.1f}s  ({:.2f}s/maze)".format(
        elapsed, elapsed / max(len(files), 1)))

    # Agente vs risolvibilita': raggiunge il goal quando il maze e' risolvibile?
    reach_full_B = sum(1 for r in rows if r["config"] == "B"
                       and r.get("exploration") == "full"
                       and r.get("reached_goal") is True)
    solv_fail = [r["maze"] for r in rows if r["config"] == "B"
                 and r.get("exploration") == "full"
                 and r.get("solvable") is True and r.get("reached_goal") is not True]
    print("B(full) raggiunge il goal: {}/{} maze risolvibili".format(
        reach_full_B, n_solvable))
    if solv_fail:
        print("  ATTENZIONE - risolvibili ma falliti da B(full): {}".format(solv_fail[:20]))
    print("\nScritto {}".format(out))


if __name__ == "__main__":
    main(sys.argv[1:])

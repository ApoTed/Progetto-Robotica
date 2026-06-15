"""Simulatore OFFLINE: esegue una configurazione del solver su un file maze,
replicando l'osservabilita' parziale (il robot scopre i muri solo sensando),
e restituisce le metriche. Riusa il codice reale (mouse.py, solver.py) tramite
il finto modulo API definito in sim_api.py.

Uso da CLI:
  python offline_sim.py mazefiles/classic/bos92.txt A B C
"""

import json
import os
import sys
import time
from collections import deque

from maze_io import load_maze


def _reachable_from_start(true_maze):
    """Numero di celle raggiungibili dalla partenza (0,0) sulla mappa completa.
    Misura quante celle l'agente POTREBBE al massimo visitare: se e' minore del
    totale, il labirinto contiene celle isolate (copertura 100% impossibile)."""
    seen = {(0, 0)}
    queue = deque([(0, 0)])
    while queue:
        x, y = queue.popleft()
        for nx, ny in true_maze.get_accessible_neighbors(x, y):
            if (nx, ny) not in seen:
                seen.add((nx, ny))
                queue.append((nx, ny))
    return len(seen)


def run_offline(maze_file, config, exploration="full", measure_mem=False):
    """Esegue la configurazione su un labirinto e ritorna un dizionario di
    metriche. NB: manipola sys.modules per agganciare il finto API, quindi va
    chiamata una volta per processo/run in modo isolato.
    Con measure_mem=True misura anche il picco di memoria (tracemalloc) delle
    strutture dell'agente (mappa, distanze, ricerca)."""
    true_maze = load_maze(maze_file)

    import sim_api
    sim_api.ENV = sim_api.Env(true_maze)
    sys.modules["API"] = sim_api

    # Re-import "pulito" dei moduli che dipendono da API.
    for name in list(sys.modules):
        if name in ("mouse", "solver") or name.startswith("algorithms"):
            del sys.modules[name]
    import mouse as mouse_mod
    import solver as solver_mod

    peak_mem_kb = None
    if measure_mem:
        import tracemalloc
        tracemalloc.start()

    robot = mouse_mod.Mouse()
    robot.maze.goals = set(true_maze.goals)  # allinea i goal a quelli del file

    t0 = time.perf_counter()
    solver_mod.run_config(robot, config, exploration)
    elapsed = time.perf_counter() - t0

    if measure_mem:
        import tracemalloc
        peak_mem_kb = round(tracemalloc.get_traced_memory()[1] / 1024.0, 1)
        tracemalloc.stop()

    env = sim_api.ENV
    sr = _speed_run_metrics(env.events)
    reached_goal = (env.x, env.y) in robot.maze.goals

    # Metriche di raggiungibilita' (solo misura, nessuna modifica all'agente).
    total_cells = true_maze.width * true_maze.height
    reachable = _reachable_from_start(true_maze)
    visited = sum(row.count(True) for row in robot.maze.visited)

    return {
        "maze": os.path.basename(maze_file),
        "config": config,
        "exploration": exploration,
        "reached_goal": reached_goal,
        "coverage": round(robot.maze.coverage(), 4),
        "reachable_cells": reachable,
        "unreachable_cells": total_cells - reachable,
        "has_isolated_cells": reachable < total_cells,
        "coverage_reachable": round(visited / reachable, 4) if reachable else None,
        "total_moves": env.total_moves,
        "total_turns": env.total_turns,
        "speed_moves": sr[0] if sr else None,
        "speed_turns": sr[1] if sr else None,
        # Confronto 1: lavoro di ricalcolo del flood durante l'esplorazione.
        "explore_recomputes": getattr(robot, "explore_recomputes", None),
        "explore_work": getattr(robot, "explore_work", None),
        "crashed": env.crashed,
        "time_s": round(elapsed, 5),
        "peak_mem_kb": peak_mem_kb,
    }


def _speed_run_metrics(events):
    """Estrae mosse e turni dell'ultima 'run' (lo speed run): la finestra di
    eventi successiva all'ultimo ritorno nella cella di partenza (0,0)."""
    last_start = None
    for i, e in enumerate(events):
        if e[0] == "move" and e[1] == 0 and e[2] == 0:
            last_start = i
    if last_start is None:
        return None
    seg = events[last_start + 1:]
    moves = sum(1 for e in seg if e[0] == "move")
    turns = sum(1 for e in seg if e[0] == "turn")
    return moves, turns


_HEADER = "{:<6} {:>5} {:>9} {:>10} {:>11} {:>11} {:>11} {:>7}"


def run_isolated(maze_file, config, exploration):
    """Esegue una singola run in un sottoprocesso pulito (isola sys.modules) e
    ritorna il dizionario di metriche."""
    import subprocess
    out = subprocess.run(
        [sys.executable, __file__, "--single", maze_file, config, exploration],
        capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(out.stderr)
    return json.loads(out.stdout)


def main(argv):
    if not argv:
        print("Uso: python offline_sim.py <maze_file> [full|min] [A B C ...]")
        return
    maze_file = argv[0]
    rest = argv[1:]
    explorations = ["full", "min"]
    if rest and rest[0] in ("full", "min"):
        explorations = [rest[0]]
        rest = rest[1:]
    configs = rest or ["A", "B", "C"]

    print(_HEADER.format("config", "espl", "coverage", "tot_mosse",
                         "speed_mosse", "speed_turni", "flood_work", "crash"))
    print("-" * 80)
    for expl in explorations:
        for cfg in configs:
            r = run_isolated(maze_file, cfg, expl)
            print(_HEADER.format(
                r["config"], r["exploration"], "{:.1%}".format(r["coverage"]),
                r["total_moves"], str(r["speed_moves"]), str(r["speed_turns"]),
                str(r["explore_work"]), str(r["crashed"])))


if __name__ == "__main__":
    if len(sys.argv) >= 5 and sys.argv[1] == "--single":
        r = run_offline(sys.argv[2], sys.argv[3], sys.argv[4])
        print(json.dumps(r))
    else:
        main(sys.argv[1:])

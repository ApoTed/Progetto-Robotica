"""Analisi offline della qualita' dello speed run: confronta, su mappa COMPLETA,
il percorso scelto dalla configurazione A (greedy sul flood fill) e da quella B
(A* con costo dei turni). Non avvia il simulatore.

Per ogni maze stampa: lunghezza del percorso (in celle) e numero di rotazioni
di 90 gradi, per A e per B. La differenza interessante e' nei TURNI.

Uso:
  python analyze_paths.py mazefiles/training/test-zigzag-b.txt [altri.txt ...]
  python analyze_paths.py            # usa un set di default
"""

import glob
import os
import sys

from maze import INF, DELTA, DIRECTIONS
from maze_io import load_maze
from algorithms.flood_fill import ClassicFloodFill
from algorithms.astar import astar, _turn_count

START = (0, 0)
START_HEADING = "N"


def _dir_between(a, b):
    d = (b[0] - a[0], b[1] - a[1])
    for name, delta in DELTA.items():
        if delta == d:
            return name
    raise ValueError("celle non adiacenti")


def greedy_flood_path(maze):
    """Percorso della config A: ad ogni passo va al vicino con distanza minima,
    preferendo proseguire dritto a parita' di distanza (come navigate())."""
    ff = ClassicFloodFill(maze)
    ff.set_goals(maze.goals)
    ff.update()
    x, y = START
    heading = START_HEADING
    path = [(x, y)]
    for _ in range(maze.width * maze.height):
        if (x, y) in maze.goals:
            return path
        nbrs = maze.get_accessible_neighbors(x, y)
        best = min((ff.distance(nx, ny) for nx, ny in nbrs), default=INF)
        if best >= INF:
            return None
        cands = [(nx, ny) for nx, ny in nbrs if ff.distance(nx, ny) == best]
        dx, dy = DELTA[heading]
        straight = (x + dx, y + dy)
        nxt = straight if straight in cands else cands[0]
        heading = _dir_between((x, y), nxt)
        x, y = nxt
        path.append((x, y))
    return None


def count_turns(path):
    heading = START_HEADING
    turns = 0
    for a, b in zip(path, path[1:]):
        d = _dir_between(a, b)
        turns += _turn_count(heading, d)
        heading = d
    return turns


def analyze(path_file):
    maze = load_maze(path_file)
    a_path = greedy_flood_path(maze)
    b_path = astar(maze, START, START_HEADING, maze.goals)
    if a_path is None or b_path is None:
        return None
    a_moves, a_turns = len(a_path) - 1, count_turns(a_path)
    b_moves, b_turns = len(b_path) - 1, count_turns(b_path)
    return {
        "maze": os.path.basename(path_file),
        "a_moves": a_moves, "a_turns": a_turns,
        "b_moves": b_moves, "b_turns": b_turns,
        "turns_saved": a_turns - b_turns,
        "moves_diff": b_moves - a_moves,
    }


def main(files):
    print("{:<28} {:>7} {:>7} | {:>7} {:>7} | {:>10} {:>10}".format(
        "maze", "A_mosse", "A_turni", "B_mosse", "B_turni", "turni_ris", "mosse_+"))
    print("-" * 92)
    diff_count = 0
    for f in files:
        try:
            r = analyze(f)
        except Exception as e:
            print("{:<28} ERRORE: {}".format(os.path.basename(f), e))
            continue
        if r is None:
            print("{:<28} (goal irraggiungibile)".format(os.path.basename(f)))
            continue
        flag = "  <-- B meglio" if r["turns_saved"] > 0 else ""
        if r["turns_saved"] != 0 or r["moves_diff"] != 0:
            diff_count += 1
        print("{maze:<28} {a_moves:>7} {a_turns:>7} | {b_moves:>7} {b_turns:>7} | "
              "{turns_saved:>10} {moves_diff:>10}".format(**r) + flag)
    print("-" * 92)
    print("Maze con differenza A vs B: {}/{}".format(diff_count, len(files)))


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        args = sorted(glob.glob("../mazefiles/training/*.txt"))
    main(args)

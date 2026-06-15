"""Test offline degli algoritmi (non richiede il simulatore mms).

Verifica:
  1. che il Modified Flood Fill incrementale produca SEMPRE le stesse distanze
     della BFS completa (Flood Fill classico), anche quando l'aggiunta di muri
     isola intere regioni dal goal;
  2. che A* trovi un percorso valido dalla partenza al goal.

Esecuzione:  python test_offline.py
"""

import random

from maze import Maze, DIRECTIONS
from algorithms.flood_fill import ClassicFloodFill
from algorithms.mod_flood_fill import ModifiedFloodFill
from algorithms.astar import astar


def _add_wall(maze, x, y, d):
    """Aggiunge un muro e ritorna le celle impattate (cella + vicino)."""
    maze.add_wall(x, y, d)
    changed = [(x, y)]
    nx, ny = maze.neighbor(x, y, d)
    if maze.in_bounds(nx, ny):
        changed.append((nx, ny))
    return changed


def test_modified_equals_classic(trials=30, walls_per_trial=200, size=16, seed=1):
    random.seed(seed)
    for trial in range(trials):
        maze = Maze(size, size)
        classic = ClassicFloodFill(maze)
        classic.set_goals(maze.goals)
        classic.update()
        mod = ModifiedFloodFill(maze)
        mod.set_goals(maze.goals)

        for _ in range(walls_per_trial):
            x, y = random.randrange(size), random.randrange(size)
            d = random.choice(DIRECTIONS)
            if maze.has_wall(x, y, d):
                continue
            changed = _add_wall(maze, x, y, d)
            mod.update(changed)
            classic.update()
            for xx in range(size):
                for yy in range(size):
                    if classic.dist[xx][yy] != mod.dist[xx][yy]:
                        raise AssertionError(
                            "Trial {} cella ({},{}): classic={} mod={}".format(
                                trial, xx, yy, classic.dist[xx][yy], mod.dist[xx][yy]))
    print("OK  modified == classic  ({} maze x {} muri)".format(trials, walls_per_trial))


def test_isolation():
    """Isola completamente una cella dal goal: entrambi gli algoritmi devono
    riportare distanza infinita per quella cella."""
    maze = Maze(16, 16)
    classic = ClassicFloodFill(maze); classic.set_goals(maze.goals)
    mod = ModifiedFloodFill(maze); mod.set_goals(maze.goals)
    # muriamo tutti e quattro i lati della cella (3,3)
    for d in DIRECTIONS:
        mod.update(_add_wall(maze, 3, 3, d))
        classic.update()
    assert classic.dist[3][3] == mod.dist[3][3], (classic.dist[3][3], mod.dist[3][3])
    assert mod.dist[3][3] >= 10 ** 9, "la cella isolata dovrebbe avere distanza infinita"
    print("OK  isolamento cella  (distanza infinita coerente)")


def test_astar_path():
    maze = Maze(16, 16)
    path = astar(maze, (0, 0), "N", maze.goals)
    assert path is not None, "A* dovrebbe trovare un percorso su maze vuoto"
    assert path[0] == (0, 0) and path[-1] in maze.goals
    # le celle consecutive devono essere adiacenti
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        assert abs(ax - bx) + abs(ay - by) == 1, "celle non adiacenti nel percorso"
    print("OK  A* percorso valido  (lunghezza {}, arrivo {})".format(len(path), path[-1]))


if __name__ == "__main__":
    test_modified_equals_classic()
    test_isolation()
    test_astar_path()
    print("=== TUTTI I TEST SUPERATI ===")

"""A* per lo speed run, con costo dei turni.

Lavora sulla mappa gia' nota (al termine dell'esplorazione) e cerca il percorso
di costo minimo dalla partenza al goal. Lo stato di ricerca include
l'orientamento del mouse, cosi' il costo puo' penalizzare le rotazioni:
  - avanzare di una cella senza ruotare costa 1;
  - una rotazione di 90 gradi aggiunge `turn_penalty` (default 0.5 -> costo 1.5);
  - un'inversione (180 gradi) corrisponde a due rotazioni (costo 2.0).
L'euristica e' la distanza di Manhattan dal goal piu' vicino (ammissibile, dato
che ogni passo costa almeno 1).
"""

import heapq

from maze import DIRECTIONS, DELTA, INF

_ORDER = {"N": 0, "E": 1, "S": 2, "W": 3}


def _turn_count(a, b):
    """Numero di rotazioni di 90 gradi per passare dalla direzione a alla b."""
    diff = abs(_ORDER[a] - _ORDER[b]) % 4
    return min(diff, 4 - diff)


def astar(maze, start, start_heading, goals, turn_penalty=0.5):
    """Ritorna il percorso ottimale (lista di celle, partenza inclusa) oppure
    None se il goal non e' raggiungibile sulla mappa nota."""
    goals = set(goals)

    def h(x, y):
        return min(abs(x - gx) + abs(y - gy) for gx, gy in goals)

    start_state = (start[0], start[1], start_heading)
    g = {start_state: 0.0}
    came = {}
    open_heap = [(h(start[0], start[1]), 0.0, start_state)]

    while open_heap:
        _, gc, state = heapq.heappop(open_heap)
        x, y, hd = state
        if (x, y) in goals:
            return _reconstruct(came, state, start_state)
        if gc > g.get(state, INF):
            continue  # voce obsoleta nella coda
        for d in DIRECTIONS:
            if maze.has_wall(x, y, d):
                continue
            dx, dy = DELTA[d]
            nx, ny = x + dx, y + dy
            if not maze.in_bounds(nx, ny):
                continue
            step_cost = 1.0 + turn_penalty * _turn_count(hd, d)
            ns = (nx, ny, d)
            ng = gc + step_cost
            if ng < g.get(ns, INF):
                g[ns] = ng
                came[ns] = state
                heapq.heappush(open_heap, (ng + h(nx, ny), ng, ns))
    return None


def _reconstruct(came, state, start_state):
    cells = [(state[0], state[1])]
    while state != start_state:
        state = came[state]
        cells.append((state[0], state[1]))
    cells.reverse()
    return cells


def follow_path(mouse, path):
    """Esegue fisicamente il percorso (lista di celle, partenza inclusa)."""
    for nx, ny in path[1:]:
        mouse.move_to(nx, ny)

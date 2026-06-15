"""Modified Flood Fill (aggiornamento incrementale).

Mantiene le distanze dal goal e, quando vengono scoperti nuovi muri, aggiorna
solo le celle effettivamente impattate invece di ricalcolare l'intero labirinto.
Il criterio e' la "consistenza": una cella e' consistente se la sua distanza
coincide con (minimo delle distanze dei vicini accessibili) + 1, oppure e' 0 se
e' un goal. Quando un nuovo muro rende una cella inconsistente, la correzione si
propaga solo finche' restano celle inconsistenti.

Poiche' durante l'esplorazione i muri vengono solo aggiunti (mai rimossi), le
distanze possono unicamente aumentare. L'aggiornamento avviene in due passi:
  1. RESET: si azzerano (a infinito) le celle che, perso il muro, non hanno piu'
     un "padre" valido (un vicino accessibile a distanza-1); il reset si propaga
     ai figli che dipendevano da loro;
  2. RICALCOLO: si ricalcolano le sole celle resettate con un Dijkstra a pesi
     unitari, partendo dalla frontiera di celle ancora a distanza finita.
Questo schema tocca solo la regione effettivamente impattata, termina sempre
(niente "count-to-infinity" se una zona resta isolata dal goal) e produce lo
stesso risultato della BFS completa (verificato nei test offline).
"""

import heapq
from collections import deque

from maze import INF


class ModifiedFloodFill:
    """Mappa delle distanze dal goal aggiornata in modo incrementale."""

    name = "mod_flood_fill"

    def __init__(self, maze):
        self.maze = maze
        self.dist = [[INF] * maze.height for _ in range(maze.width)]
        self.goals = set()
        # Strumentazione per il Confronto 1.
        self.recomputes = 0   # quante volte update() ha effettuato lavoro
        self.work = 0         # numero totale di scritture di distanza (lavoro)

    def set_goals(self, goals):
        """Cambiare i goal richiede una re-inizializzazione completa."""
        self.goals = set(goals)
        self._full_bfs()

    def update(self, changed_cells):
        """Aggiorna le distanze dopo l'aggiunta di muri nelle celle indicate.
        Vedi il docstring del modulo per i due passi (reset + ricalcolo)."""
        if not changed_cells:
            return

        # --- Passo 1: reset della regione che ha perso il percorso ottimale ---
        reset_set = set()
        stack = []
        for x, y in changed_cells:
            if self.dist[x][y] < INF and not self._has_valid_parent(x, y):
                reset_set.add((x, y))
                stack.append((x, y))
        while stack:
            x, y = stack.pop()
            old = self.dist[x][y]
            self.dist[x][y] = INF
            self.work += 1
            # I figli che dipendevano da questa cella (dist == old+1) potrebbero
            # ora essere rimasti senza padre: in tal caso vanno resettati anch'essi.
            for nx, ny in self.maze.get_accessible_neighbors(x, y):
                if (nx, ny) in reset_set:
                    continue
                if self.dist[nx][ny] == old + 1 and not self._has_valid_parent(nx, ny):
                    reset_set.add((nx, ny))
                    stack.append((nx, ny))

        if not reset_set:
            return

        self.recomputes += 1
        # --- Passo 2: ricalcolo (Dijkstra) delle celle resettate dalla frontiera ---
        heap = []
        for x, y in reset_set:
            best = INF
            for nx, ny in self.maze.get_accessible_neighbors(x, y):
                if self.dist[nx][ny] < INF:
                    best = min(best, self.dist[nx][ny] + 1)
            self.dist[x][y] = best
            self.work += 1
            if best < INF:
                heapq.heappush(heap, (best, x, y))
        while heap:
            d, x, y = heapq.heappop(heap)
            if d > self.dist[x][y]:
                continue
            for nx, ny in self.maze.get_accessible_neighbors(x, y):
                nd = d + 1
                if nd < self.dist[nx][ny]:
                    self.dist[nx][ny] = nd
                    self.work += 1
                    heapq.heappush(heap, (nd, nx, ny))

    def distance(self, x, y):
        return self.dist[x][y]

    # ------------------------------------------------------------- interno
    def _has_valid_parent(self, x, y):
        """True se la cella e' un goal oppure ha un vicino accessibile a
        distanza-1 (cioe' un percorso valido verso il goal)."""
        if (x, y) in self.goals:
            return True
        d = self.dist[x][y]
        if d >= INF:
            return False
        for nx, ny in self.maze.get_accessible_neighbors(x, y):
            if self.dist[nx][ny] == d - 1:
                return True
        return False

    def _full_bfs(self):
        self.recomputes += 1
        for x in range(self.maze.width):
            for y in range(self.maze.height):
                self.dist[x][y] = INF
                self.work += 1
        queue = deque()
        for gx, gy in self.goals:
            self.dist[gx][gy] = 0
            queue.append((gx, gy))
        while queue:
            x, y = queue.popleft()
            for nx, ny in self.maze.get_accessible_neighbors(x, y):
                if self.dist[nx][ny] == INF:
                    self.dist[nx][ny] = self.dist[x][y] + 1
                    self.work += 1
                    queue.append((nx, ny))

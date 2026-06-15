"""Flood Fill classico.

Ad ogni aggiornamento ricalcola da zero le distanze di tutte le celle dal goal
con una visita in ampiezza (BFS) completa. Semplice e corretto, ma ripete il
lavoro su tutte le 256 celle anche quando viene scoperto un solo muro.
"""

from collections import deque

from maze import INF


class ClassicFloodFill:
    """Mappa delle distanze dal goal calcolata con BFS completa."""

    name = "flood_fill"

    def __init__(self, maze):
        self.maze = maze
        self.dist = [[INF] * maze.height for _ in range(maze.width)]
        self.goals = set()
        # Strumentazione per il Confronto 1.
        self.recomputes = 0   # quante volte e' stato lanciato un ricalcolo
        self.work = 0         # numero totale di scritture di distanza (lavoro)

    def set_goals(self, goals):
        self.goals = set(goals)

    def update(self, changed_cells=None):
        """Ricalcolo completo: il flood fill classico ignora quali celle sono
        cambiate e rifa' sempre la BFS dall'intero insieme di goal."""
        self.recomputes += 1
        self._full_bfs()

    def distance(self, x, y):
        return self.dist[x][y]

    # ------------------------------------------------------------- interno
    def _full_bfs(self):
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

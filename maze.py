"""Rappresentazione interna del labirinto Micromouse.

Sistema di coordinate (coerente con il simulatore mms):
  - x = colonna, cresce verso EST;
  - y = riga, cresce verso NORD;
  - la cella (0, 0) e' l'angolo in basso a sinistra (partenza del mouse).

La classe non interagisce con il simulatore: e' una struttura dati pura,
testabile in isolamento. L'aggiornamento avviene a partire dalle osservazioni
fornite dal robot (vedi mouse.py).
"""

# Direzioni cardinali e relativo spostamento (dx, dy) sulla griglia.
DIRECTIONS = ("N", "E", "S", "W")
DELTA = {"N": (0, 1), "E": (1, 0), "S": (0, -1), "W": (-1, 0)}
OPPOSITE = {"N": "S", "E": "W", "S": "N", "W": "E"}

# Valore convenzionale di "distanza infinita" (cella irraggiungibile / non calcolata).
INF = 10 ** 9


class Maze:
    """Mappa interna del labirinto: pareti note, celle visitate e zona obiettivo."""

    def __init__(self, width=16, height=16, goals=None):
        self.width = width
        self.height = height
        # walls[x][y] = insieme delle direzioni in cui (x, y) ha un muro noto.
        self.walls = [[set() for _ in range(height)] for _ in range(width)]
        # visited[x][y] = True se il robot ha gia' attraversato la cella.
        self.visited = [[False] * height for _ in range(width)]
        # Zona obiettivo: di default le celle centrali del labirinto.
        self.goals = set(goals) if goals is not None else self._default_goals()
        # I bordi esterni del labirinto sono sempre pareti: registriamoli subito.
        self._add_border_walls()

    # ----------------------------------------------------------------- setup
    def _default_goals(self):
        """Zona obiettivo centrale: blocco 2x2 per lati pari, cella singola per
        lati dispari (es. 16x16 -> {(7,7),(7,8),(8,7),(8,8)})."""
        cx, cy = (self.width - 1) // 2, (self.height - 1) // 2
        gx = {cx} if self.width % 2 else {cx, cx + 1}
        gy = {cy} if self.height % 2 else {cy, cy + 1}
        return {(x, y) for x in gx for y in gy}

    def _add_border_walls(self):
        for x in range(self.width):
            self.walls[x][self.height - 1].add("N")
            self.walls[x][0].add("S")
        for y in range(self.height):
            self.walls[0][y].add("W")
            self.walls[self.width - 1][y].add("E")

    # ------------------------------------------------------------- geometria
    def in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def neighbor(self, x, y, direction):
        dx, dy = DELTA[direction]
        return x + dx, y + dy

    # --------------------------------------------------------------- pareti
    def add_wall(self, x, y, direction):
        """Registra un muro sul lato `direction` di (x, y) e, specularmente,
        sul lato opposto della cella adiacente (le pareti sono condivise)."""
        self.walls[x][y].add(direction)
        nx, ny = self.neighbor(x, y, direction)
        if self.in_bounds(nx, ny):
            self.walls[nx][ny].add(OPPOSITE[direction])

    def has_wall(self, x, y, direction):
        return direction in self.walls[x][y]

    def get_accessible_neighbors(self, x, y):
        """Celle adiacenti raggiungibili: nessun muro noto e dentro i bordi."""
        result = []
        for d in DIRECTIONS:
            if self.has_wall(x, y, d):
                continue
            nx, ny = self.neighbor(x, y, d)
            if self.in_bounds(nx, ny):
                result.append((nx, ny))
        return result

    # ----------------------------------------------------------------- stato
    def mark_visited(self, x, y):
        self.visited[x][y] = True

    def is_goal(self, x, y):
        return (x, y) in self.goals

    def coverage(self):
        """Frazione di celle visitate sul totale (in [0, 1])."""
        seen = sum(row.count(True) for row in self.visited)
        return seen / (self.width * self.height)

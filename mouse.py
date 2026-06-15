"""Logica del robot Micromouse: stato (posizione e orientamento) e movimento,
costruita sopra il wrapper `API` del simulatore mms.

Tutte le interazioni con il simulatore passano da questa classe, in modo che
gli algoritmi (flood fill, A*, ...) lavorino su un'astrazione di alto livello
(`sense`, `move_to`, ...) senza preoccuparsi del protocollo testuale.
"""

import sys

import API
from maze import Maze, DELTA, INF

# Codici colore del simulatore usati per la visualizzazione di debug.
COLOR_START = "G"     # verde: cella di partenza
COLOR_GOAL = "Y"      # giallo: zona obiettivo
COLOR_VISITED = "b"   # blu: celle attraversate

# Rotazioni di 90 gradi: direzione corrente -> nuova direzione.
_RIGHT = {"N": "E", "E": "S", "S": "W", "W": "N"}
_LEFT = {"N": "W", "W": "S", "S": "E", "E": "N"}


def log(message):
    """Logging su stderr: stdout e' riservato al protocollo del simulatore."""
    sys.stderr.write("{}\n".format(message))
    sys.stderr.flush()


class Mouse:
    """Robot con posizione, orientamento e mappa interna del labirinto."""

    def __init__(self, maze=None):
        # Le dimensioni reali del labirinto sono fornite dal simulatore.
        width = API.mazeWidth()
        height = API.mazeHeight()
        self.maze = maze if maze is not None else Maze(width, height)
        self.x = 0
        self.y = 0
        self.heading = "N"   # il mouse parte nell'angolo (0,0) rivolto a Nord
        self.maze.mark_visited(0, 0)
        self._draw_static()

    # ------------------------------------------------------- visualizzazione
    def _draw_static(self):
        API.setColor(0, 0, COLOR_START)
        for gx, gy in self.maze.goals:
            API.setColor(gx, gy, COLOR_GOAL)

    def show_distances(self, distances):
        """Mostra nelle celle la distanza calcolata (utile per il debug del
        flood fill). `distances` e' una matrice width x height."""
        for x in range(self.maze.width):
            for y in range(self.maze.height):
                d = distances[x][y]
                API.setText(x, y, str(d) if d < INF else "inf")

    # --------------------------------------------------------------- sensori
    def sense(self):
        """Legge i sensori di parete (fronte/destra/sinistra) e aggiorna la
        mappa interna. Ritorna le direzioni assolute in cui c'e' un muro."""
        detected = []
        if API.wallFront():
            detected.append(self.heading)
        if API.wallRight():
            detected.append(_RIGHT[self.heading])
        if API.wallLeft():
            detected.append(_LEFT[self.heading])
        for d in detected:
            self.maze.add_wall(self.x, self.y, d)
            API.setWall(self.x, self.y, d.lower())
        return detected

    # comodita': lettura delle pareti dalla mappa interna (dopo sense())
    def wall_front(self):
        return self.maze.has_wall(self.x, self.y, self.heading)

    def wall_left(self):
        return self.maze.has_wall(self.x, self.y, _LEFT[self.heading])

    def wall_right(self):
        return self.maze.has_wall(self.x, self.y, _RIGHT[self.heading])

    # ------------------------------------------------------------- movimento
    def turn_right(self):
        API.turnRight()
        self.heading = _RIGHT[self.heading]

    def turn_left(self):
        API.turnLeft()
        self.heading = _LEFT[self.heading]

    def move_forward(self):
        """Avanza di una cella nella direzione corrente, aggiornando lo stato.
        Puo' sollevare API.MouseCrashedError se l'algoritmo sbaglia."""
        API.moveForward()
        dx, dy = DELTA[self.heading]
        self.x += dx
        self.y += dy
        self.maze.mark_visited(self.x, self.y)
        if (self.x, self.y) != (0, 0) and not self.maze.is_goal(self.x, self.y):
            API.setColor(self.x, self.y, COLOR_VISITED)

    def face(self, target):
        """Ruota sul posto fino a essere rivolto verso `target` (N/E/S/W),
        scegliendo il numero minimo di rotazioni."""
        if target == self.heading:
            return
        if _RIGHT[self.heading] == target:
            self.turn_right()
        elif _LEFT[self.heading] == target:
            self.turn_left()
        else:  # direzione opposta: due rotazioni (verso indifferente)
            self.turn_right()
            self.turn_right()

    def move_to(self, nx, ny):
        """Si sposta nella cella adiacente (nx, ny): si orienta e avanza.
        Presuppone che (nx, ny) sia adiacente e accessibile."""
        dx, dy = nx - self.x, ny - self.y
        target = None
        for d, delta in DELTA.items():
            if delta == (dx, dy):
                target = d
                break
        if target is None:
            raise ValueError(
                "Cella ({},{}) non adiacente a ({},{})".format(nx, ny, self.x, self.y)
            )
        self.face(target)
        self.move_forward()

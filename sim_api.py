"""Finto modulo `API` per la simulazione OFFLINE (senza il simulatore mms).

Espone le stesse funzioni del wrapper API ufficiale, ma le risposte ai sensori
provengono da un labirinto "vero" completo (Env.true), mentre il movimento
aggiorna la posizione reale e registra gli eventi per il calcolo delle metriche.
Installando questo modulo come `API` in sys.modules, il codice di mouse.py e
solver.py gira identico a come girerebbe nel simulatore.
"""

from maze import DELTA, OPPOSITE

_RIGHT = {"N": "E", "E": "S", "S": "W", "W": "N"}
_LEFT = {"N": "W", "W": "S", "S": "E", "E": "N"}


class MouseCrashedError(Exception):
    pass


class Env:
    def __init__(self, true_maze):
        self.true = true_maze
        self.x, self.y, self.heading = 0, 0, "N"
        self.events = []        # sequenza di ('move', x, y) e ('turn',)
        self.total_moves = 0
        self.total_turns = 0
        self.crashed = False

    def wall(self, direction):
        return self.true.has_wall(self.x, self.y, direction)


# Ambiente corrente (impostato dal runner prima di importare mouse/solver).
ENV = None


def mazeWidth():
    return ENV.true.width


def mazeHeight():
    return ENV.true.height


def wallFront(half_steps_away=None):
    return ENV.wall(ENV.heading)


def wallRight(half_steps_away=None):
    return ENV.wall(_RIGHT[ENV.heading])


def wallLeft(half_steps_away=None):
    return ENV.wall(_LEFT[ENV.heading])


def wallBack(half_steps_away=None):
    return ENV.wall(OPPOSITE[ENV.heading])


def turnRight():
    ENV.heading = _RIGHT[ENV.heading]
    ENV.total_turns += 1
    ENV.events.append(("turn",))


def turnLeft():
    ENV.heading = _LEFT[ENV.heading]
    ENV.total_turns += 1
    ENV.events.append(("turn",))


def moveForward(distance=None):
    if ENV.wall(ENV.heading):
        ENV.crashed = True
        raise MouseCrashedError()
    dx, dy = DELTA[ENV.heading]
    ENV.x += dx
    ENV.y += dy
    ENV.total_moves += 1
    ENV.events.append(("move", ENV.x, ENV.y))


# Comandi di visualizzazione / reset: senza effetto nella simulazione offline.
def setWall(*a):
    pass


def clearWall(*a):
    pass


def setColor(*a):
    pass


def clearColor(*a):
    pass


def clearAllColor(*a):
    pass


def setText(*a):
    pass


def clearText(*a):
    pass


def clearAllText(*a):
    pass


def wasReset():
    return False


def ackReset():
    pass

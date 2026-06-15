"""Entry point eseguito dal simulatore mms.

Run command nel simulatore (una configurazione per algoritmo):
    python Main.py A      # Flood Fill classico  + speed run greedy
    python Main.py B      # Modified Flood Fill   + speed run A* (costo turni)
    python Main.py C       # Wall Follower (baseline)

Secondo argomento opzionale: strategia di esplorazione
    full  (default)  mappa l'intero labirinto prima dello speed run
    min              esplorazione minima (andata al goal + ritorno)
Esempio:  python Main.py B min
Se non viene passato alcun argomento, usa la configurazione A con esplorazione full.
"""

import sys

import API
from mouse import Mouse, log
from solver import run_config

# Statistiche da leggere a fine esecuzione (vedi getStat del simulatore).
_STATS = [
    "best-run-turns",
    "best-run-distance",
    "best-run-effective-distance",
    "total-distance",
    "total-turns",
    "score",
]


def _parse_exploration(arg):
    arg = arg.lower()
    return "min" if arg in ("min", "minimal", "minima") else "full"


def main():
    config = sys.argv[1].upper() if len(sys.argv) > 1 else "A"
    exploration = _parse_exploration(sys.argv[2]) if len(sys.argv) > 2 else "full"
    log("=== Avvio configurazione {} (esplorazione {}) ===".format(config, exploration))
    mouse = Mouse()
    log("Labirinto {}x{}, obiettivo {}".format(
        mouse.maze.width, mouse.maze.height, sorted(mouse.maze.goals)))

    run_config(mouse, config, exploration)

    log("--- Statistiche finali ---")
    for stat in _STATS:
        try:
            value = API.command(args=["getStat", stat], return_type=float)
            log("  {} = {}".format(stat, value))
        except Exception:
            pass


if __name__ == "__main__":
    try:
        main()
    except API.MouseCrashedError:
        log("ERRORE: il mouse e' andato a sbattere (crash)")

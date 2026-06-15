"""Lettura dei file maze nel formato testuale di micromouseonline/mazefiles.

Permette di costruire una mappa COMPLETA (tutte le pareti note) a partire da un
file .txt, utile per l'analisi offline dei percorsi senza avviare il simulatore.

Formato (vedi mazefiles/README.md):
  - i pali sono 'o'; le pareti orizzontali sono '---', quelle verticali '|';
  - la cella obiettivo e' marcata 'G', la partenza 'S'.
Nel file la riga in alto e' il NORD; nel sistema di coordinate mms y=0 e' in
basso, quindi le righe vanno ribaltate verticalmente.
"""

from maze import Maze


def load_maze(path):
    """Carica un file maze e ritorna un oggetto Maze con tutte le pareti note
    (e i goal letti dai marcatori 'G', se presenti)."""
    with open(path, "r", encoding="utf-8") as f:
        # rstrip("\r\n") gestisce anche i file con terminazione di riga Windows (CRLF).
        lines = [line.rstrip("\r\n") for line in f if line.strip() != ""]

    # Numero di celle per lato: ogni cella occupa 2 righe di testo (+1 finale).
    height = (len(lines) - 1) // 2
    width = (len(max(lines, key=len)) - 1) // 4

    goals = set()
    maze = Maze(width, height, goals={(0, 0)})  # goal provvisorio, sovrascritto

    for y in range(height):
        j = height - 1 - y          # riga di testo (0 = alto = y massimo)
        cell_line = lines[2 * j + 1]
        north_line = lines[2 * j]
        south_line = lines[2 * j + 2]
        for x in range(width):
            left = x * 4
            center = x * 4 + 2
            # pareti verticali
            if left < len(cell_line) and cell_line[left] == "|":
                maze.add_wall(x, y, "W")
            if left + 4 < len(cell_line) and cell_line[left + 4] == "|":
                maze.add_wall(x, y, "E")
            # pareti orizzontali
            if left + 1 < len(north_line) and north_line[left + 1] == "-":
                maze.add_wall(x, y, "N")
            if left + 1 < len(south_line) and south_line[left + 1] == "-":
                maze.add_wall(x, y, "S")
            # marcatori goal/partenza
            if center < len(cell_line) and cell_line[center] in ("G", "g"):
                goals.add((x, y))

    if goals:
        maze.goals = goals
    else:
        maze.goals = maze._default_goals()
    return maze

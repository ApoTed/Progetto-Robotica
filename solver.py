"""Orchestrazione delle configurazioni algoritmiche.

Logica a due fasi (standard Micromouse):
  1. esplorazione : dalla partenza al goal, costruendo la mappa;
  2. ritorno      : dal goal alla partenza (mappa piu' completa, e necessario
                    per registrare una nuova "run" nel simulatore);
  3. speed run    : percorso ottimale dalla partenza al goal sulla mappa nota.

Configurazioni:
  A - Flood Fill classico,  speed run greedy sul flood (nessun costo turni);
  B - Modified Flood Fill,  speed run con A* e costo dei turni;
  C - Wall Follower (baseline reattiva, fase unica).
"""

from maze import INF, DELTA
from mouse import log
from algorithms.flood_fill import ClassicFloodFill
from algorithms.mod_flood_fill import ModifiedFloodFill
from algorithms.astar import astar


def run_config(mouse, config, exploration="full"):
    """config: A (flood classico), B (modified + A*), C (wall follower).
    exploration: 'full' (mappa tutto il labirinto prima dello speed run) oppure
    'min' (solo andata al goal + ritorno, esplorazione minima realistica).
    L'esplorazione non si applica alla baseline C."""
    if config == "A":
        _floodfill_run(mouse, ClassicFloodFill(mouse.maze), use_astar=False,
                       exploration=exploration)
    elif config == "B":
        _floodfill_run(mouse, ModifiedFloodFill(mouse.maze), use_astar=True,
                       exploration=exploration)
    elif config == "C":
        from algorithms.wall_follower import wall_follower
        wall_follower(mouse)
    else:
        log("Configurazione sconosciuta: {}".format(config))


# --------------------------------------------------------------------------
def _floodfill_run(mouse, distmap, use_astar, exploration):
    goals = set(mouse.maze.goals)
    start = (0, 0)

    log("[esplorazione] verso il goal")
    if not navigate(mouse, distmap, goals):
        log("Esplorazione fallita: goal irraggiungibile")
        return
    # Metriche del Confronto 1: lavoro di ricalcolo del flood durante la sola
    # esplorazione verso il goal (traiettoria identica per A e B -> confronto
    # equo tra ricalcolo completo e incrementale).
    mouse.explore_recomputes = distmap.recomputes
    mouse.explore_work = distmap.work
    log("    goal raggiunto, copertura {:.1%} (ricalcoli flood: {}, lavoro celle: {})".format(
        mouse.maze.coverage(), distmap.recomputes, distmap.work))

    if exploration == "full":
        # Mappatura completa: visita le restanti celle raggiungibili, cosi' lo
        # speed run dispone di una mappa completa e l'A* puo' sfruttare anche le
        # rotte a meno curve che l'esplorazione minima non avrebbe visitato.
        # Costo: total-distance molto piu' alto. L'esplorazione resta identica
        # per A e B: l'unica differenza tra le configurazioni e' lo speed run.
        log("[mappatura completa] copertura dell'intero labirinto")
        explore_remaining(mouse)
        log("    copertura {:.1%}".format(mouse.maze.coverage()))

    log("[ritorno] alla partenza")
    navigate(mouse, distmap, {start})

    log("[speed run] (esplorazione: {})".format(exploration))
    if use_astar:
        ok = astar_speed_run(mouse, goals)
    else:
        ok = navigate(mouse, distmap, goals)
    log("    speed run completata" if ok else "    speed run fallita")


def explore_remaining(mouse, max_iters=2000):
    """Visita tutte le celle raggiungibili ancora non viste, dirigendosi ogni
    volta verso la piu' vicina (flood fill sul fronte delle celle non visitate).
    Usa un proprio flood fill ausiliario per non interferire con la mappa delle
    distanze verso il goal usata nel Confronto 1."""
    helper = ClassicFloodFill(mouse.maze)
    for _ in range(max_iters):
        unvisited = {(x, y)
                     for x in range(mouse.maze.width)
                     for y in range(mouse.maze.height)
                     if not mouse.maze.visited[x][y]}
        if not unvisited:
            return True
        if not navigate(mouse, helper, unvisited):
            return True  # le celle non visitate rimaste non sono raggiungibili
    return False


def astar_speed_run(mouse, goals, max_steps=2000):
    """Speed run della config B: segue il percorso A* a costo-turni, ma sensa ad
    ogni cella e ripianifica se scopre che il passo previsto e' bloccato da un
    muro (la mappa post-esplorazione e' incompleta: senza ripianificazione si
    rischierebbe di avanzare contro una parete non ancora osservata -> crash)."""
    goals = set(goals)
    path = astar(mouse.maze, (mouse.x, mouse.y), mouse.heading, goals)
    if path is None:
        log("    A* non ha trovato un percorso")
        return False
    log("    percorso A* iniziale di {} celle".format(len(path)))

    idx = 1
    steps = 0
    while (mouse.x, mouse.y) not in goals:
        steps += 1
        if steps > max_steps:
            log("    speed run: superato il limite di passi")
            return False

        mouse.sense()  # scopre eventuali muri non ancora noti

        # Se il percorso e' esaurito o il prossimo passo e' bloccato, ripianifica.
        replan = idx >= len(path)
        if not replan:
            nx, ny = path[idx]
            direction = _dir_to(mouse.x, mouse.y, nx, ny)
            if mouse.maze.has_wall(mouse.x, mouse.y, direction):
                replan = True
        if replan:
            path = astar(mouse.maze, (mouse.x, mouse.y), mouse.heading, goals)
            if path is None:
                log("    speed run: percorso interrotto, goal irraggiungibile")
                return False
            idx = 1
            continue

        mouse.move_to(*path[idx])
        idx += 1
    return True


def _dir_to(x, y, nx, ny):
    for d, (dx, dy) in DELTA.items():
        if (x + dx, y + dy) == (nx, ny):
            return d
    raise ValueError("celle non adiacenti")


def navigate(mouse, distmap, targets, max_steps=5000):
    """Porta il mouse fino a una cella in `targets`, scegliendo ad ogni passo il
    vicino accessibile con distanza minima (movimento greedy sul flood fill).
    Sensa e aggiorna la mappa lungo il cammino."""
    targets = set(targets)
    distmap.set_goals(targets)
    distmap.update([])  # init (classico: BFS completa; modified: gia' in set_goals)

    steps = 0
    while (mouse.x, mouse.y) not in targets:
        steps += 1
        if steps > max_steps:
            log("navigate: superato il limite di passi")
            return False

        detected = mouse.sense()
        # Ricalcola le distanze SOLO se sono stati scoperti nuovi muri: senza
        # nuove pareti le distanze non cambiano. Questo rende equo il Confronto 1
        # (sia il classico sia l'incrementale ricalcolano solo a fronte di una
        # modifica della mappa) ed evita ricalcoli inutili.
        if detected:
            changed = [(mouse.x, mouse.y)]
            for d in detected:
                nx, ny = mouse.maze.neighbor(mouse.x, mouse.y, d)
                if mouse.maze.in_bounds(nx, ny):
                    changed.append((nx, ny))
            distmap.update(changed)

        neighbors = mouse.maze.get_accessible_neighbors(mouse.x, mouse.y)
        best_d = min((distmap.distance(nx, ny) for nx, ny in neighbors), default=INF)
        if best_d >= INF:
            log("navigate: nessun percorso verso il target")
            return False

        candidates = [(nx, ny) for nx, ny in neighbors
                      if distmap.distance(nx, ny) == best_d]
        mouse.move_to(*_prefer_straight(mouse, candidates))
    return True


def _prefer_straight(mouse, candidates):
    """A parita' di distanza preferisce proseguire dritto (meno rotazioni)."""
    dx, dy = DELTA[mouse.heading]
    straight = (mouse.x + dx, mouse.y + dy)
    if straight in candidates:
        return straight
    return candidates[0]

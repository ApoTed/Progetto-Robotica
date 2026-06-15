"""Wall Follower (baseline reattiva): regola del muro a sinistra.

Nessuna mappa interna ne' pianificazione: il robot segue sempre la parete a
sinistra. Fallisce sui labirinti con anelli (gran parte di quelli di
competizione), ma serve da riferimento per giustificare gli approcci basati
su mappa.
"""

from mouse import log


def wall_follower(mouse, max_steps=5000):
    # Il wall follower e' deterministico: se ripassa per lo stesso stato
    # (cella + orientamento) e' entrato in un ciclo e non raggiungera' mai il
    # goal -> ci si ferma subito invece di vagare fino a max_steps.
    seen_states = set()
    for step in range(max_steps):
        if mouse.maze.is_goal(mouse.x, mouse.y):
            log("Goal raggiunto in ({}, {}) dopo {} passi".format(
                mouse.x, mouse.y, step))
            return True
        state = (mouse.x, mouse.y, mouse.heading)
        if state in seen_states:
            log("Ciclo rilevato in ({}, {}) dopo {} passi: il wall follower "
                "non raggiunge il goal (centro isolato).".format(
                    mouse.x, mouse.y, step))
            return False
        seen_states.add(state)
        mouse.sense()
        if not mouse.wall_left():
            mouse.turn_left()
            mouse.move_forward()
        elif not mouse.wall_front():
            mouse.move_forward()
        else:
            mouse.turn_right()
    log("Limite di {} passi raggiunto senza trovare il goal".format(max_steps))
    return False

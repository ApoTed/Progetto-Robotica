# Micromouse — esplorazione e pianificazione in labirinto parzialmente osservabile

Progetto per il corso di Robotica. Un robot *Micromouse* parte da conoscenza nulla,
esplora un labirinto a griglia (16×16, half-size ~32×32) costruendo una mappa interna
delle pareti osservate, e raggiunge la zona obiettivo centrale minimizzando il costo del
percorso. La soluzione si articola in **esplorazione** + **speed run** ed è testata con il
simulatore [mms](https://github.com/mackorone/mms).

## Configurazioni a confronto
- **A** — Flood Fill classico (BFS completa) + speed run greedy.
- **B** — Modified Flood Fill (aggiornamento incrementale) + speed run A\* con costo dei turni.
- **C** — Wall Follower (baseline reattiva).

A e B sono valutate con due strategie di esplorazione: `full` (mappatura completa) e `min`
(esplorazione minima).

## Struttura del codice
```
maze.py            # mappa interna (pareti, vicini, goal)
mouse.py           # stato del robot e primitive (sense, move_to) sopra l'API mms
solver.py          # logica a fasi: esplorazione -> ritorno -> speed run
algorithms/
  flood_fill.py        # flood fill classico
  mod_flood_fill.py    # flood fill incrementale
  astar.py             # A* con costo dei turni
  wall_follower.py     # baseline
Main.py            # entry point per il simulatore: python Main.py [A|B|C] [full|min]
API.py             # wrapper dell'interfaccia mms (dal template mms-python)
maze_io.py         # parser dei file .txt di mazefiles
sim_api.py         # finto API per la simulazione offline
offline_sim.py     # esecuzione offline (replica l'osservabilità parziale)
run_experiments.py # batch su un insieme selezionato di maze -> results/results.csv
run_classic.py     # batch su un'intera cartella di maze (classic/halfsize/training)
analyze_paths.py   # confronto offline A vs B su mappa completa
analysis.py        # tabelle e grafici riepilogativi dai CSV
mem_time_analysis.py  # analisi di tempo e memoria
test_offline.py    # test di correttezza (modified == classic, A*, isolamento)
results/           # risultati sperimentali (CSV)
```

## Requisiti
- Python 3.12 (gli algoritmi usano solo la libreria standard).
- Per l'analisi: `pip install -r requirements.txt` (pandas, matplotlib).

## Esecuzione

### Nel simulatore mms
1. Scaricare il simulatore [mms](https://github.com/mackorone/mms/releases) e i labirinti
   [mazefiles](https://github.com/micromouseonline/mazefiles).
2. Nella GUI configurare un algoritmo con directory questa cartella e comando, ad esempio:
   `python Main.py B full`.

### Test offline (senza GUI)
Le utility offline si aspettano `mazefiles` come cartella sorella di questa repository.
```
python test_offline.py                       # test di correttezza
python offline_sim.py <maze.txt> [full|min] [A B C]
python run_classic.py --dir ../mazefiles/classic --out results/classic_results.csv
python analysis.py                            # tabelle e grafici (richiede il venv)
```

## Note
- `API.py` proviene dal template ufficiale [mms-python](https://github.com/mackorone/mms-python).
- I file dei labirinti provengono da [mazefiles](https://github.com/micromouseonline/mazefiles)
  e non sono inclusi nella repository.

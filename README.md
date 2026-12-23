# Smart Warehouse Robot Simulator

A planner for a small fleet of warehouse robots. It

1. finds routes on a weighted grid with BFS, DFS, UCS, Greedy and A*;
2. assigns pickup tasks to robots and time slots with a CSP solver (backtracking, MRV, forward checking);
3. adds batteries and charging stations, and explains why a problem has no solution;
4. shows everything on an interactive web page.

All search and CSP algorithms are written from scratch in Python (`warehouse/` uses only the standard library).

The report is in [`report/CS331-report.pdf`](report/CS331-report.pdf).

## Requirements

- [uv](https://docs.astral.sh/uv/getting-started/installation/) (it installs Python 3.12 and the packages)
- A recent browser (Chrome, Edge or Firefox)
- An internet connection when the web page is opened: it loads Pyodide, which runs Python in the browser

## Run the program

Run these commands in the project folder:

```bash
uv sync
uv run python web/build.py
uv run python -m http.server 8600 --directory web
```

Then open <http://localhost:8600>. The first load takes a few seconds. Press `Ctrl+C` in the terminal to stop the server.

Run `web/build.py` again after changing the Python code, `data/` or `results/`.

| Tab | What it shows |
|---|---|
| Standard | Route planning and scheduling without batteries. Edit the map, robots, slots and tasks, or play the demo steps. |
| Extended | The same problem with batteries and charging stations. |
| Step-by-Step Search | Replay of the search algorithms, side by side. |
| Experiments | Tables and charts of the four experiments. |

### Without uv

With Python 3.12 or later:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS and Linux
pip install pandas matplotlib pytest
python web/build.py
python -m http.server 8600 --directory web
```

## Run the experiments

The results used in the report are already in `results/`.

```bash
uv run python -m experiments.run_all --quick     # short run, saved in results/quick/
uv run python -m experiments.run_all --seed 0    # full run, overwrites results/
```

One experiment can be run alone, for example `uv run python -m experiments.exp1_search --quick`.

| Experiment | Module | Question |
|---|---|---|
| 1 | `exp1_search` | How do the five search algorithms compare? |
| 2 | `exp2_csp` | How do the CSP solvers compare on the Standard problem? |
| 3 | `exp2p_energy_csp` | How do they compare on the Extended problem? |
| 4 | `exp3p_battery` | How do battery size, fleet size and stations affect feasibility? |

Times depend on the computer; all other columns are the same for the same seed.

## Run the tests

```bash
uv run pytest             # fast tests, about one minute
uv run pytest -m slow     # comparison with brute force
```

## Project structure

```text
warehouse/     search, CSP, batteries, planner, demo steps and instance generator
ui/            plan checks and comparisons used by the web page
web/           web page; bridge.py connects it to the Python code, build.py bundles it
experiments/   the four experiments
results/       saved tables and charts
data/          sample warehouses in JSON
tests/         automated tests
report/        the report
```

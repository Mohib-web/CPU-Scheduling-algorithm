# Operating Systems: CPU Scheduling Algorithms

A Python project that simulates CPU scheduling algorithms. It comes in two forms:

- **Web dashboard (SchedLab):** a FastAPI backend with an HTML/CSS/JS front end. It shows an interactive Gantt chart, metric cards, per-process results, and a side-by-side comparison of all five algorithms.
- **Terminal programs:** the original menu-driven scripts. They still work unchanged.

## Algorithms

| # | Algorithm | CLI file | Type |
|---|-----------|----------|------|
| 1 | First Come First Serve (FCFS) | `A2.py` | Non-preemptive |
| 2 | Shortest Job First (SJF / SRTF) | `SJF.py` | Preemptive |
| 3 | Priority Scheduling | `Priority.py` | Preemptive |
| 4 | Round Robin (RR) | `RR.py` | Preemptive (time slice) |
| 5 | Highest Response Ratio Next (HRRN) | `HRRN.py` | Non-preemptive |

### Rules
- **SJF** is the preemptive version (Shortest Remaining Time First). At every time unit, the arrived process with the least remaining burst time runs. Ties go to the earlier arrival.
- **Priority**: a **higher number means higher priority**. Ties go to the process that arrived first.
- **Round Robin**: processes that arrive during a time slice join the queue before the preempted process.
- **HRRN** picks the process with the highest response ratio:
  `Response Ratio = (Waiting Time + Burst Time) / Burst Time`.
- When no process has arrived yet, the CPU is idle. This shows as `IDLE` in the Gantt chart.

## Formulas

- **Turnaround Time** = Completion Time − Arrival Time
- **Waiting Time** = Turnaround Time − Burst Time
- **Response Time** = First CPU Time − Arrival Time
- **CPU Utilization** = Busy Time / Makespan × 100
- **Throughput** = Number of Processes / Makespan

---

## Web Dashboard

### Requirements
- Python 3.8 or newer
- Packages listed in `requirements.txt` (FastAPI, Uvicorn)

### Run

```bash
pip install -r requirements.txt
python run.py
```

`run.py` starts the server and opens **http://127.0.0.1:8000** in your browser. You can also start it yourself:

```bash
uvicorn app:app --reload
```

### Features
The dashboard uses a dark "control room" console style (monospace type, hairline grid, amber accents). A paper-style light theme is one click away.

- **Top bar**: navigation tabs (Simulate / Compare / Reference), API status light, clock and theme toggle.
- **Metric strip**: average turnaround, waiting and response time, CPU utilization, throughput, makespan and context switches. Values flash when they change.
- **Policy panel**: pick one of the five algorithms from the list on the right.
- **Workload panel**: edit processes inline (arrival, burst, and priority for Priority scheduling). Load the sample or a random workload. Set the Round Robin quantum. Results update as you type, or press **Ctrl + Enter** to execute.
- **Swimlane timeline**: a CPU lane showing every execution block, plus one lane per process showing its arrival marker, the time it spent waiting in the system (hatched), and each burst it ran. Hover any block for details.
- **Process table**: start, completion, turnaround, waiting and response per process. Export as CSV.
- **HRRN decision log**: the response ratio of every ready process at each scheduling point.
- **Compare**: column chart per metric plus a results matrix, with the best value in each column marked ▲.
- **Reference**: how each policy decides, and the formulas.
- Responsive layout for phones, and your inputs are remembered between visits.

### REST API

Interactive API docs are at **http://127.0.0.1:8000/docs**.

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/api/algorithms` | List the available algorithms |
| `POST` | `/api/schedule/{algorithm}` | Run one algorithm: `fcfs`, `sjf`, `priority`, `rr`, `hrrn` |
| `POST` | `/api/compare` | Run every algorithm (or a chosen subset) and return summary metrics |
| `GET`  | `/api/health` | Health check |

Example request body:

```json
{
  "processes": [
    {"arrival": 0, "burst": 3, "priority": 2},
    {"arrival": 2, "burst": 6, "priority": 4}
  ],
  "quantum": 2
}
```

Limits: 1–20 processes, arrival 0–500, burst 1–500, quantum 1–100.

---

## Terminal Programs

Run the main menu:

```bash
python A2.py
```

```
Press 1 for FCFS Algorithm
Press 2 for SJF Algorithm
Press 3 for Priority Algorithm
Press 4 for Round Robin Algorithm
Press 5 for HRRN Algorithm
```

Each algorithm except FCFS can also be run on its own:

```bash
python SJF.py
python Priority.py
python RR.py
python HRRN.py
```

The terminal programs need no external libraries.

### Example Output (HRRN)

```
Process_ID  Arrival  Burst  Completion  Turnaround  Waiting
P1		0	3	3		3		0
P2		2	6	9		7		1
P3		4	4	13		9		5
P4		6	5	20		14		9
P5		8	2	15		7		5
Average Turnaround Time: 8.0
Average Waiting Time: 4.0
Sequence of Process: P1 -> P2 -> P3 -> P5 -> P4

Gantt Chart:
| P1 | P2 | P3 | P5 | P4 |
0    3    9    13   15   20
```

---

## Project Structure

```
├── app.py               # FastAPI app (API + serves the dashboard)
├── run.py               # One-command launcher
├── requirements.txt
├── scheduler/
│   ├── __init__.py
│   └── engine.py        # Pure scheduling engine used by the web app
├── static/
│   ├── index.html       # Dashboard markup
│   ├── styles.css       # Styling (light/dark themes)
│   └── app.js           # Front-end logic (no build step)
├── tests/
│   └── test_engine.py   # Engine, API and CLI-parity tests
├── A2.py                # Terminal menu + FCFS
├── SJF.py  Priority.py  RR.py  HRRN.py
└── README.md
```

## Tests

```bash
python -m pytest tests -q
```

The tests run random workloads through both the web engine and the original terminal programs. They check that both produce identical completion, turnaround and waiting times for every algorithm. They also cover the API endpoints and input validation.

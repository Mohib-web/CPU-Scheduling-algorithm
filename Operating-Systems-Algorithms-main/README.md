# Operating Systems: CPU Scheduling Algorithms

A terminal-based Python program that simulates CPU scheduling algorithms. For each one it prints per-process results, averages, the execution sequence, and a text Gantt chart.

## Algorithms

| # | Algorithm | File | Type |
|---|-----------|------|------|
| 1 | First Come First Serve (FCFS) | `A2.py` | Non-preemptive |
| 2 | Shortest Job First (SJF / SRTF) | `SJF.py` | Preemptive |
| 3 | Priority Scheduling | `Priority.py` | Preemptive |
| 4 | Round Robin (RR) | `RR.py` | Preemptive (time slice) |
| 5 | Highest Response Ratio Next (HRRN) | `HRRN.py` | Non-preemptive |

### Notes
- **SJF** is the preemptive version (Shortest Remaining Time First): at every time unit, the arrived process with the least remaining burst time runs.
- **Priority**: a **higher number means higher priority**. Ties go to the process that arrived first.
- **Round Robin**: processes that arrive during a time slice join the queue before the preempted process.
- **HRRN** picks the process with the highest response ratio, where
  `Response Ratio = (Waiting Time + Burst Time) / Burst Time`.
  The ratios are printed at every scheduling decision.
- When no process has arrived yet, the CPU is idle. This shows as `IDLE` in the Gantt chart.

## Formulas

- **Turnaround Time** = Completion Time − Arrival Time
- **Waiting Time** = Turnaround Time − Burst Time

## Requirements

- Python 3.6 or newer
- No external libraries

## How to Run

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

Pick an algorithm, then enter the number of processes and their arrival and burst times. Priority also asks for each process's priority, and Round Robin for the time slice.

Each algorithm except FCFS can also be run on its own:

```bash
python SJF.py
python Priority.py
python RR.py
python HRRN.py
```

## Example Output (HRRN)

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

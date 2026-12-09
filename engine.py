"""
Pure CPU-scheduling engine used by the web dashboard.

Each algorithm follows exactly the same rules as the original terminal
programs (A2.py, SJF.py, Priority.py, RR.py, HRRN.py), but instead of
reading from input() and printing, it takes a list of processes and
returns a structured result that can be serialised to JSON.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional


@dataclass
class Proc:
    pid: int
    arrival: int
    burst: int
    priority: int = 0


@dataclass
class Segment:
    label: str          # "P1", "P2", ... or "IDLE"
    pid: Optional[int]  # None for idle
    start: int
    end: int


@dataclass
class Row:
    pid: int
    arrival: int
    burst: int
    priority: Optional[int]
    start: int          # first time the process got the CPU
    completion: int
    turnaround: int
    waiting: int
    response: int       # start - arrival


@dataclass
class Result:
    algorithm: str
    key: str
    preemptive: bool
    rows: List[Row]
    gantt: List[Segment]
    sequence: List[str]
    avg_turnaround: float
    avg_waiting: float
    avg_response: float
    makespan: int
    busy_time: int
    idle_time: int
    cpu_utilization: float
    throughput: float
    context_switches: int
    decisions: List[Dict] = field(default_factory=list)  # HRRN response-ratio log

    def to_dict(self) -> Dict:
        return asdict(self)


ALGORITHMS = {
    "fcfs": {"name": "First Come First Serve", "short": "FCFS", "preemptive": False},
    "sjf": {"name": "Shortest Job First (SRTF)", "short": "SJF", "preemptive": True},
    "priority": {"name": "Priority Scheduling", "short": "Priority", "preemptive": True},
    "rr": {"name": "Round Robin", "short": "RR", "preemptive": True},
    "hrrn": {"name": "Highest Response Ratio Next", "short": "HRRN", "preemptive": False},
}


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _merge(slices: List[tuple]) -> List[Segment]:
    """Merge consecutive (pid, start, end) slices of the same process and
    insert IDLE blocks for gaps, exactly like the original drawGantt()."""
    merged: List[list] = []
    for pid, s, e in slices:
        if merged and merged[-1][0] == pid and merged[-1][2] == s:
            merged[-1][2] = e
        else:
            merged.append([pid, s, e])

    out: List[Segment] = []
    t = 0
    for pid, s, e in merged:
        if s > t:
            out.append(Segment("IDLE", None, t, s))
        out.append(Segment(f"P{pid}", pid, s, e))
        t = e
    return out


def _build(key: str, procs: List[Proc], slices: List[tuple],
           completion: Dict[int, int], with_priority: bool,
           decisions: Optional[List[Dict]] = None) -> Result:
    gantt = _merge(slices)
    first_start: Dict[int, int] = {}
    for pid, s, _ in slices:
        first_start.setdefault(pid, s)

    rows: List[Row] = []
    for p in sorted(procs, key=lambda x: x.pid):
        tat = completion[p.pid] - p.arrival
        wt = tat - p.burst
        rows.append(Row(
            pid=p.pid, arrival=p.arrival, burst=p.burst,
            priority=p.priority if with_priority else None,
            start=first_start[p.pid], completion=completion[p.pid],
            turnaround=tat, waiting=wt, response=first_start[p.pid] - p.arrival,
        ))

    n = len(rows)
    makespan = max(completion.values()) if completion else 0
    busy = sum(p.burst for p in procs)
    idle = sum(g.end - g.start for g in gantt if g.pid is None)
    run_blocks = [g for g in gantt if g.pid is not None]
    switches = max(0, len(run_blocks) - 1)
    meta = ALGORITHMS[key]

    return Result(
        algorithm=meta["name"], key=key, preemptive=meta["preemptive"],
        rows=rows, gantt=gantt,
        sequence=[g.label for g in run_blocks],
        avg_turnaround=round(sum(r.turnaround for r in rows) / n, 2),
        avg_waiting=round(sum(r.waiting for r in rows) / n, 2),
        avg_response=round(sum(r.response for r in rows) / n, 2),
        makespan=makespan, busy_time=busy, idle_time=idle,
        cpu_utilization=round(100 * busy / makespan, 2) if makespan else 0.0,
        throughput=round(n / makespan, 3) if makespan else 0.0,
        context_switches=switches,
        decisions=decisions or [],
    )


# --------------------------------------------------------------------------- #
# algorithms
# --------------------------------------------------------------------------- #
def fcfs(procs: List[Proc]) -> Result:
    """Non-preemptive. Sorted by arrival; ties keep input order."""
    order = sorted(procs, key=lambda p: p.arrival)
    t, slices, completion = 0, [], {}
    for p in order:
        t = max(t, p.arrival)
        slices.append((p.pid, t, t + p.burst))
        t += p.burst
        completion[p.pid] = t
    return _build("fcfs", procs, slices, completion, False)


def sjf(procs: List[Proc]) -> Result:
    """Preemptive SJF (SRTF): every time unit the arrived process with the
    least remaining burst runs; ties go to the earlier arrival."""
    order = sorted(procs, key=lambda p: p.arrival)
    remaining = {p.pid: p.burst for p in order}
    t, slices, completion = 0, [], {}
    while remaining:
        ready = [p for p in order if p.pid in remaining and p.arrival <= t]
        if not ready:
            t = min(p.arrival for p in order if p.pid in remaining)
            continue
        chosen = min(ready, key=lambda p: remaining[p.pid])  # stable -> earliest arrival
        slices.append((chosen.pid, t, t + 1))
        t += 1
        remaining[chosen.pid] -= 1
        if remaining[chosen.pid] == 0:
            del remaining[chosen.pid]
            completion[chosen.pid] = t
    return _build("sjf", procs, slices, completion, False)


def priority(procs: List[Proc]) -> Result:
    """Preemptive priority. Higher number = higher priority; ties go to the
    process that arrived first."""
    order = sorted(procs, key=lambda p: p.arrival)
    remaining = {p.pid: p.burst for p in order}
    t, slices, completion = 0, [], {}
    while remaining:
        ready = [p for p in order if p.pid in remaining and p.arrival <= t]
        if not ready:
            t = min(p.arrival for p in order if p.pid in remaining)
            continue
        chosen = max(ready, key=lambda p: p.priority)  # max keeps first on ties
        slices.append((chosen.pid, t, t + 1))
        t += 1
        remaining[chosen.pid] -= 1
        if remaining[chosen.pid] == 0:
            del remaining[chosen.pid]
            completion[chosen.pid] = t
    return _build("priority", procs, slices, completion, True)


def round_robin(procs: List[Proc], quantum: int) -> Result:
    """Round Robin. Processes arriving during a slice join the queue before
    the preempted process."""
    if quantum <= 0:
        raise ValueError("Time quantum must be a positive integer")
    order = sorted(procs, key=lambda p: p.arrival)
    remaining = {p.pid: p.burst for p in order}
    queue: deque = deque()
    nxt, n = 0, len(order)
    t, slices, completion = 0, [], {}

    def admit(upto: int) -> None:
        nonlocal nxt
        while nxt < n and order[nxt].arrival <= upto:
            queue.append(order[nxt])
            nxt += 1

    while True:
        admit(t)
        if not queue:
            if nxt >= n:
                break
            t = order[nxt].arrival
            continue
        p = queue.popleft()
        run = min(quantum, remaining[p.pid])
        slices.append((p.pid, t, t + run))
        t += run
        remaining[p.pid] -= run
        admit(t)
        if remaining[p.pid] > 0:
            queue.append(p)
        else:
            completion[p.pid] = t
    return _build("rr", procs, slices, completion, False)


def hrrn(procs: List[Proc]) -> Result:
    """Non-preemptive HRRN. Ratio = (waiting + burst) / burst; ties go to
    the earlier arrival. Every decision's ratios are recorded."""
    order = sorted(procs, key=lambda p: p.arrival)
    pending = list(order)
    t, slices, completion, decisions = 0, [], {}, []
    while pending:
        ready = [p for p in pending if p.arrival <= t]
        if not ready:
            t = min(p.arrival for p in pending)
            continue
        ratios = [{
            "pid": p.pid,
            "waiting": t - p.arrival,
            "burst": p.burst,
            "ratio": round((t - p.arrival + p.burst) / p.burst, 2),
        } for p in ready]
        chosen = max(ready, key=lambda p: (t - p.arrival + p.burst) / p.burst)
        decisions.append({"time": t, "chosen": chosen.pid, "ratios": ratios})
        slices.append((chosen.pid, t, t + chosen.burst))
        t += chosen.burst
        completion[chosen.pid] = t
        pending.remove(chosen)
    return _build("hrrn", procs, slices, completion, False, decisions)


def run(key: str, procs: List[Proc], quantum: int = 2) -> Result:
    if not procs:
        raise ValueError("At least one process is required")
    if key == "fcfs":
        return fcfs(procs)
    if key == "sjf":
        return sjf(procs)
    if key == "priority":
        return priority(procs)
    if key == "rr":
        return round_robin(procs, quantum)
    if key == "hrrn":
        return hrrn(procs)
    raise ValueError(f"Unknown algorithm '{key}'")

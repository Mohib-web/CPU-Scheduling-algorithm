"""
Verifies the web engine against the original terminal programs.

Run:  python -m pytest tests -q
"""
import random
import re
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402
from scheduler import Proc, run  # noqa: E402

client = TestClient(app)

ROW = re.compile(r"^P(\d+)\s+(-?\d+(?:\s+-?\d+)+)\s*$")


def cli_rows(script, stdin):
    out = subprocess.run([sys.executable, script], input=stdin, capture_output=True,
                         text=True, cwd=ROOT, timeout=20).stdout
    rows = {}
    for line in out.splitlines():
        m = ROW.match(line.strip())
        if m:
            rows[int(m.group(1))] = [int(x) for x in m.group(2).split()]
    return rows


def cli_input(algo, procs, q):
    lines = []
    if algo == "fcfs":
        lines.append("1")
    lines.append(str(len(procs)))
    for p in procs:
        lines += [str(p.arrival), str(p.burst)]
        if algo == "priority":
            lines.append(str(p.priority))
    if algo == "rr":
        lines.append(str(q))
    if algo == "fcfs":
        lines.append("N")
    return "\n".join(lines) + "\n"


SCRIPTS = {"fcfs": "A2.py", "sjf": "SJF.py", "priority": "Priority.py", "rr": "RR.py", "hrrn": "HRRN.py"}


@pytest.mark.parametrize("algo", list(SCRIPTS))
@pytest.mark.parametrize("seed", range(15))
def test_matches_original_cli(algo, seed):
    rnd = random.Random(seed * 31 + len(algo))
    n = rnd.randint(1, 7)
    procs = [Proc(i + 1, rnd.randint(0, 12), rnd.randint(1, 8), rnd.randint(1, 5)) for i in range(n)]
    q = rnd.randint(1, 4)
    expected = cli_rows(SCRIPTS[algo], cli_input(algo, procs, q))
    res = run(algo, procs, q)
    for r in res.rows:
        cols = expected[r.pid]
        # CLI columns: arrival, burst, [priority], completion, turnaround, waiting
        assert cols[-3:] == [r.completion, r.turnaround, r.waiting], (algo, seed, r)


def test_readme_hrrn_example():
    procs = [Proc(1, 0, 3), Proc(2, 2, 6), Proc(3, 4, 4), Proc(4, 6, 5), Proc(5, 8, 2)]
    r = run("hrrn", procs)
    assert r.avg_turnaround == 8.0 and r.avg_waiting == 4.0
    assert r.sequence == ["P1", "P2", "P3", "P5", "P4"]
    assert [g.end for g in r.gantt] == [3, 9, 13, 15, 20]


def test_idle_gap_in_gantt():
    r = run("fcfs", [Proc(1, 3, 2)])
    assert r.gantt[0].label == "IDLE" and r.gantt[0].end == 3
    assert r.idle_time == 3 and r.cpu_utilization == 40.0


def test_api_endpoints():
    body = {"processes": [{"arrival": 0, "burst": 5, "priority": 1}, {"arrival": 1, "burst": 3, "priority": 3}], "quantum": 2}
    assert client.get("/").status_code == 200
    assert client.get("/api/health").json() == {"status": "ok"}
    for k in SCRIPTS:
        res = client.post(f"/api/schedule/{k}", json=body)
        assert res.status_code == 200, res.text
        assert res.json()["key"] == k
    cmp = client.post("/api/compare", json=body).json()
    assert len(cmp["results"]) == 5


def test_api_validation():
    assert client.post("/api/schedule/nope", json={"processes": [{"arrival": 0, "burst": 1}]}).status_code == 404
    assert client.post("/api/schedule/fcfs", json={"processes": [{"arrival": 0, "burst": 0}]}).status_code == 422
    assert client.post("/api/schedule/rr", json={"processes": [{"arrival": 0, "burst": 2}], "quantum": 0}).status_code == 422
    assert client.post("/api/schedule/fcfs", json={"processes": []}).status_code == 422

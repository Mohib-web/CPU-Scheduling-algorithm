"""
FastAPI web dashboard for the CPU scheduling algorithms.

Run:
    pip install -r requirements.txt
    uvicorn app:app --reload
Then open http://127.0.0.1:8000
"""
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator

from scheduler import ALGORITHMS, Proc, run

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

MAX_PROCESSES = 20
MAX_TIME = 500

app = FastAPI(
    title="CPU Scheduling Dashboard",
    description="Simulate FCFS, SJF (SRTF), Priority, Round Robin and HRRN scheduling.",
    version="2.0.0",
)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ProcessIn(BaseModel):
    arrival: int = Field(..., ge=0, le=MAX_TIME, description="Arrival time")
    burst: int = Field(..., ge=1, le=MAX_TIME, description="Burst time (must be > 0)")
    priority: int = Field(0, ge=-999, le=999, description="Higher number = higher priority")


class ScheduleRequest(BaseModel):
    processes: List[ProcessIn] = Field(..., min_length=1, max_length=MAX_PROCESSES)
    quantum: int = Field(2, ge=1, le=100, description="Round Robin time slice")

    @model_validator(mode="after")
    def _check_total(self):
        if sum(p.burst for p in self.processes) > 2000:
            raise ValueError("Total burst time is too large (max 2000)")
        return self


class CompareRequest(ScheduleRequest):
    algorithms: Optional[List[str]] = None


def _procs(req: ScheduleRequest) -> List[Proc]:
    return [Proc(pid=i + 1, arrival=p.arrival, burst=p.burst, priority=p.priority)
            for i, p in enumerate(req.processes)]


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/algorithms")
def list_algorithms():
    return [{"key": k, **v} for k, v in ALGORITHMS.items()]


@app.post("/api/schedule/{algorithm}")
def schedule(algorithm: str, req: ScheduleRequest):
    if algorithm not in ALGORITHMS:
        raise HTTPException(404, f"Unknown algorithm '{algorithm}'")
    try:
        return run(algorithm, _procs(req), req.quantum).to_dict()
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@app.post("/api/compare")
def compare(req: CompareRequest):
    keys = req.algorithms or list(ALGORITHMS)
    unknown = [k for k in keys if k not in ALGORITHMS]
    if unknown:
        raise HTTPException(404, f"Unknown algorithm(s): {', '.join(unknown)}")
    procs = _procs(req)
    results = []
    for k in keys:
        r = run(k, procs, req.quantum)
        results.append({
            "key": k, "algorithm": r.algorithm, "short": ALGORITHMS[k]["short"],
            "avg_turnaround": r.avg_turnaround, "avg_waiting": r.avg_waiting,
            "avg_response": r.avg_response, "makespan": r.makespan,
            "cpu_utilization": r.cpu_utilization, "throughput": r.throughput,
            "context_switches": r.context_switches,
        })
    return {"results": results}


@app.get("/api/health")
def health():
    return {"status": "ok"}

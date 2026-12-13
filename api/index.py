"""Stateless, simulation-only Vercel entry. Never mount the local API."""

import os
import sqlite3
from datetime import date
from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import Field

os.environ["NK_DB"] = ":memory:"
from backend import main as core

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
seed = core.db


class Ticket(core.Strict):
    ticket: int = Field(ge=1, le=10000)
    work: core.Work


class Request(core.Strict):
    history: list[core.Control | Ticket] = Field(default_factory=list, max_length=128)
    view: Literal[
        "state", "reports", "readings", "district", "geojson", "metrics", "hydraulics"
    ]
    sensor: str = Field("", max_length=32)
    start: date = date(2026, 12, 13)
    end: date = date(2026, 12, 13)


@app.get("/api/index")
def health():
    return {"status": "ok", "mode": "synthetic"}


@app.post("/api/index")
def serve(req: Request):
    if req.view in ("metrics", "hydraulics"):
        return core.studies(req.view)
    if req.view == "district":
        return core.district()
    cost = 0
    for i, op in enumerate(req.history):
        if isinstance(op, Ticket):
            continue
        if op.action in ("Reset", "Configure") and i:
            raise HTTPException(422, "Start a new demo to reconfigure")
        cost += op.minutes if op.action == "Advance" else 1
    if cost > 480:
        raise HTTPException(
            422, "Demo time limit reached. Select Reset run to begin again."
        )
    with core.lock:
        old = core.demo
        conn = sqlite3.connect(":memory:")
        try:
            conn.row_factory = sqlite3.Row
            seed.backup(conn)
            core.db = conn
            core.demo = core.Demo()
            for op in req.history:
                if isinstance(op, Ticket):
                    core.work(op.ticket, op.work)
                else:
                    core.control(op)
            if req.view == "reports":
                return core.report(req.start, req.end)
            if req.view == "readings":
                return core.readings(req.sensor, limit=120)
            if req.view == "geojson":
                return core.network()
            return core.state()
        finally:
            core.db, core.demo = seed, old
            conn.close()

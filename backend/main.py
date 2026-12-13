import asyncio, os, sqlite3, json, secrets, threading
from pathlib import Path
from contextlib import asynccontextmanager
from datetime import datetime, timezone, date, timedelta
from typing import Literal
from fastapi import FastAPI, HTTPException, Header, Query
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from simulation.model import (
    Settings,
    Plant,
    START,
    ZONES,
    SCENARIOS,
    graph,
    geo,
    registry,
)
from backend.analytics import Packet, Monitor

db = sqlite3.connect(os.getenv("NK_DB", "demo.db"), check_same_thread=False)
db.row_factory = sqlite3.Row
db.executescript(Path("backend/migrations/001.sql").read_text())
lock = threading.RLock()


def query(sql, *args):
    return [dict(r) for r in db.execute(sql, args)]


def audit(run, event):
    db.execute("insert into audit(run,event) values(?,?)", (run, json.dumps(event)))


def newrun(source, c):
    return db.execute(
        "insert into runs(source,settings) values(?,?)", (source, c.model_dump_json())
    ).lastrowid


def store(run, m, packets, insert=True):
    b = m.process(packets)
    for p in packets:
        s = p.sensor_id
        if insert:
            db.execute(
                "insert or ignore into sensors values(?,?,?,?)",
                (p.data_source, s, p.device_id, p.calibration_version),
            )
            db.execute(
                "insert into telemetry values(?,?,?,?,?,?)",
                (
                    run,
                    s,
                    p.sequence_number,
                    b["time"],
                    p.model_dump_json(),
                    b["health"][s],
                ),
            )
        else:
            db.execute(
                "update telemetry set health=? where run=? and sensor=? and stamp=?",
                (b["health"][s], run, s, b["time"]),
            )
    for a in b["alerts"]:
        db.execute(
            "insert into alerts(run,stamp,asset,info) values(?,?,?,?)",
            (run, a["time"], a["asset"], json.dumps(a)),
        )
    db.execute(
        "insert into balances values(?,?,?,?)",
        (run, b["time"], b["cycle"], json.dumps(b)),
    )
    return b


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Control(Strict):
    scenario: str = "Normal"
    zone: Literal["Z1", "Z2", "Z3", "Z4", "Z5"] = "Z2"
    percent: float = Field(15, ge=0, le=100)
    surge: int = Field(50, ge=1, le=200)
    duration: int = Field(120, ge=1, le=1440)
    speed: int = Field(1, ge=1, le=10)
    action: Literal[
        "Start", "Pause", "Reset", "Apply", "Repair", "Advance", "Configure", "Speed"
    ]
    minutes: int = Field(1, ge=1, le=180)
    settings: Settings | None = None


def history(run, n=120, start="0000", end="9999"):
    return [
        json.loads(x["record"])
        for x in reversed(
            query(
                "select record from balances where run=? and stamp>=? and stamp<? order by stamp desc limit ?",
                run,
                start,
                end,
                n,
            )
        )
    ]


def restore_monitor(run, c):
    m = Monitor(c)
    for b in history(run, 120):
        m.process(
            [
                Packet.model_validate_json(r["packet"])
                for r in query(
                    "select packet from telemetry where run=? and stamp=?",
                    run,
                    b["time"],
                )
            ]
        )
    return m


class Demo:
    def __init__(self):
        saved = query("select state from checkpoint")
        if saved:
            a = json.loads(saved[0]["state"])
            self.run = a["run"]
            self.c = Settings(**a["settings"])
            self.control = Control(**a["control"])
            self.age = a["age"]
            self.p = Plant(self.c)
            self.p.__dict__.update(a["plant"])
            version, state, gauss = a["rng"]
            self.p.r.setstate((version, tuple(state), gauss))
            self.m = restore_monitor(self.run, self.c)
            self.running = False
        else:
            self.reset(Settings())

    def reset(self, c):
        self.c = c
        self.p, self.m = Plant(c), Monitor(c)
        self.control = Control(action="Reset")
        self.run = newrun("SIMULATED", c)
        self.age = 0
        self.running = False
        self.p.step = -1
        initial, _ = self.p.tick()
        self.m.process([Packet(**p) for p in initial[0]])
        self.advance(96)

    def advance(self, n):
        for _ in range(n):
            a = self.control
            if self.age >= a.duration and a.scenario != "Normal":
                a.scenario = "Normal"
                self.age = 0
                audit(self.run, {"recovered": self.p.step})
            self.age += 1
            batches, _ = self.p.tick(a.scenario, a.zone, a.percent, a.surge, self.age)
            for batch in batches:
                store(self.run, self.m, [Packet(**p) for p in batch])
        self.save()

    def save(self):
        state = dict(
            run=self.run,
            settings=self.c.model_dump(),
            control=self.control.model_dump(),
            age=self.age,
            plant={k: v for k, v in vars(self.p).items() if k not in ("r", "c")},
            rng=self.p.r.getstate(),
        )
        db.execute(
            "insert or replace into checkpoint values(1,?)", (json.dumps(state),)
        )


with db:
    demo = Demo()


def authenticate(key):
    expected = os.getenv("NK_DEVICE_KEY")
    if (
        not expected
        or not isinstance(key, str)
        or not secrets.compare_digest(key.encode(), expected.encode())
    ):
        raise HTTPException(401, "Device access disabled or key invalid")


def external(source):
    a = query("select id from runs where source=? order by id desc limit 1", source)
    return a[0]["id"] if a else None


def receive(p):
    if p.data_source == "SIMULATED":
        raise HTTPException(422, "Use simulator controls")
    with lock, db:
        registration = query(
            "select * from sensors where source=? and id=?", p.data_source, p.sensor_id
        )
        if not registration or (
            registration[0]["device"],
            registration[0]["calibration"],
        ) != (p.device_id, p.calibration_version):
            raise HTTPException(403, "Register device and calibration first")
        if (
            p.timestamp > datetime.now(timezone.utc) + timedelta(minutes=2)
            or p.timestamp.second
            or p.timestamp.microsecond
        ):
            raise HTTPException(422, "Use completed whole minutes")
        p.timestamp = p.timestamp.astimezone(START.tzinfo)
        stamp = p.timestamp.isoformat()
        run = external(p.data_source) or newrun(p.data_source, Settings())
        prev = query(
            "select seq,stamp from telemetry where run=? and sensor=? order by stamp desc limit 1",
            run,
            p.sensor_id,
        )
        if prev and (prev[0]["seq"] >= p.sequence_number or prev[0]["stamp"] >= stamp):
            raise HTTPException(409, "Duplicate or out of order")
        if query("select 1 from balances where run=? and stamp>=?", run, stamp):
            raise HTTPException(409, "Interval already closed")
        db.execute(
            "insert into telemetry values(?,?,?,?,?,?)",
            (
                run,
                p.sensor_id,
                p.sequence_number,
                stamp,
                p.model_dump_json(),
                "Pending",
            ),
        )
        ready = query(
            'select stamp from telemetry where run=? and health="Pending" group by stamp having stamp<? or count(*)=? order by stamp',
            run,
            stamp,
            len(registry()),
        )
        if ready:
            m = restore_monitor(run, Settings())
            for item in ready:
                store(
                    run,
                    m,
                    [
                        Packet.model_validate_json(r["packet"])
                        for r in query(
                            "select packet from telemetry where run=? and stamp=?",
                            run,
                            item["stamp"],
                        )
                    ],
                    False,
                )
        return dict(run=run, closed=len(ready))


def mqtt():
    import paho.mqtt.client as mq

    client = mq.Client(mq.CallbackAPIVersion.VERSION2)
    client.tls_set()
    client.username_pw_set("neerkanakku", os.environ["NK_MQTT_PASSWORD"])

    def on_message(client, userdata, msg):
        try:
            data = json.loads(msg.payload)
            authenticate(data["key"])
            receive(Packet(**data["packet"]))
        except (ValueError, HTTPException, KeyError, TypeError):
            print("Rejected MQTT packet")

    client.on_message = on_message
    client.on_connect = lambda client, *args: client.subscribe(
        "neerkanakku/NK-P001/telemetry", 1
    )
    client.connect_async(os.environ["NK_MQTT_HOST"], 8883)
    client.loop_start()
    return client


async def clock():
    while True:
        await asyncio.sleep(2 / demo.control.speed)
        if demo.running:
            with lock, db:
                demo.advance(1)


@asynccontextmanager
async def lifespan(app):
    task = asyncio.create_task(clock())
    client = mqtt() if os.getenv("NK_MQTT_HOST") else None
    yield
    task.cancel()
    if client:
        client.disconnect()
        client.loop_stop()


app = FastAPI(title="NeerKanakku • local simulation", lifespan=lifespan)


class Registration(Strict):
    source: Literal["HARDWARE", "IMPORTED"]
    device: str = Field(pattern="^[a-zA-Z0-9_-]{1,64}$")
    sensor: str
    calibration: str = Field(min_length=1, max_length=32)


@app.post("/api/register")
def register(r: Registration, x_device_key: str = Header()):
    authenticate(x_device_key)
    if r.sensor not in registry():
        raise HTTPException(422, "Unknown monitoring point")
    with lock, db:
        db.execute(
            "insert or replace into sensors values(?,?,?,?)",
            (r.source, r.sensor, r.device, r.calibration),
        )
        audit(None, r.model_dump())
    return r


@app.post("/api/telemetry")
def ingest(p: Packet, x_device_key: str = Header()):
    authenticate(x_device_key)
    return receive(p)


@app.post("/api/control")
def control(a: Control):
    if a.scenario not in SCENARIOS:
        raise HTTPException(422, "Unknown scenario")
    with lock, db:
        if a.action == "Configure" and not a.settings:
            raise HTTPException(422, "Settings required")
        if a.action in ("Reset", "Configure"):
            demo.reset(a.settings or demo.c)
        elif a.action in ("Start", "Pause"):
            demo.running = a.action == "Start"
        elif a.action == "Speed":
            demo.control.speed = a.speed
        elif a.action == "Advance":
            demo.advance(a.minutes)
        else:
            if a.action == "Repair":
                a.scenario = "Normal"
                a.speed = demo.control.speed
            demo.control = a
            demo.age = 0
            demo.advance(1)
        audit(demo.run, dict(step=demo.p.step, **a.model_dump()))
        demo.save()
        return dict(run=demo.run, step=demo.p.step)


STAGES = [
    "Open",
    "Acknowledged",
    "Assigned",
    "Investigating",
    "Cause identified",
    "Corrective action",
    "Monitoring",
    "Verified",
    "Closed",
]


class Work(Strict):
    owner: str = Field(min_length=1, max_length=60)
    notes: str = Field(min_length=1, max_length=500)
    status: str


@app.post("/api/work/{id}")
def work(id: int, w: Work):
    with lock, db:
        rows = query("select * from alerts where id=? and run=?", id, demo.run)
        if not rows:
            raise HTTPException(404, "Unknown inspection")
        row = rows[0]
        if (
            row["status"] == "Closed"
            or STAGES[STAGES.index(row["status"]) + 1] != w.status
        ):
            raise HTTPException(409, "Follow the inspection sequence")
        after = row["after"]
        info = json.loads(row["info"])
        if w.status == "Verified" and info["category"] in (
            "Suspected loss",
            "Critical",
        ):
            before = history(demo.run, 1, "0000", row["stamp"] + "Z")[0]
            zone = ZONES.index(row["asset"])
            sample = history(demo.run, 3)
            observed = [
                b["zones"][zone]
                for b in sample
                if b["time"] > row["stamp"] and b["phase"] == before["phase"]
            ]
            ref = before["zones"][zone]["outflow"]
            if (
                demo.p.buffer
                or len(observed) < 3
                or any(
                    not z["valid"]
                    or abs(z["residual"]) > z["bound"]
                    or abs(z["outflow"] - ref) > 0.35 * ref
                    for z in observed
                )
            ):
                raise HTTPException(
                    409,
                    "Need three valid comparable distribution minutes within bounds after repair",
                )
            after = sum(z["residual"] for z in observed) / 3
        db.execute(
            "update alerts set owner=?,notes=?,status=?,after=? where id=?",
            (w.owner, w.notes, w.status, after, id),
        )
        audit(demo.run, dict(alert=id, **w.model_dump()))
        return w


def alerts(run, start="0000", end="9999"):
    return [
        {**a, **json.loads(a.pop("info"))}
        for a in query(
            "select * from alerts where run=? and stamp>=? and stamp<? order by id desc",
            run,
            start,
            end,
        )
    ]


def aggregate(items):
    result = {
        k: sum(b[k] for b in items)
        for k in ["inflow", "outflow", "delta", "residual", "delivered", "bound"]
    }
    return dict(
        **result,
        minutes=len(items),
        valid=bool(items) and all(b["valid"] for b in items),
    )


def reports(run, start, end):
    cycles, days, zones, health = {}, {}, {}, {}
    for b in history(run, -1, start, end):
        stamp = datetime.fromisoformat(b["time"]) - timedelta(minutes=1)
        cycles.setdefault(stamp.strftime("%Y-%m-%d %H:00"), []).append(b)
        days.setdefault(str(stamp.date()), []).append(b)
        for z in b["zones"]:
            zones.setdefault(z["id"], []).append(dict(z, delivered=z["inflow"]))
        for s, h in b["health"].items():
            r = health.setdefault(s, dict(sensor=s, healthy=0, total=0))
            r["total"] += 1
            r["healthy"] += h == "Healthy"

    def period(groups, size):
        return [
            dict(
                period=k,
                **aggregate(v),
                complete=len(v) == size,
                pump1=sum(t["tanks"][0]["run"] for t in v),
                pump2=sum(t["tanks"][1]["run"] for t in v),
            )
            for k, v in reversed(list(groups.items()))
        ]

    return dict(
        Daily=period(days, 1440),
        Cycles=period(cycles, 60),
        Zones=[dict(zone=k, **aggregate(v)) for k, v in zones.items()],
        Sensors=list(health.values()),
        Maintenance=[
            {
                k: a[k]
                for k in [
                    "time",
                    "asset",
                    "category",
                    "status",
                    "owner",
                    "notes",
                    "residual",
                    "after",
                ]
            }
            for a in alerts(run, start, end)
        ],
    )


Source = Literal["SIMULATED", "HARDWARE", "IMPORTED"]


def selected(source):
    return demo.run if source == "SIMULATED" else external(source)


@app.get("/api/reports")
def report(
    start: date = date(2026, 12, 13),
    end: date = date(2026, 12, 13),
    source: Source = "SIMULATED",
):
    if start > end or end == date.max:
        raise HTTPException(422, "Check date range")
    with lock:
        return reports(
            selected(source),
            str(start) + "T00:01",
            str(end + timedelta(days=1)) + "T00:01",
        )


@app.get("/api/readings/{sensor}")
def readings(
    sensor: str, source: Source = "SIMULATED", limit: int = Query(120, ge=1, le=1440)
):
    with lock:
        return [
            dict(**json.loads(a["packet"]), health=a["health"])
            for a in reversed(
                query(
                    "select * from telemetry where run=? and sensor=? order by stamp desc limit ?",
                    selected(source),
                    sensor,
                    limit,
                )
            )
        ]


@app.get("/api/geojson")
def network(source: Source = "SIMULATED"):
    return geo(demo.c if source == "SIMULATED" else Settings())


@app.get("/api/studies/{name}")
def studies(name: Literal["hydraulics", "metrics"]):
    path = Path("evaluation/results/" + name + ".json")
    return json.loads(path.read_text()) if path.exists() else None


@app.get("/api/health")
def health():
    return {"status": "ok", "user": "Local demo operator"}


@app.get("/api/state")
def state(source: Source = "SIMULATED"):
    with lock:
        run = selected(source)
        sim = source == "SIMULATED"
        c = demo.c if sim else Settings()
        hist = history(run)
        b = hist[-1] if hist else None
        now = (
            START + timedelta(minutes=demo.p.step)
            if sim
            else datetime.now(START.tzinfo)
        )
        stale = (
            not b
            or (now - datetime.fromisoformat(b["time"])).total_seconds() > 120
            or bool(sim and demo.p.buffer)
        )
        sensors = [
            dict(
                **json.loads(r["packet"]),
                health="Offline" if stale else b["health"][r["sensor"]],
            )
            for r in query(
                "select sensor,packet,max(seq) from telemetry where run=? group by sensor",
                run,
            )
        ]
        day = str((now - timedelta(minutes=1)).date())
        totals = query(
            """select sum(json_extract(record,'$.inflow')) as pumped,count(*) as minutes,
            sum(json_extract(record,'$.delivered')) as delivered,sum(json_extract(record,'$.outflow')) as consumed,
            sum(json_extract(record,'$.residual')) as residual,sum(json_extract(record,'$.bound')) as bound,
            min(json_extract(record,'$.valid')) as valid from balances where run=? and stamp>=?""",
            run,
            day + "T00:01",
        )[0]
        return dict(
            run=run,
            source=source,
            settings=c.model_dump(),
            current=b,
            history=[
                {
                    k: r[k]
                    for k in (
                        "time",
                        "stored",
                        "inflow",
                        "delivered",
                        "outflow",
                        "residual",
                        "bound",
                        "valid",
                    )
                }
                for r in hist
            ],
            totals=totals,
            sensors=sensors,
            alerts=alerts(run),
            stages=STAGES,
            assets=graph(c),
            stale=stale,
            now=now.isoformat(),
            control=demo.control.model_dump() if sim else None,
            running=sim and demo.running,
            buffered=sum(map(len, demo.p.buffer)) if sim else 0,
            age=demo.age if sim else 0,
            scenarios=SCENARIOS,
            events=query(
                "select * from audit where run=? order by id desc limit 12", run
            ),
        )


@app.get("/api/live")
async def live():
    async def messages():
        last = None
        while True:
            current = (demo.run, demo.p.step, demo.running, db.total_changes)
            if last != current:
                yield f"data: {demo.p.step}\n\n"
                last = current
            await asyncio.sleep(1)

    return StreamingResponse(messages(), media_type="text/event-stream")


@app.get("/api/district")
def district():
    result = []
    for i in [2, 3]:
        c = Settings(homes=[80 + i * 10] * 5, seed=i)
        p, m = Plant(c), Monitor(c)
        for n in range(25):
            batch, _ = p.tick("Leak" if i == 3 else "Normal")
            b = m.process([Packet(**v) for v in batch[0]])
        result.append(
            dict(
                id=f"NK-P00{i}",
                homes=sum(c.homes),
                delivered=b["delivered"],
                quality=b["completeness"],
                flags=sum(z["detected"] for z in b["zones"]),
                pending=len(m.last),
            )
        )
    return result


if Path("frontend/dist").exists():
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="ui")

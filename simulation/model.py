"""One-minute, full-pipe volume model. Only packets cross into analytics."""

import random, math
from datetime import datetime, timedelta, timezone
from typing import Annotated
from pydantic import BaseModel, Field, ConfigDict

ZONES = ["Z1", "Z2", "Z3", "Z4", "Z5"]
NAMES = ["North Ridge", "East Grove", "Central Ward", "River Bend", "South Fields"]
TANKS = ["T1", "T2"]
BRANCH = {"T1": ZONES[:3], "T2": ZONES[3:]}
START = datetime(2026, 12, 13, 6, tzinfo=timezone(timedelta(hours=5, minutes=30)))
SCENARIOS = [
    "Normal",
    "Leak",
    "Multiple leaks",
    "Demand surge",
    "Overflow",
    "Pump outage",
    "Source shortage",
    "Valve closed",
    "Offline",
    "Missing",
    "Noise",
    "Bias",
    "Drift",
    "Outage",
    "Flatline",
    "Intermittent",
]


class Settings(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    homes: list[Annotated[int, Field(ge=10, le=1000)]] = Field(
        default=[110, 95, 105, 100, 90], min_length=5, max_length=5
    )
    sample: float = Field(0.2, ge=0.05, le=1)
    capacity: int = Field(30000, ge=5000, le=200000)
    pump: int = Field(145, ge=30, le=600)
    supply: int = Field(50, ge=10, le=55)
    noise: float = Field(0.003, ge=0, le=0.05)
    allowance: float = Field(0.5, ge=0, le=5)
    threshold: float = Field(6, gt=0, le=100)
    persistence: int = Field(3, ge=2, le=20)
    cooldown: int = Field(10, ge=1, le=120)
    seed: int = Field(42, ge=0)

    @classmethod
    def groups(cls, n):
        return [n * 3 // 5, n - n * 3 // 5]

    def counts(self, z):
        return [
            (n, max(1, round(n * self.sample)))
            for n in self.groups(self.homes[ZONES.index(z)])
        ]


def graph(c):
    nodes = {}

    def add(key, kind, x, y, parent=None, **kw):
        nodes[key] = dict(
            id=key,
            type=kind,
            x=x,
            y=y,
            lon=77.39 + x * 0.00005,
            lat=8.24 - y * 0.00005,
            elevation=20 + round((500 - y) / 100),
            parent=parent,
            **kw,
        )

    for i, x in enumerate([100, 300, 665]):
        add(f"S{i + 1}", "Source", x, 48, "P1" if i < 2 else "P2")
    for i, x in enumerate([210, 665], 1):
        add(f"P{i}", "Pump", x, 122, capacity_Lmin=c.pump)
        add(f"T{i}", "Tank", x, 202, f"P{i}", capacity_L=c.capacity)
        add(f"J{i}", "Junction", x, 273, f"T{i}")
    for i, z in enumerate(ZONES):
        x = 72 + i * 163
        add("V" + z, "Valve", x, 336, "J1" if i < 3 else "J2")
        add(z, "Zone", x, 410, "V" + z, name=NAMES[i], homes=c.homes[i])
        for j, (n, m) in enumerate(c.counts(z)):
            add(z + str(j), "Households", x + 70 * j - 35, 489, z, homes=n, sampled=m)
    return nodes


def geo(c):
    nodes = graph(c)
    features = []

    def pt(n):
        return [n["lon"], n["lat"]]

    def feature(kind, coords, props):
        features.append(
            dict(
                type="Feature",
                geometry=dict(type=kind, coordinates=coords),
                properties=props,
            )
        )

    for k, n in nodes.items():
        feature("Point", pt(n), n)
        if n["parent"]:
            p = nodes[n["parent"]]
            path = [pt(n), pt(p)]
            if k.startswith("S"):
                path.reverse()
            feature(
                "LineString",
                path,
                dict(
                    id="Pipe-" + k,
                    type="Pipe",
                    diameter_mm=75 if k.startswith("Z") else 150,
                    length_m=round(math.dist(*path) * 110000),
                ),
            )
    for s in registry():
        feature("Point", pt(nodes[asset(s)]), dict(id=s, type="Sensor", asset=asset(s)))
    return dict(type="FeatureCollection", features=features)


def asset(s):
    return s.split("-")[-1]


def registry():
    return (
        ["S1", "S2", "S3"]
        + [a + t for t in TANKS for a in ["In-", "Out-", "Level-", "Run-"]]
        + [a + z for z in ZONES for a in ["", "A-", "B-"]]
    )


def unit(s):
    return "L" if s.startswith("Level") else "state" if s.startswith("Run") else "L/min"


def kind(s):
    return {"L": "STORAGE", "state": "PUMP", "L/min": "FLOW_RATE"}[unit(s)]


class Plant:
    def __init__(self, c):
        self.c = c
        self.r = random.Random(c.seed)
        self.storage = {t: c.capacity * 0.68 for t in TANKS}
        self.step = 0
        self.buffer = []
        self.totals = {}
        self.running = {t: True for t in TANKS}

    def tick(self, scenario="Normal", zone="Z2", percent=15, surge=50, age=1):
        c, r = self.c, self.r
        self.step += 1
        k = (self.step - 1) % 60
        active = 5 <= k < 5 + c.supply and not (
            scenario == "Intermittent" and 20 <= k < 35
        )
        old = self.storage.copy()
        f, loss, demand, spill = {}, {}, {}, {}
        for t, zones in BRANCH.items():
            run = (
                k < 55 and old[t] < c.capacity * (0.91 if self.running[t] else 0.76)
            ) or scenario == "Overflow"
            self.running[t] = run
            rate = c.pump * (1 + 0.04 * math.sin(self.step / 7)) * 0.95 if run else 0
            if scenario == "Source shortage":
                rate *= 0.12
            if scenario == "Pump outage":
                rate = 0
            if scenario == "Overflow":
                rate = c.pump
            f["Run-" + t] = int(run)
            f["In-" + t] = rate
            if t == "T1":
                f.update(S1=rate * 0.6, S2=rate * 0.4)
            else:
                f["S3"] = rate
            available = rate + old[t]
            for z in zones:
                base = (
                    0.32
                    + 0.045 * math.sin(self.step / 9)
                    + 0.02 * math.cos(self.step / 3)
                )
                if scenario == "Demand surge" and z == zone:
                    base *= 1 + surge / 100
                if not active or (scenario == "Valve closed" and z == zone):
                    base = 0
                demand[z] = 0
                for prefix, (n, m), w in zip(["A-", "B-"], c.counts(z), [0.8, 1.3]):
                    mean = base * w

                    def draw(count):
                        return max(
                            0, mean * (count + 0.08 * math.sqrt(count) * r.gauss(0, 1))
                        )

                    f[prefix + z] = draw(m)
                    demand[z] += f[prefix + z] + draw(n - m)
                leak = (scenario == "Leak" and z == zone) or (
                    scenario == "Multiple leaks"
                    and z in {zone, ZONES[(ZONES.index(zone) + 1) % 5]}
                )
                loss[z] = demand[z] * percent / 100 if leak else 0
                scale = min(1, available / max(1e-9, demand[z] + loss[z]))
                for d, key in [(demand, z), (loss, z), (f, "A-" + z), (f, "B-" + z)]:
                    d[key] *= scale
                f[z] = demand[z] + loss[z]
                available = max(0, available - f[z])
            f["Out-" + t] = sum(f[z] for z in zones)
            spill[t] = max(0, available - c.capacity)
            self.storage[t] = available - spill[t]
            f["Level-" + t] = self.storage[t]
        err = (
            sum(old.values())
            + sum(f[s] for s in ("S1", "S2", "S3"))
            - sum(self.storage.values())
            - sum(demand.values())
            - sum(loss.values())
            - sum(spill.values())
        )
        assert abs(err) < 1e-6
        truth = dict(flow=f, demand=demand, loss=loss, spill=spill, error=err)
        now = START + timedelta(minutes=self.step)
        packets = []
        for s, v in f.items():
            quality = "GOOD"
            reading = (
                v
                if unit(s) == "state"
                else max(0, r.gauss(v, 0.45 if unit(s) == "L" else v * c.noise))
            )
            if s == zone:
                if scenario == "Offline" or (scenario == "Missing" and age % 3 == 1):
                    continue
                if scenario == "Flatline":
                    reading = 48
                if scenario == "Bias":
                    reading *= 1.13
                if scenario == "Drift":
                    reading *= 1 + 0.006 * age
                if scenario == "Noise":
                    reading *= r.uniform(0.55, 1.6)
                if scenario == "Noise" or (scenario == "Drift" and age > 5):
                    quality = "SUSPECT"
            self.totals[s] = self.totals.get(s, 0) + reading
            packets.append(
                dict(
                    schema_version="1.0",
                    panchayat_id="NK-P001",
                    device_id="SIM-" + asset(s),
                    sensor_id=s,
                    asset_id=asset(s),
                    sensor_type=kind(s),
                    timestamp=now.isoformat(),
                    sequence_number=self.step,
                    measurement_value=reading,
                    measurement_unit=unit(s),
                    cumulative_volume_l=self.totals[s] if unit(s) == "L/min" else None,
                    calibration_version="1.0",
                    data_quality=quality,
                    data_source="SIMULATED",
                )
            )
        self.buffer.append(packets)
        if scenario == "Outage":
            return [], truth
        ready, self.buffer = self.buffer, []
        return ready, truth

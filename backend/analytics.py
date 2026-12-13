"""Operational processing. No scenario or ground truth arguments."""

from math import sqrt, hypot
from collections import defaultdict
from typing import Literal
from pydantic import BaseModel, Field, ConfigDict, AwareDatetime, model_validator
from simulation.model import ZONES, NAMES, TANKS, registry, asset, unit, kind


class Packet(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    schema_version: Literal["1.0"]
    panchayat_id: Literal["NK-P001"]
    device_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    sensor_id: str
    asset_id: str
    sensor_type: str
    timestamp: AwareDatetime
    sequence_number: int = Field(ge=0, le=2**53)
    measurement_value: float
    measurement_unit: str
    cumulative_volume_l: float | None = Field(None, ge=0)
    calibration_version: str = Field(min_length=1, max_length=32)
    data_quality: Literal["GOOD", "SUSPECT", "BAD"]
    data_source: Literal["SIMULATED", "HARDWARE", "IMPORTED"]

    @model_validator(mode="after")
    def check(self):
        s = self.sensor_id
        if s not in registry() or (
            self.asset_id,
            self.sensor_type,
            self.measurement_unit,
        ) != (asset(s), kind(s), unit(s)):
            raise ValueError("Unknown sensor or incompatible asset, type or unit")
        return self


def integrate(rate, seconds, units="L/min"):
    if seconds <= 0:
        raise ValueError("Interval must be positive")
    return rate * seconds * {"L/min": 1 / 60, "L/s": 1, "m3/h": 1000 / 3600}[units]


def balance(vin, out, delta=0, random=(), systematic=0, valid=True):
    r = vin - out - delta
    u = hypot(*random)
    b = 2 * u + systematic
    return dict(
        inflow=vin,
        outflow=out,
        delta=delta,
        residual=r,
        percent=100 * r / vin if vin > 1e-6 else None,
        standard=u,
        bound=b,
        lower=r - b,
        upper=r + b,
        negative=r < 0,
        valid=valid,
    )


class Monitor:
    def __init__(self, c):
        self.c = c
        self.previous = {}
        self.health = {}
        self.flat = defaultdict(int)
        self.score = defaultdict(float)
        self.streak = defaultdict(int)
        self.last = {}
        self.step = 0

    def process(self, packets):
        c = self.c
        rows = {p.sensor_id: p for p in packets}
        stamp = packets[0].timestamp
        self.step += 1
        k = (stamp.minute - 1) % 60
        active = 5 <= k < 5 + c.supply
        health = {}
        values = defaultdict(float)
        alerts = []

        def issue(key, label, reason, action, alternative, severity="Warning", b=None):
            # Changing severity within a loss episode must not create a second ticket.
            category = "Suspected loss" if label == "Critical" else label
            if self.step - self.last.get((key, category), -1000) < c.cooldown:
                return
            self.last[key, category] = self.step
            alerts.append(
                dict(
                    asset=key,
                    category=label,
                    reason=reason,
                    action=action,
                    alternative=alternative,
                    severity=severity,
                    evidence="Limited" if "Sensor" in label else "Measured",
                    time=stamp.isoformat(),
                    residual=(b or {}).get("residual"),
                    bound=(b or {}).get("bound"),
                )
            )

        for s in registry():
            p = rows.get(s)
            prev = self.previous.get(s)
            status = "Healthy"
            dt = 60
            if not p:
                status = "Offline"
            else:
                v = p.measurement_value
                if prev:
                    dt = (p.timestamp - prev.timestamp).total_seconds()
                    self.flat[s] = (
                        self.flat[s] + 1 if v == prev.measurement_value and v > 0 else 0
                    )
                    if dt != 60 or p.sequence_number != prev.sequence_number + 1:
                        status = "Warning"
                    if (
                        p.cumulative_volume_l is not None
                        and prev.cumulative_volume_l is not None
                        and p.cumulative_volume_l < prev.cumulative_volume_l
                    ):
                        status = "Faulty"
                    if prev.calibration_version != p.calibration_version:
                        status = "Calibration required"
                if (
                    v < 0
                    or v > ({"state": 1, "L": c.capacity + 5, "L/min": 5000}[unit(s)])
                    or self.flat[s] >= 2
                    and s in ZONES
                    or p.data_quality == "BAD"
                ):
                    status = "Faulty"
                if p.data_quality == "SUSPECT":
                    status = "Calibration required"
                if p.timestamp != stamp:
                    status = "Warning"
                values[s] = (
                    integrate(v, dt if dt > 0 and dt <= 60 else 60)
                    if unit(s) == "L/min"
                    else v
                )
            health[s] = status
            if status != "Healthy":
                issue(
                    s,
                    "Sensor " + status,
                    "Missing, inconsistent or quality-flagged reading",
                    "Check connection and calibration",
                    "Clock or counter reset",
                )

        def ok(keys):
            return all(health[s] == "Healthy" for s in keys)

        zones = []
        for i, z in enumerate(ZONES):
            counts = c.counts(z)
            samples = [values[a + z] for a in ("A-", "B-")]
            estimates = [v * n / m for (n, m), v in zip(counts, samples)]
            est = sum(estimates)
            u = hypot(
                *[
                    v * hypot(c.noise, 0.08 * sqrt((1 - m / n) / m))
                    for (n, m), v in zip(counts, estimates)
                ]
            )
            v = values[z]
            valid = ok([z, "A-" + z, "B-" + z])
            b = balance(
                v,
                est,
                random=(u, v * c.noise),
                systematic=0.007 * (v + est) + 0.2,
                valid=valid,
            )
            eligible = valid and active and v > 1 and k > 5
            excess = eligible and b["lower"] > 0
            self.streak[z] = self.streak[z] + 1 if excess else 0
            self.score[z] = (
                max(
                    0,
                    self.score[z] + b["lower"] / max(0.1, b["standard"]) - c.allowance,
                )
                if excess
                else 0
            )
            detected = self.streak[z] >= c.persistence and self.score[z] >= c.threshold
            status = (
                "Sensor fault"
                if not valid
                else "Critical"
                if detected and b["percent"] > 15
                else "Suspected loss"
                if detected
                else "Warning"
                if excess
                else "Insufficient data"
                if active and v <= 1
                else "Normal"
            )
            reason = f"{self.streak[z]} consecutive intervals above bound • CUSUM {self.score[z]:.1f}"
            if detected:
                issue(
                    z,
                    status,
                    reason,
                    "Inspect branch and connections",
                    "Unmetered use, sample bias or calibration error",
                    "Critical" if status == "Critical" else "High",
                    b,
                )
            elif valid and active and est > c.homes[i] * 0.417:
                issue(
                    z,
                    "Demand increase",
                    "Sample meters support higher use",
                    "Review household demand",
                    "Sample bias",
                    "Info",
                    b,
                )
            elif active and valid and v <= 1:
                issue(
                    z,
                    "Supply interrupted",
                    "No scheduled delivery",
                    "Check valve and pressure",
                    "Empty tank",
                )
            zones.append(
                dict(
                    **b,
                    id=z,
                    name=NAMES[i],
                    homes=c.homes[i],
                    sampled=sum(m for n, m in counts),
                    sample=sum(samples),
                    estimate_u=u,
                    status=status,
                    detected=detected,
                    reason=reason,
                    score=self.score[z],
                )
            )
        tanks = []
        for t in TANKS:
            s = "Level-" + t
            level = values[s]
            delta = (
                level - self.previous[s].measurement_value if s in self.previous else 0
            )
            vin, out = values["In-" + t], values["Out-" + t]
            valid = (
                s in self.previous
                and self.health.get(s) == "Healthy"
                and ok([s, "In-" + t, "Out-" + t])
            )
            b = balance(
                vin,
                out,
                delta,
                (c.noise * vin, c.noise * out, 0.45, 0.45),
                0.007 * (vin + out) + 0.5,
                valid,
            )
            if valid and level >= c.capacity * 0.995 and vin > 0 and b["lower"] > 0:
                issue(
                    t,
                    "Suspected overflow",
                    "Near capacity with inflow and excess residual",
                    "Check float and inlet",
                    "Level calibration",
                    "High",
                    b,
                )
            if valid and values["Run-" + t] and ok(["Run-" + t]):
                if vin < 1:
                    issue(
                        t,
                        "Pump malfunction",
                        "Run requested without flow",
                        "Check pump power",
                        "Source dry",
                    )
                elif vin < c.pump * 0.4 and delta < 0:
                    issue(
                        t,
                        "Source shortage",
                        "Low intake and falling storage",
                        "Check source yield",
                        "Restricted pipe",
                    )
            tanks.append(dict(**b, id=t, level=level, run=values["Run-" + t]))
        src = sum(values[s] for s in ("S1", "S2", "S3"))
        intake = sum(t["inflow"] for t in tanks)
        delivered = sum(t["outflow"] for t in tanks)
        consumption = sum(z["outflow"] for z in zones)
        change = sum(t["delta"] for t in tanks)
        complete = sum(x == "Healthy" for x in health.values()) / len(health)
        total = balance(
            src,
            consumption,
            change,
            [
                *(z["estimate_u"] for z in zones),
                *(values[s] * c.noise for s in ["S1", "S2", "S3"]),
                0.9,
            ],
            0.007 * (src + consumption) + 2,
            complete == 1 and all(t["valid"] for t in tanks),
        )

        def transfer(a, b, valid):
            return balance(
                a, b, 0, [a * c.noise, b * c.noise], 0.007 * (a + b) + 1, valid
            )

        self.previous, self.health = rows, health
        return dict(
            **total,
            time=stamp.isoformat(),
            phase="Filling" if k < 5 else "Distribution" if active else "Rest",
            cycle=int((stamp.timestamp() + 19800 - 60) // 3600),
            stored=sum(t["level"] for t in tanks),
            delivered=delivered,
            completeness=complete,
            zones=zones,
            tanks=tanks,
            health=health,
            alerts=alerts,
            source=transfer(src, intake, ok(["S1", "S2", "S3", "In-T1", "In-T2"])),
            network=transfer(
                delivered,
                sum(z["inflow"] for z in zones),
                ok(["Out-T1", "Out-T2"] + ZONES),
            ),
        )

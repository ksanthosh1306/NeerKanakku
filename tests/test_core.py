import os, pytest

os.environ["NK_DB"] = ":memory:"
from backend.analytics import Packet, Monitor, integrate, balance
from simulation.model import Plant, Settings, SCENARIOS, geo
from fastapi.testclient import TestClient
from backend import main

client = TestClient(main.app)


@pytest.mark.parametrize(
    "v,o,d,r",
    [
        (100, 100, 0, 0),
        (90, 80, 0, 10),
        (10, 20, 0, -10),
        (0, 10, -10, 0),
        (50, 30, 20, 0),
        (20, 30, -10, 0),
    ],
)
def test_balance(v, o, d, r):
    b = balance(v, o, d, [3, 4], 1)
    assert b["residual"] == r and b["bound"] == 11 and b["negative"] == (r < 0)
    assert (b["percent"] is None) == (v == 0)


@pytest.mark.parametrize(
    "q,t,u,l", [(1, 120, "L/min", 2), (10, 2, "L/s", 20), (1, 3600, "m3/h", 1000)]
)
def test_units(q, t, u, l):
    assert integrate(q, t, u) == l


@pytest.mark.parametrize("case", SCENARIOS)
def test_physics(case):
    c = Settings()
    p, m = Plant(c), Monitor(c)
    detected = set()
    issues = set()
    for i in range(140):
        batches, t = p.tick(case, age=i + 1)
        assert abs(t["error"]) < 1e-6 and all(
            0 <= v <= c.capacity for v in p.storage.values()
        )
        if case == "Outage":
            assert not batches
            continue
        b = m.process([Packet(**v) for v in batches[0]])
        issues.update(v["category"] for v in b["alerts"])
        detected.update(z["id"] for z in b["zones"] if z["detected"])
        if case == "Offline":
            assert not b["valid"] and not b["zones"][1]["valid"]
        if case == "Leak":
            assert t["loss"]["Z2"] == pytest.approx(0.15 * t["demand"]["Z2"])
        if case == "Valve closed":
            assert t["flow"]["Z2"] == 0
        if case == "Pump outage":
            assert t["flow"]["S1"] == 0
        assert b["outflow"] == pytest.approx(sum(z["outflow"] for z in b["zones"]))
    if case == "Outage":
        assert len(p.tick()[0]) == 141
    if case in ("Normal", "Offline", "Demand surge", "Noise"):
        assert not detected
    if case == "Leak":
        assert detected == {"Z2"}
    if case == "Multiple leaks":
        assert detected == {"Z2", "Z3"}
    if case == "Overflow":
        assert "Suspected overflow" in issues


def test_seed():
    assert Plant(Settings()).tick() == Plant(Settings()).tick()


def send(action, **kw):
    r = client.post("/api/control", json=dict(action=action, **kw))
    assert r.status_code == 200
    return client.get("/api/state").json()


def test_validate():
    assert (
        client.post("/api/control", json=dict(action="Apply", percent=-4)).status_code
        == 422
    )
    assert client.get("/api/health").is_success
    assert len(geo(Settings())["features"]) > 50
    assert client.get("/api/reports?start=2026-12-15").status_code == 422


def test_buffer():
    send("Reset")
    assert send("Apply", scenario="Outage")["stale"]
    assert send("Advance", minutes=4)["buffered"] == 130
    s = send("Repair")
    assert not s["stale"] and len(s["history"]) == 102
    assert main.Demo().p.step == 102
    assert client.get("/api/reports").json()["Cycles"][1]["valid"]


def test_workflow():
    send("Reset")
    send("Apply", scenario="Leak")
    s = send("Advance", minutes=4)
    a = s["alerts"][0]
    assert a["asset"] == "Z2"
    for stage in s["stages"][1:]:
        url = "/api/work/" + str(a["id"])
        form = dict(owner="QA", notes="Check", status=stage)
        if stage == "Verified":
            assert client.post(url, json=form).status_code == 409
            send("Repair")
            send("Advance", minutes=5)
        assert client.post(url, json=form).is_success
    assert client.get("/api/state").json()["alerts"][0]["status"] == "Closed"


def test_external(monkeypatch):
    import secrets

    key = secrets.token_urlsafe()
    monkeypatch.setenv("NK_DEVICE_KEY", key)
    h = {"X-Device-Key": key}
    p = Plant(Settings())
    for i in range(2):
        for v in p.tick()[0][0]:
            v.update(data_source="IMPORTED", timestamp=f"2020-01-01T00:0{i}:00Z")
            if not i:
                assert client.post(
                    "/api/register",
                    headers=h,
                    json=dict(
                        source="IMPORTED",
                        device=v["device_id"],
                        sensor=v["sensor_id"],
                        calibration="1.0",
                    ),
                ).is_success
            assert client.post("/api/telemetry", headers=h, json=v).is_success
    assert client.post("/api/telemetry", headers=h, json=v).status_code == 409
    assert (
        client.post(
            "/api/telemetry", headers={"X-Device-Key": "invalid"}, json=v
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/telemetry", headers=h, json=dict(v, measurement_unit="bar")
        ).status_code
        == 422
    )
    s = client.get("/api/state?source=IMPORTED").json()
    assert len(s["history"]) == 2 and s["stale"] and s["current"]["valid"]
    assert client.get("/api/state?source=HARDWARE").json()["current"] is None


def test_hydraulics():
    h = client.get("/api/studies/hydraulics").json()
    assert len(h) == 5 and h["Normal"][1]["pressure"]["Z1"] > 0
    assert h["Leak"][1]["flow"]["J1_VZ2"] > h["Normal"][1]["flow"]["J1_VZ2"]
    assert abs(h["Valve closed"][1]["demand"]["Z2"]) < 0.01
    assert h["Pump outage"][1]["flow"]["pumpP1"] == 0

def test_severity_change_respects_same_cooldown():
    c = Settings()
    plant, monitor = Plant(c), Monitor(c)
    tickets = []
    for n in range(20):
        packets, _ = plant.tick("Normal" if n < 10 else "Leak", percent=15 if n < 15 else 30)
        row = monitor.process([Packet(**v) for v in packets[0]])
        tickets.extend(a for a in row["alerts"] if a["asset"] == "Z2")
    assert row["zones"][1]["status"] == "Critical"
    assert len(tickets) == 1

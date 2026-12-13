"""Independent EPANET 2.2 extended-period cross-check in SI units."""

import json, tempfile
from pathlib import Path
import wntr
from simulation.model import Settings, graph, BRANCH, ZONES


def run(case):
    c = Settings()
    g = graph(c)
    w = wntr.network.WaterNetworkModel()
    w.options.time.duration = 3600
    w.options.time.report_timestep = 300
    w.options.time.hydraulic_timestep = 300
    w.options.time.pattern_timestep = 900
    w.options.hydraulic.demand_model = "PDD"
    w.options.hydraulic.required_pressure = 12
    w.add_pattern("use", [0.8, 1, 1.2, 0.9])

    def pos(k):
        return (g[k]["x"], -g[k]["y"])

    def pipe(a, b, d=0.15):
        w.add_pipe(a + "_" + b, a, b, length=400, diameter=d, roughness=120)

    for i in range(1, 4):
        w.add_reservoir("S" + str(i), base_head=24, coordinates=pos("S" + str(i)))
    for i, (t, zones) in enumerate(BRANCH.items(), 1):
        p, j = "P" + str(i), "J" + str(i)
        w.add_junction(p, elevation=20, coordinates=pos(p))
        for s in ["S1", "S2"] if i == 1 else ["S3"]:
            pipe(s, p)
        w.add_tank(
            t,
            elevation=38,
            init_level=3,
            min_level=0,
            max_level=5,
            diameter=2.76,
            coordinates=pos(t),
        )
        w.add_curve("curve" + p, "HEAD", [(0, 23), (0.0023, 17), (0.005, 7)])
        w.add_pump(
            "pump" + p,
            p,
            t,
            pump_type="HEAD",
            pump_parameter="curve" + p,
            initial_status="CLOSED" if case == "Pump outage" else "OPEN",
        )
        w.add_junction(j, elevation=22, coordinates=pos(j))
        pipe(t, j)
        for z in zones:
            v = "V" + z
            w.add_junction(v, elevation=21, coordinates=pos(v))
            pipe(j, v, 0.075)
            q = c.homes[ZONES.index(z)] * 0.32 / 60000
            if case == "Demand surge" and z == "Z2":
                q *= 1.5
            w.add_junction(
                z, base_demand=q, demand_pattern="use", elevation=20, coordinates=pos(z)
            )
            w.add_valve(
                "valve" + z,
                v,
                z,
                diameter=0.075,
                valve_type="TCV",
                initial_setting=2,
                initial_status="CLOSED"
                if case == "Valve closed" and z == "Z2"
                else "ACTIVE",
            )
            if case == "Leak" and z == "Z2":
                w.get_node(v).emitter_coefficient = q * 0.15 / 4.5
    with tempfile.TemporaryDirectory() as d:
        result = wntr.sim.EpanetSimulator(w).run_sim(
            file_prefix=str(Path(d) / "model"), convergence_error=True
        )
    return [
        dict(
            minute=int(sec / 60),
            pressure=result.node["pressure"].loc[sec, ZONES].to_dict(),
            demand=(result.node["demand"].loc[sec, ZONES] * 60000).to_dict(),
            level=result.node["pressure"].loc[sec, ["T1", "T2"]].to_dict(),
            flow=(result.link["flowrate"].loc[sec] * 60000).to_dict(),
        )
        for sec in result.node["pressure"].index
    ]


if __name__ == "__main__":
    studies = {
        s: run(s)
        for s in ["Normal", "Leak", "Demand surge", "Pump outage", "Valve closed"]
    }
    Path("evaluation/results/hydraulics.json").write_text(
        json.dumps(studies, allow_nan=False, indent=2)
    )

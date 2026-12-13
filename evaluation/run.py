"""Event-level blind comparison. Detector sees packets only."""

from statistics import mean
from pathlib import Path
import json, csv
from simulation.model import Settings, Plant, ZONES
from backend.analytics import Monitor, Packet

ROOT = Path("evaluation/results")
CASES = [
    "Normal",
    "Leak 5",
    "Leak 10",
    "Leak 15",
    "Leak 20",
    "Multiple leaks",
    "Demand surge",
    "Overflow",
    "Noise",
    "Bias",
    "Drift",
    "Offline",
    "Missing",
    "Outage",
    "Pump outage",
    "Intermittent",
    "Repair",
    "Flatline",
    "Valve closed",
    "Source shortage",
]


def run(case, seed, threshold=6, persistence=3):
    c = Settings(seed=seed, threshold=threshold, persistence=persistence)
    plant, monitor = Plant(c), Monitor(c)
    expected = set()
    hits = [{}, {}, {}]
    errors, quality, meters, before, after = [], [], [], [], []
    recovered = 0
    buffered = 0
    size = int(case.split()[1]) if case.startswith("Leak ") else 15
    target = ZONES[seed % 5]
    for step in range(1, 116 if case == "Overflow" else 41):
        scenario = (
            ("Leak" if case.startswith("Leak ") or case == "Repair" else case)
            if step > 10
            else "Normal"
        )
        if (case in ["Repair", "Outage"]) and step > 25:
            scenario = "Normal"
        batches, truth = plant.tick(scenario, target, size, age=step - 10)
        expected.update(z for z, v in truth["loss"].items() if v > 0)
        if not batches:
            buffered += len(truth["flow"])
        for packets in batches:
            n = packets[0]["sequence_number"]
            if n < step:
                recovered += len(packets)
            b = monitor.process([Packet(**p) for p in packets])
            if n <= 10:
                continue
            quality.append(b["completeness"] if n == step else 0)
            if case == "Normal":
                errors.append(abs(b["residual"]))
                meters.extend(
                    abs(p["measurement_value"] / truth["flow"][p["sensor_id"]] - 1)
                    for p in packets
                    if p["sensor_id"] in ZONES and truth["flow"][p["sensor_id"]] > 0
                )
            for z in b["zones"]:
                if case == "Repair" and z["id"] == target:
                    (before if n <= 25 else after).append(abs(z["residual"]))
                for found, detected in zip(
                    hits, [z["residual"] > 4, z["residual"] > 0, z["detected"]]
                ):
                    if detected:
                        found.setdefault(z["id"], n - 10)
    return dict(
        expected=expected,
        hits=hits,
        error=errors,
        quality=quality,
        meters=meters,
        recovered=recovered,
        buffered=buffered,
        before=before,
        after=after,
    )


def div(x, y):
    return round(x / y, 4) if y else None


def metrics(rows, i, name):
    tp = fp = fn = tn = exact = events = 0
    delays = []
    for r in rows:
        actual = r["expected"]
        hit = r["hits"][i]
        tp += len(actual & hit.keys())
        fp += len(hit.keys() - actual)
        fn += len(actual - hit.keys())
        tn += len(set(ZONES) - actual - hit.keys())
        if actual:
            events += 1
            exact += actual == hit.keys()
            delays.extend(hit[z] for z in actual & hit.keys())
    return dict(
        method=name,
        TP=tp,
        FP=fp,
        FN=fn,
        TN=tn,
        precision=div(tp, tp + fp),
        recall=div(tp, tp + fn),
        F1=div(2 * tp, 2 * tp + fp + fn),
        falseRate=div(fp, tn + fp),
        latency=div(sum(delays), len(delays)),
        exactZones=div(exact, events),
    )


def main():
    calibration = []
    for threshold, persistence in [(4, 2), (6, 3), (9, 4)]:
        train = [
            run(case, i, threshold, persistence)
            for i in range(5)
            for case in ["Normal", "Leak 10", "Noise", "Flatline"]
        ]
        calibration.append(metrics(train, 2, f"h={threshold}, n={persistence}"))
    rows = []
    cases = []
    for case in CASES:
        items = [run(case, seed) for seed in range(101, 111)]
        rows += items
        x = metrics(items, 2, case)
        cases.append(
            dict(
                scenario=case,
                hits=x["TP"],
                missed=x["FN"],
                false=x["FP"],
                latency=x["latency"],
                completeness=round(mean(v for r in items for v in r["quality"]), 4),
            )
        )

    def avg(k):
        return round(mean(x for r in rows for x in r[k]), 5)

    out = dict(
        calibration=calibration,
        metrics=[
            metrics(rows, i, k)
            for i, k in enumerate(["Fixed 4 L", "Positive R", "Bound + CUSUM"])
        ],
        scenarios=cases,
        normalMAE_L=avg("error"),
        volumeMAPE=avg("meters"),
        recovery=div(
            sum(r["recovered"] for r in rows), sum(r["buffered"] for r in rows)
        ),
        before_L=avg("before"),
        after_L=avg("after"),
    )
    (ROOT / "metrics.json").write_text(json.dumps(out, indent=2))
    lines = [
        "# Simulation results",
        "",
        "Ten held-out seeds per scenario. Rates are fractions.",
        "",
    ]
    for key, values in out.items():
        if isinstance(values, list):
            with (ROOT / (key + ".csv")).open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=values[0])
                writer.writeheader()
                writer.writerows(values)
            lines += (
                [
                    "## " + key,
                    "",
                    " | ".join(values[0]),
                    " | ".join(["---"] * len(values[0])),
                ]
                + [" | ".join(map(str, v.values())) for v in values]
                + [""]
            )
        else:
            lines.append(f"- {key} = {values}")
    (ROOT / "SUMMARY.md").write_text("\n".join(lines))


if __name__ == "__main__":
    main()

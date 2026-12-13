"""Example HTTP gateway for an explicitly synthetic imported packet."""

import json, os, urllib.request
from datetime import datetime, timezone

base = os.getenv("NK_URL", "http://127.0.0.1:8000") + "/api/"


def post(endpoint, body):
    req = urllib.request.Request(
        base + endpoint,
        json.dumps(body).encode(),
        {
            "Content-Type": "application/json",
            "X-Device-Key": os.environ["NK_DEVICE_KEY"],
        },
    )
    with urllib.request.urlopen(req, timeout=10) as response:
        print(response.read().decode())


if __name__ == "__main__":
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    post(
        "register",
        dict(
            source="IMPORTED", device="GATEWAY-01", sensor="Z2", calibration="bench-1"
        ),
    )
    post(
        "telemetry",
        dict(
            schema_version="1.0",
            panchayat_id="NK-P001",
            device_id="GATEWAY-01",
            sensor_id="Z2",
            asset_id="Z2",
            sensor_type="FLOW_RATE",
            timestamp=now.isoformat(),
            sequence_number=int(now.timestamp() / 60),
            measurement_value=24.5,
            measurement_unit="L/min",
            cumulative_volume_l=None,
            calibration_version="bench-1",
            data_quality="GOOD",
            data_source="IMPORTED",
        ),
    )

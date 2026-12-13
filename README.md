# NeerKanakku · நீர்க்கணக்கு
**Every Litre Accounted For.** Kanniyakumari Hackathon KKH-13, Easwari Engineering College. Software prototype for DRDA's Complete Water Balance pilot.

A Panchayat needs to reconcile pumping, storage and household use across intermittent supply periods. This local demo traces measured volumes through five distribution zones. A persistent discrepancy becomes an inspection lead. A technician checks the meter, records a cause and compares readings after repair.

All network coordinates, readings, demand and cases in the screenshots are synthetic. Hardware calibration, bench tests and field deployment remain pending.

![Panchayat overview](docs/screenshots/overview.png)

## Run locally
Use Python 3.10 (64-bit), Node 24 and npm. Tested on Windows with PowerShell, Chrome and SQLite. From the repository root use

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
.venv/Scripts/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [Overview](http://127.0.0.1:8000/) or [Project](http://127.0.0.1:8000/#Project). One local operator, no login. Never bind this demo to public interfaces. The first launch creates the database and seeds 96 simulation minutes. The combined server serves the compiled UI. For hot reload run `npm --prefix frontend run dev` in another terminal and visit [Vite](http://localhost:5173/). Linux users substitute .venv/bin/python and install setuptools<81 for WNTR.

Select Simulator, Reset run, Leak, Apply scenario and Advance. Open Alerts, then Maintenance. See the [walkthrough](docs/DEMO_GUIDE.md) and [API](http://127.0.0.1:8000/docs). Changing settings archives the active simulation.

```mermaid
flowchart LR
 Plant[Virtual Panchayat] --> Packet
 Device[Registered ESP32 or importer] --> Packet
 Packet --> Health --> Balance --> CUSUM --> Work[Inspection queue]
 Balance --> SQLite --> API[FastAPI and SSE] --> Dashboard[React]
 Plant --> Truth[Reference volumes] --> Evaluation
 CUSUM --> Evaluation
 EPANET --> Studies[Hydraulic studies] --> API
```

## Reproduce
```powershell
.venv/Scripts/python -m simulation.hydraulic
.venv/Scripts/python -m evaluation.run
.venv/Scripts/python -m pytest -q
.venv/Scripts/python tests/browser.py
```
Browser acceptance requires the running app with default settings and installed Google Chrome. It resets the simulation and replaces demo screenshots. Pytest uses an in-memory database. [Results](evaluation/results/SUMMARY.md) cover 200 synthetic runs. Meter bias produced false alerts and small leaks went undetected.

![Network](docs/screenshots/network.png)
![Inspection evidence](docs/screenshots/alert.png)

## Engineering notes
- [Project](docs/PROJECT_CONTEXT.md), [requirements](docs/REQUIREMENTS.md), [architecture](docs/SYSTEM_ARCHITECTURE.md), [storage](docs/DATA_MODEL.md)
- [Balance](docs/WATER_BALANCE_METHODOLOGY.md), [uncertainty](docs/UNCERTAINTY_METHOD.md), [detection](docs/ANOMALY_DETECTION.md), [hydraulics](docs/HYDRAULIC_MODEL.md), [validation](docs/VALIDATION_REPORT.md)
- [Telemetry](docs/TELEMETRY_CONTRACT.md), [ESP32 plan](docs/HARDWARE_INTEGRATION.md), [estimated cost](docs/COST_ESTIMATION.md)
- [Operation and deployment](docs/DEPLOYMENT_GUIDE.md), [limits and roadmap](docs/ASSUMPTIONS_AND_LIMITATIONS.md)

The problem and preliminary cost come from the supplied hackathon brief. The synthetic network uses no field records or third-party tiles. No open-source licence has been granted. Dependencies retain their own licences.

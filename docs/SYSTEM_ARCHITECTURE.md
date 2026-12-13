# Architecture
A single Uvicorn worker runs FastAPI, a simulation clock and the SQLite writer. The clock advances one simulated minute every 2/speed seconds. A lock serialises writers. The React client fetches state after commands and SSE notifications, with a six-second polling fallback. Recharts renders history and the Sankey. SVG shows the offline topology and GeoJSON exposes geographic coordinates.

- simulation/model.py generates physically linked flows, observations and withheld reference data. Each zone has two demand groups. Pumps stop at 91% and restart below 76% to avoid rapid cycling.
- backend/analytics.py validates identity, units and quality, estimates demand, propagates uncertainty and scores persistent deviations.
- backend/main.py opens the demo, closes minute frames, persists alerts and enforces inspection order. /api/state contains current assets, provisional balance, health, daily totals and events. /api/reports groups historical data. /docs exposes the full contract.
- simulation/hydraulic.py and evaluation/run.py generate independent studies loaded by the API. Evaluation truth stays in the experiment process.
- frontend/src splits shell, reusable charts and operational pages. The Settings source switch never merges measurements.

The district page generates two reference runs at minute 25 alongside NK-P001. Their pending counts represent diagnostic categories awaiting review. They are snapshots without independent operator sessions.

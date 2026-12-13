# SQLite data model
Startup executes backend/migrations/001.sql, an idempotent version 1 schema. A run owns its source and settings snapshot. Generated assets derive from that snapshot. Sensors are keyed by source and sensor ID with device and calibration version. Telemetry references its run and has unique per-sensor sequence and timestamp keys. The timeline index supports range queries. The minute balance JSON includes uncertainty, zones, tanks and diagnostics.

Alerts reference the run and store observed evidence, current stage, owner, latest note and verified residual. Audit rows retain transitions. The checkpoint stores virtual plant, pending packets, control and random generator state. Restart resumes paused and reconstructs the monitor from up to 120 minutes. Reset creates a new run. Earlier runs remain in SQLite. Reports query the selected current run. For archiving, stop the server and copy the database with any WAL files. Set NK_DB to a new file before starting a fresh database.

Physical reference flows are transient in simulation. Experiment summaries under evaluation/results stay outside operational data.

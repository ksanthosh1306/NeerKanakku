# Minute packets v1.0
Use the Packet schema at /docs and the [publisher](../hardware/publish.py). Each registered stream uses NK-P001, a device ID, a sensor ID, an asset ID and calibration version. Timestamps have a timezone and end on a whole minute. Send increasing sequence numbers and timestamps per sensor. Counter values are optional litres. Quality is GOOD, SUSPECT or BAD.

|ID|Asset|Type|Unit|
|---|---|---|---|
|S1, S2, S3|same|FLOW_RATE|L/min|
|In-T1, Out-T1 and T2 equivalents|T1 or T2|FLOW_RATE|L/min|
|Level-T1, Level-T2|T1 or T2|STORAGE|L|
|Run-T1, Run-T2|associated tank|PUMP|state (0/1)|
|Z1 through Z5|same|FLOW_RATE|L/min|
|A-Z1, B-Z1 and equivalents|zone|FLOW_RATE|L/min per sampled group in aggregate|

POST /api/register, then /api/telemetry with X-Device-Key. Use HARDWARE for real packets and IMPORTED for examples. SIMULATED is reserved for the clock. A complete frame closes at 26 channels. A later timestamp closes earlier partial frames as invalid. Replay ordered by minute across all devices through one gateway. Late or duplicate packets return 409. Resolve conflicts against readings before discarding queued data. A single partial minute stays pending until another arrives. Stale readings require review.

Optional TLS MQTT subscribes to neerkanakku/NK-P001/telemetry, QoS 1, port 8883, with JSON containing key and packet. Configure NK_MQTT_HOST and NK_MQTT_PASSWORD for broker account neerkanakku and NK_DEVICE_KEY for payload validation. Broker connectivity remains untested.

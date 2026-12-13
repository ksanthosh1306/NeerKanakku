# Simulation results

Ten held-out seeds per scenario. Rates are fractions.

## calibration

method | TP | FP | FN | TN | precision | recall | F1 | falseRate | latency | exactZones
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
h=4, n=2 | 5 | 5 | 0 | 90 | 0.5 | 1.0 | 0.6667 | 0.0526 | 2.2 | 1.0
h=6, n=3 | 5 | 0 | 0 | 95 | 1.0 | 1.0 | 1.0 | 0.0 | 3.0 | 1.0
h=9, n=4 | 5 | 0 | 0 | 95 | 1.0 | 1.0 | 1.0 | 0.0 | 4.0 | 1.0

## metrics

method | TP | FP | FN | TN | precision | recall | F1 | falseRate | latency | exactZones
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
Fixed 4 L | 60 | 40 | 10 | 890 | 0.6 | 0.8571 | 0.7059 | 0.043 | 1.7167 | 0.8333
Positive R | 70 | 910 | 0 | 20 | 0.0714 | 1.0 | 0.1333 | 0.9785 | 1.0 | 0.0
Bound + CUSUM | 60 | 10 | 10 | 920 | 0.8571 | 0.8571 | 0.8571 | 0.0108 | 3.0667 | 0.8333

## scenarios

scenario | hits | missed | false | latency | completeness
--- | --- | --- | --- | --- | ---
Normal | 0 | 0 | 0 | None | 1.0
Leak 5 | 0 | 10 | 0 | None | 1.0
Leak 10 | 10 | 0 | 0 | 3.4 | 1.0
Leak 15 | 10 | 0 | 0 | 3.0 | 1.0
Leak 20 | 10 | 0 | 0 | 3.0 | 1.0
Multiple leaks | 20 | 0 | 0 | 3.0 | 1.0
Demand surge | 0 | 0 | 0 | None | 1.0
Overflow | 0 | 0 | 0 | None | 1.0
Noise | 0 | 0 | 0 | None | 0.9615
Bias | 0 | 0 | 10 | None | 1.0
Drift | 0 | 0 | 0 | None | 0.9679
Offline | 0 | 0 | 0 | None | 0.9615
Missing | 0 | 0 | 0 | None | 0.9872
Outage | 0 | 0 | 0 | None | 0.5
Pump outage | 0 | 0 | 0 | None | 1.0
Intermittent | 0 | 0 | 0 | None | 1.0
Repair | 10 | 0 | 0 | 3.0 | 1.0
Flatline | 0 | 0 | 0 | None | 0.9641
Valve closed | 0 | 0 | 0 | None | 1.0
Source shortage | 0 | 0 | 0 | None | 1.0

- normalMAE_L = 1.25608
- volumeMAPE = 0.00244
- recovery = 1.0
- before_L = 5.41195
- after_L = 0.39129
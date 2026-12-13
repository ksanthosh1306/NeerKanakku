# Water accounting
Each timestamp ends one minute in IST. A meter reports interval-mean L/min, integrated as rate times elapsed seconds divided by 60. Gaps invalidate the interval. Longer gaps use one minute as a provisional contribution. Invalid totals, including missing readings represented by zero, must be excluded from performance claims.

Compute R = Vin − Vout − (Sfinal − Sinitial), in litres. Retain negative R. Percentage is undefined for inflow at or below 0.000001 L. Whole-system Vin sums S1–S3. Whole-system Vout sums estimated household volumes. Pump flows and tank-to-zone transfers remain internal. The ledger separately checks source to tank intake, tank storage, tank outlets to zone inlets and individual zones. Pipes stay full with constant storage. This assumption requires field validation.

For each stratum of N households and m sample meters, scale their measured total by N/m. Add both estimates per zone. Household demand has a common time pattern and group multipliers 0.8 and 1.3 with independent variation. The sample contributes to true demand. Default coverage is about 20%. Similarity within groups favours estimation. Household selection bias remains possible.

Supply follows hourly cycles with a five-minute filling window, scheduled distribution and rest. Pump requests may overlap supply. Aggregates assign midnight readings to the preceding day. Complete requires all 60 or 1,440 intervals. Validity also requires reliable inputs. Compare complete valid cycles at similar demand and schedules.

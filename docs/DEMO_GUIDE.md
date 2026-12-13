# Three-minute presentation script
Run the local app in English with default settings. Start at /#Project. Recording script scripts/record.py uses Chrome and Playwright FFmpeg, resets the simulated run and writes .local/demo.webm. Install recording support with python -m playwright install ffmpeg. No external upload is needed.

|Time|Action and narration|
|---|---|
|0:00–0:13|Project. How much of the water a Panchayat pumps reaches its households? NeerKanakku compares supply with storage and estimated consumption. All data here are simulated.|
|0:13–0:26|Network map. Three sources feed two tanks and five zones. Each branch has an inlet meter and two groups of sample households. Operators can export the synthetic layout as GeoJSON.|
|0:26–0:45|Overview, Start, Live sensors, Pause. Follow the changing tank volumes. Every minute the same validation rules check the measurements, their timestamps and their calibration records.|
|0:45–0:57|Water balance. Subtract household use and storage change from source intake. Small residuals are expected. The shaded interval shows the uncertainty allowance.|
|0:57–1:13|Simulator. Choose Leak, Z2, 15%, Apply scenario and Advance five minutes. This adds fifteen litres for every hundred litres of actual demand. The detector only sees meter packets.|
|1:13–1:34|Zones and Alerts. East Grove stays above its bound. The cumulative score flags that branch for inspection. Meter bias or unrecorded use could produce similar evidence.|
|1:34–2:08|Maintenance. Assign the alert and record the inspection. After corrective action, select Repair and reconnect in Simulator. Advance five minutes. Return to Maintenance. Verification checks three comparable intervals against the bound before closure.|
|2:08–2:29|Supply cycles and Validation. Separate complete cycles from interim totals. Across 200 simulations the detector found 60 of 70 affected zones. It missed the smallest leaks and flagged ten biased meters.|
|2:29–2:46|Hydraulics and District. EPANET provides separate pressure studies. Two synthetic snapshots illustrate how a district could compare service and data quality.|
|2:46–3:00|Overview and Project. The private repository contains the software and ESP32 contract. Bench calibration and a field pilot come next. NeerKanakku. Every Litre Accounted For.|

For other cases reset before each scenario. Demand surge raises sample use. Offline invalidates Z2. Outage queues packets until Repair. Overflow needs up to 105 simulated minutes. Acknowledge only after checking the affected boundary.

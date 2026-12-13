"""Record a three-minute, local-only operator walkthrough. Archives the previous simulation."""

import time, re
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    size = dict(width=1440, height=940)
    ctx = browser.new_context(
        viewport=size, record_video_dir=".local/video", record_video_size=size
    )
    page = ctx.new_page()
    base = "http://127.0.0.1:8000"
    page.request.post(base + "/api/control", data={"action": "Reset"})
    start = time.monotonic()
    page.goto(base + "/#Project")

    def at(n):
        page.wait_for_timeout(max(1, (n - time.monotonic() + start) * 1000))

    def go(n, name):
        at(n)
        page.locator("nav button").filter(has_text=re.compile("^" + name)).first.click()

    def click(n, label):
        at(n)
        page.get_by_role("button", name=label, exact=True).first.click()

    go(13, "Network map")
    go(26, "Overview")
    click(28, "Start")
    go(37, "Live sensors")
    click(42, "Pause")
    go(45, "Water balance")
    go(57, "Simulator")
    click(60, "Leak")
    click(65, "Apply scenario")
    click(68, "Advance")
    go(73, "Zones")
    go(84, "Alerts")
    go(94, "Maintenance")
    page.get_by_placeholder("Assigned to").fill("Demo operator")
    for i, (stage, msg) in enumerate(
        zip(
            [
                "Acknowledged",
                "Assigned",
                "Investigating",
                "Cause identified",
                "Corrective action",
                "Monitoring",
                "Verified",
                "Closed",
            ],
            [
                "Review Z2 readings",
                "Inspect East Grove",
                "Compare sample demand",
                "Simulated leak confirmed in demo",
                "Request virtual repair",
                "Check recovery",
                "Residual within bounds",
                "Simulation complete",
            ],
        )
    ):
        if i == 5:
            go(108, "Simulator")
            click(110, "Repair & reconnect")
            click(112, "Advance")
            go(115, "Maintenance")
        at([95, 97, 99, 102, 105, 116, 119, 122][i])
        page.get_by_placeholder("Inspection notes").fill(msg)
        click(time.monotonic() - start + 0.85, "Mark " + stage)
    go(128, "Supply cycles")
    go(136, "Validation")
    go(149, "Hydraulics")
    go(157, "District")
    go(166, "Overview")
    go(174, "Project")
    at(181)
    ctx.close()
    page.video.save_as(".local/demo.webm")
    browser.close()

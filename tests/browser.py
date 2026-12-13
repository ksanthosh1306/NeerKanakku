"""Run against a disposable local demo. Archives and resets the current virtual run."""

from playwright.sync_api import sync_playwright
from pathlib import Path
import re, os

url = os.getenv("NK_URL", "http://127.0.0.1:8000")
shots = Path("docs/screenshots")
shots.mkdir(parents=True, exist_ok=True)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("NK_BROWSER", "chrome"))
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    page.set_default_timeout(5000)
    errors = []
    page.on("pageerror", lambda x: errors.append(str(x)))

    def wait():
        page.wait_for_timeout(350)

    def click(label):
        page.get_by_role("button", name=label, exact=True).first.click()
        wait()

    def go(name):
        page.locator("nav button").filter(has_text=re.compile("^" + name)).first.click()
        wait()
        assert page.locator("article section").count(), (name, errors)

    def snap(name):
        page.mouse.move(2, 2)
        page.screenshot(path=shots / (name + ".png"))
        print(name, flush=True)

    def reset():
        page.request.post(url + "/api/control", data={"action": "Reset"})
        page.reload()
        page.locator("article").wait_for()

    page.goto(url)
    reset()
    for name, key in [
        ("Project", "project"),
        ("Overview", "overview"),
        ("Network map", "network"),
        ("Water balance", "balance"),
        ("Zones", "zones"),
        ("Live sensors", "sensors"),
        ("Supply cycles", "cycles"),
        ("Hydraulics", "hydraulics"),
        ("Validation", "validation"),
        ("District", "district"),
        ("Settings", "settings"),
        ("Reports", "reports"),
    ]:
        go(name)
        snap(key)
        if name == "Water balance":
            assert page.locator(".recharts-area").count() >= 2
            page.locator("section").first.screenshot(path=shots / "uncertainty.png")
        if name == "Live sensors":
            page.get_by_placeholder("Search sensors").fill("A-Z2")
            assert page.locator("tbody tr").count() == 1
    with page.expect_download() as d:
        click("CSV")
    assert "inflow" in d.value.path().read_text()
    go("Simulator")
    click("Start")
    page.wait_for_timeout(2400)
    click("Pause")
    click("Reset run")
    click("Leak")
    click("Apply scenario")
    click("Advance")
    snap("simulator")
    go("Alerts")
    assert "Suspected loss" in page.locator("article").inner_text()
    snap("alert")
    go("Maintenance")
    page.get_by_placeholder("Assigned to").fill("Demo operator")
    for stage in [
        "Acknowledged",
        "Assigned",
        "Investigating",
        "Cause identified",
        "Corrective action",
        "Monitoring",
        "Verified",
        "Closed",
    ]:
        if stage == "Monitoring":
            go("Simulator")
            click("Repair & reconnect")
            click("Advance")
            go("Maintenance")
        page.get_by_placeholder("Inspection notes").fill(
            "Simulated inspection • " + stage
        )
        click("Mark " + stage)
        assert not page.locator("[role=alert]").count()
    snap("maintenance")
    assert "Closed" in page.locator("tbody").inner_text()
    for case, expected in [
        ("Demand surge", "Demand increase"),
        ("Offline", "Sensor Offline"),
        ("Overflow", "Suspected overflow"),
        ("Outage", "Telemetry unavailable"),
    ]:
        go("Simulator")
        click("Reset run")
        click(case)
        click("Apply scenario")
        if case == "Overflow":
            page.get_by_label("Minutes", exact=True).fill("105")
            click("Advance")
            page.wait_for_timeout(950)
        go("Alerts")
        assert expected in page.locator("article").inner_text(), case
        if case == "Outage":
            go("Simulator")
            click("Repair & reconnect")
            assert "Telemetry unavailable" not in page.locator("article").inner_text()
    reset()
    go("Overview")
    click("தமிழ்")
    assert "ஊராட்சி" in page.locator("h1").inner_text()
    click("English")
    page.set_viewport_size(dict(width=390, height=844))
    wait()
    assert page.evaluate("document.body.scrollWidth<=innerWidth")
    snap("mobile")
    click("Menu")
    go("Simulator")
    page.get_by_label("Leak % of use").fill("200")
    click("Apply scenario")
    assert page.locator("[role=alert]").count()
    assert not errors, errors
    print("Browser acceptance passed")
    browser.close()

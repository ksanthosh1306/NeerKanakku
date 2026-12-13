import { hosted } from "./hosted";
import React, { useState, useEffect } from "react";
import { ArrowRight, Download, Printer } from "lucide-react";
import {
  api,
  fmt,
  time,
  pct,
  Panel,
  Badge,
  Table,
  Select,
  Chart,
  Tanks,
  Zones,
  Flow,
  Field,
  useData,
} from "./ui";
const ids = ["Z1", "Z2", "Z3", "Z4", "Z5"];
const unique = (a: any[]) => ["All", ...new Set(a)];
const unit = (x: any) => (x == null ? "—" : fmt(x, 2) + " L");
function Evidence({ z }: any) {
  return (
    <>
      <p>
        <Badge>{z.status}</Badge> {z.reason}
      </p>
      <p>
        Inspection priority{" "}
        <b>{z.detected ? "High" : z.valid ? "Routine" : "Check meter first"}</b>
      </p>
      <p>
        {z.detected
          ? "Inspect branch and connections. Check sample bias and authorised unmetered use before inferring leakage."
          : z.valid
            ? "Compare against the next completed cycle."
            : "Check telemetry before investigating loss."}
      </p>
    </>
  );
}
function MapView({ s, b, source, hydro }: any) {
  const [key, set] = useState("T1"),
    [layer, hide] = useState<string[]>([]),
    [filter, zone] = useState("All"),
    [zoom, scale] = useState(1);
  const a = s.assets,
    items: any[] = Object.values(a),
    n = a[key],
    links = items.filter((x) => x.parent);
  const color: any = {
    Tank: "#0566ce",
    Pump: "#8959bd",
    Valve: "#de8b15",
    Zone: "#009882",
    Source: "#148bbb",
    Households: "#577492",
    Junction: "#345479",
    Sensor: "#e49916",
    Pipe: "#64a4c7",
  };
  const visible = (x: any) =>
    filter === "All" || !/[Z]/.test(x.id) || x.id.includes(filter);
  const sensors = s.sensors.filter((v: any) => v.asset_id === key);
  return (
    <Panel
      title={
        hydro
          ? "EPANET • model layout"
          : "Synthetic network • offline schematic"
      }
      extra={
        !hydro && (
          <a
            onClick={
              hosted
                ? async (e) => {
                    e.preventDefault();
                    const a = document.createElement("a");
                    a.href = URL.createObjectURL(
                      new Blob([JSON.stringify(await api("geojson"))], {
                        type: "application/geo+json",
                      }),
                    );
                    a.download = "network.geojson";
                    a.click();
                    URL.revokeObjectURL(a.href);
                  }
                : undefined
            }
            href={hosted ? "#" : "/api/geojson?source=" + source}
            download="network.geojson"
          >
            GeoJSON ↓
          </a>
        )
      }
    >
      <div className="buttons">
        <Select list={["All", ...ids]} value={filter} set={zone} />
        {Object.keys(color).map((k) => (
          <label key={k} style={{ color: color[k] }}>
            <input
              type="checkbox"
              checked={!layer.includes(k)}
              onChange={() =>
                hide(
                  layer.includes(k)
                    ? layer.filter((y) => y !== k)
                    : [...layer, k],
                )
              }
            />
            {k}
          </label>
        ))}
        <button onClick={() => scale(Math.max(1, zoom - 0.25))}>−</button>
        <button onClick={() => scale(Math.min(3, zoom + 0.25))}>+</button>
      </div>
      <div className="grid">
        <div className="map">
          <svg
            viewBox="0 0 810 535"
            style={{ width: zoom * 100 + "%", minWidth: 560 }}
          >
            {!layer.includes("Pipe") &&
              links
                .filter(visible)
                .map((x) => (
                  <path
                    key={x.id}
                    d={`M${a[x.parent].x} ${a[x.parent].y} V${(a[x.parent].y + x.y) / 2} H${x.x} V${x.y}`}
                    fill="none"
                    stroke="#80b6d3"
                    strokeWidth="4"
                    strokeLinejoin="round"
                  />
                ))}
            {items
              .filter((x) => visible(x) && !layer.includes(x.type))
              .map((x) => {
                const z = b.zones.find((y: any) => y.id === x.id);
                return (
                  <g
                    key={x.id}
                    transform={`translate(${x.x} ${x.y})`}
                    className="pick"
                    onClick={() => set(x.id)}
                  >
                    <circle
                      r={key === x.id ? 28 : 22}
                      fill="white"
                      stroke={key === x.id ? "#163654" : "#d6e7ee"}
                      strokeWidth={2}
                    />
                    <circle
                      r={19}
                      fill={!hydro && z?.detected ? "#dc3645" : color[x.type]}
                    />
                    <text textAnchor="middle" fill="white" y={4}>
                      {x.id}
                    </text>
                    {!layer.includes("Sensor") &&
                      s.sensors.some((v: any) => v.asset_id === x.id) && (
                        <circle
                          cx={15}
                          cy={-15}
                          r={6}
                          fill="#ffbb36"
                          stroke="white"
                        />
                      )}
                    <text textAnchor="middle" y={36} fill="#233f59">
                      {x.name || x.type}
                    </text>
                  </g>
                );
              })}
          </svg>
        </div>
        <div>
          <h3>
            {n.type} • {key}
          </h3>
          <p>
            {n.lat.toFixed(5)}, {n.lon.toFixed(5)} • {n.elevation} m
          </p>
          {Object.entries(n)
            .slice(7)
            .map(([k, v]: any) => (
              <p key={k}>
                {k} <b>{v}</b>
              </p>
            ))}
          <p>
            Connected to{" "}
            {links
              .filter((x) => x.parent === key)
              .map((x) => x.id)
              .join(", ")}{" "}
            {n.parent}
          </p>
          {!hydro &&
            sensors.map((v: any) => (
              <p key={v.sensor_id}>
                {v.sensor_id} • {fmt(v.measurement_value)} {v.measurement_unit}{" "}
                <Badge>{v.health}</Badge>
              </p>
            ))}
          {!hydro && (
            <p>
              Inspections •{" "}
              {s.alerts.filter((v: any) => v.asset === key).length}
            </p>
          )}
        </div>
      </div>
    </Panel>
  );
}
const scenarioTamil: Record<string, string> = {
  Normal: "இயல்பு",
  Leak: "கசிவு",
  "Multiple leaks": "பல கசிவுகள்",
  "Demand surge": "தேவை அதிகரிப்பு",
  Overflow: "நிரம்பி வழிதல்",
  "Pump outage": "பம்ப் பழுது",
  "Source shortage": "நீர் பற்றாக்குறை",
  "Valve closed": "வால்வு மூடல்",
  Offline: "உணரி துண்டிப்பு",
  Missing: "தரவு விடுபாடு",
  Noise: "அளவீட்டு இரைச்சல்",
  Bias: "நிலையான பிழை",
  Drift: "அளவீட்டு விலகல்",
  Outage: "தொடர்பு துண்டிப்பு",
  Flatline: "மாறாத அளவீடு",
  Intermittent: "இடைவெளி விநியோகம்",
};
function Simulator({ s, b, post, sim, go, ta, pick }: any) {
  const [form, set] = useState(s.control),
    [minutes, setMin] = useState(5);
  if (!sim)
    return <Panel title="Virtual controls disabled for external sources" />;
  const send = (action: string, x = {}) =>
    post(
      "control",
      action === "Apply"
        ? { ...form, action }
        : { action, ...x, ...(action === "Advance" ? { minutes } : {}) },
    );
  const field = (k: string, label: string) => (
    <Field
      label={label}
      value={form[k]}
      set={(v: number) => set({ ...form, [k]: v })}
    />
  );
  return (
    <>
      <Panel
        title={ta ? "மெய்நிகர் சோதனை" : "Virtual controls • demonstration only"}
        extra={<Badge>{s.running ? "Running" : "Paused"}</Badge>}
      >
        <div className="buttons">
          {s.scenarios.map((v: string) => (
            <button
              key={v}
              className={form.scenario === v ? "primary" : ""}
              onClick={() => set({ ...form, scenario: v })}
            >
              {ta ? scenarioTamil[v] : v}
            </button>
          ))}
        </div>
        <div className="form">
          <label>
            {ta ? "மண்டலம்" : "Zone"}
            <Select
              list={ids}
              value={form.zone}
              set={(zone: string) => set({ ...form, zone })}
            />
          </label>
          {field("percent", ta ? "கசிவு %" : "Leak % of use")}
          {field("surge", ta ? "தேவை அதிகரிப்பு %" : "Demand increase %")}
          {field("duration", ta ? "காலம் (நிமி)" : "Duration (min)")}
          <label>
            {ta ? "வேகம்" : "Speed"}
            <Select
              list={[1, 2, 5, 10]}
              value={form.speed}
              set={(v: string) => {
                set({ ...form, speed: +v });
                send("Speed", { speed: +v });
              }}
            />
          </label>
        </div>
        <div className="buttons">
          <button className="primary" onClick={() => send("Apply")}>
            {ta ? "செயல்படுத்து" : "Apply scenario"}
          </button>
          <button
            onClick={() => {
              send("Repair");
              set({ ...form, scenario: "Normal" });
            }}
          >
            {ta ? "பழுதுபார்த்து இணை" : "Repair & reconnect"}
          </button>
          <button
            onClick={() => {
              send("Reset");
              set({ ...form, scenario: "Normal", speed: 1 });
            }}
          >
            {ta ? "மீட்டமை" : "Reset run"}
          </button>
          <Field
            label={ta ? "நிமிடங்கள்" : "Minutes"}
            value={minutes}
            set={setMin}
          />
          <button onClick={() => send("Advance")}>
            {ta ? "முன்னேற்று" : "Advance"}
          </button>
        </div>
        <p>
          Applying advances one minute. Start runs continuously. Overflow may
          need 90 minutes of filling. Reset archives this run.
        </p>
      </Panel>
      <div className="grid">
        <Panel
          title={ta ? "கண்காணிப்பு" : "Operator observations"}
          extra={
            <button onClick={() => go("Alerts")}>
              Alerts <ArrowRight />
            </button>
          }
        >
          <p>
            {b.phase} • {s.buffered} packets buffered • {pct(b.completeness)}{" "}
            healthy at last interval
          </p>
          <Zones
            b={b}
            ta={ta}
            pick={(id: string) => {
              pick(id);
              go("Zones");
            }}
          />
        </Panel>
        <Panel title={ta ? "உருவகப்படுத்தல் உள்ளீடுகள்" : "Simulation inputs"}>
          <h2>{ta ? scenarioTamil[s.control.scenario] : s.control.scenario}</h2>
          <p>
            {s.control.zone} • {s.age} min elapsed
          </p>
          <p>Scenario settings stay separate from detection.</p>
          {s.events.slice(0, 4).map((e: any) => {
            const a = JSON.parse(e.event);
            return (
              <p key={e.id}>
                #{e.id} {a.action || a.status || "Recovery"} {a.scenario}
              </p>
            );
          })}
        </Panel>
      </div>
    </>
  );
}
function Sensors({ s, b, source }: any) {
  const [q, set] = useState(""),
    [status, filter] = useState("All"),
    [id, pick] = useState("Z2");
  const [hist, err] = useData("readings/" + id + "?source=" + source, b.time);
  const rows = s.sensors.filter(
    (v: any) =>
      (status === "All" || v.health === status) &&
      [v.sensor_id, v.sensor_type, v.device_id]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  return (
    <>
      <Panel
        title={id + " • " + (hist?.at(-1)?.measurement_unit || "Readings")}
        extra={<Select list={Object.keys(b.health)} value={id} set={pick} />}
      >
        {err ||
          (hist && (
            <>
              <Chart data={hist} keys={["measurement_value"]} />
              <p>
                {hist
                  .slice(-5)
                  .map((v: any) => time(v.timestamp) + " " + v.health)
                  .join(" · ")}
              </p>
            </>
          ))}
      </Panel>
      <Panel
        title={source + " • monitoring points"}
        extra={
          <div className="buttons">
            <input
              placeholder="Search sensors"
              value={q}
              onChange={(e) => set(e.target.value)}
            />
            <Select
              list={unique(s.sensors.map((v: any) => v.health))}
              value={status}
              set={filter}
            />
          </div>
        }
      >
        <Table
          heads={[
            "ID",
            "Device",
            "Type",
            "Value",
            "Unit",
            "Last IST",
            "Calibration",
            "Health",
          ]}
          onPick={(i: number) => pick(rows[i].sensor_id)}
          rows={rows.map((v: any) => [
            v.sensor_id,
            v.device_id,
            v.sensor_type,
            v.measurement_value,
            v.measurement_unit,
            time(v.timestamp),
            v.calibration_version,
            <Badge>{v.health}</Badge>,
          ])}
        />
      </Panel>
    </>
  );
}
function Work({ s, post, sim, page }: any) {
  const [filters, set] = useState<any>({}),
    [id, pick] = useState(0),
    [owner, assign] = useState(""),
    [notes, note] = useState("");
  const rows = s.alerts.filter((a: any) =>
    Object.entries(filters).every(
      ([k, v]) =>
        v === "All" || !v || (k === "time" ? a.time.startsWith(v) : a[k] === v),
    ),
  );
  const a = rows.find((v: any) => v.id === id) || rows[0],
    next = a && s.stages[s.stages.indexOf(a.status) + 1];
  return (
    <>
      <Panel title="NK-P001 • inspection queue">
        <div className="form">
          {["asset", "severity", "status", "category"].map((k) => (
            <label key={k}>
              {k}
              <Select
                list={unique(s.alerts.map((v: any) => v[k]))}
                value={filters[k] || "All"}
                set={(v: string) => set({ ...filters, [k]: v })}
              />
            </label>
          ))}
          <Field
            label="Date"
            type="date"
            value={filters.time || ""}
            set={(v: string) => set({ ...filters, time: v })}
          />
        </div>
        <Table
          heads={[
            "#",
            "IST",
            "Area",
            "Finding",
            "Severity",
            "Residual",
            "Bound",
            "Stage",
            "Owner",
          ]}
          rows={rows.map((v: any) => [
            v.id,
            time(v.time),
            v.asset,
            v.category,
            <Badge>{v.severity}</Badge>,
            v.residual,
            v.bound,
            v.status,
            v.owner,
          ])}
          onPick={(i: number) => {
            pick(rows[i].id);
            assign("");
            note("");
          }}
        />
      </Panel>
      {a && (
        <Panel
          title={"#" + a.id + " • " + a.asset + " / " + a.category}
          extra={<Badge>{a.status}</Badge>}
        >
          <p>
            {a.reason} • {a.evidence} evidence
          </p>
          <p>
            {a.action}. Alternative explanation — {a.alternative}.
          </p>
          <p>
            Before {unit(a.residual)} • After {unit(a.after)} • {a.owner}{" "}
            {a.notes}
          </p>
          {next && sim && (
            <form
              className="buttons"
              onSubmit={async (e) => {
                e.preventDefault();
                if (
                  await post("work/" + a.id, {
                    owner: owner || a.owner,
                    notes,
                    status: next,
                  })
                )
                  note("");
              }}
            >
              <input
                required
                placeholder="Assigned to"
                value={owner || a.owner}
                onChange={(e) => assign(e.target.value)}
              />
              <input
                required
                placeholder="Inspection notes"
                value={notes}
                onChange={(e) => note(e.target.value)}
              />
              <button className="primary">Mark {next}</button>
            </form>
          )}
          <p>{s.stages.join(" → ")}</p>
        </Panel>
      )}
    </>
  );
}
function Reports({ s, source, page }: any) {
  const [start, from] = useState(s.now.slice(0, 10)),
    [end, to] = useState(start),
    [tab, select] = useState(page === "Reports" ? "Daily" : "Cycles");
  const [data, error] = useData(
    "reports?source=" + source + "&start=" + start + "&end=" + end,
    s.now,
  );
  const rows = data?.[tab] || [],
    heads = Object.keys(rows[0] || {});
  function download() {
    const csv = [heads, ...rows.map(Object.values)]
      .map((r) =>
        r
          .map(
            (v: any) =>
              '"' +
              (typeof v === "string" && /^[=+@\-\t\r]/.test(v) ? "'" : "") +
              String(v ?? "").replaceAll('"', '""') +
              '"',
          )
          .join(","),
      )
      .join("\r\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = source + "-" + tab + ".csv";
    a.click();
    URL.revokeObjectURL(a.href);
  }
  return (
    <Panel
      title={tab + " • " + source}
      extra={
        <div className="buttons">
          <button disabled={!rows.length} onClick={download}>
            <Download />
            CSV
          </button>
          <button onClick={() => window.print()}>
            <Printer />
            Print
          </button>
        </div>
      }
    >
      <div className="form">
        <Field label="From" type="date" value={start} set={from} />
        <Field label="Through" type="date" value={end} set={to} />
        {page === "Reports" && (
          <Select list={Object.keys(data || {})} value={tab} set={select} />
        )}
      </div>
      <p>
        Volumes in L • pump runtime in minutes • incomplete periods are
        provisional. Pump window 00–55, distribution 05–{5 + s.settings.supply}{" "}
        each hour.
      </p>
      {error || <Table heads={heads} rows={rows.map(Object.values)} />}
    </Panel>
  );
}
function Studies(props: any) {
  const hyd = props.page === "Hydraulics",
    [data, e] = useData("studies/" + (hyd ? "hydraulics" : "metrics")),
    [caseName, select] = useState("Normal"),
    [minute, set] = useState(6);
  if (!data) return <p>{e || "Not evaluated"}</p>;
  if (!hyd)
    return (
      <>
        <Panel title="Held-out simulation • zone events">
          <Table
            heads={Object.keys(data.metrics[0])}
            rows={data.metrics.map(Object.values)}
          />
          <p>
            Rates are fractions. Latency is measured in simulated minutes among
            detected events. Bias can resemble sustained loss.
          </p>
        </Panel>
        <Panel title="Scenario breakdown">
          <Table
            heads={Object.keys(data.scenarios[0])}
            rows={data.scenarios.map(Object.values)}
          />
        </Panel>
      </>
    );
  const v = data[caseName][minute];
  return (
    <>
      <Panel
        title="WNTR / EPANET 2.2"
        extra={
          <Select list={Object.keys(data)} value={caseName} set={select} />
        }
      >
        <p>
          Reference network • pressure-dependent demand • 60 min • steady
          hydraulic steps, no filling transients. Separate from live settings.
        </p>
        <label>
          Minute {v.minute}
          <input
            type="range"
            min="0"
            max="12"
            value={minute}
            onChange={(e) => set(+e.target.value)}
          />
        </label>
        <Table
          heads={["Zone", "Pressure m", "Branch L/min", "Demand L/min"]}
          rows={ids.map((z) => [
            z,
            v.pressure[z],
            v.flow[(ids.indexOf(z) < 3 ? "J1" : "J2") + "_V" + z],
            v.demand[z],
          ])}
        />
        <p>
          Tank levels • T1 {fmt(v.level.T1)} m / T2 {fmt(v.level.T2)} m
        </p>
      </Panel>
      <MapView {...props} hydro />
    </>
  );
}
function District({ b, s }: any) {
  const [data, e] = useData("district");
  return (
    <Panel title="Synthetic district • NK-P001 live source and two reference snapshots">
      {e || (
        <Table
          heads={[
            "Panchayat",
            "Homes",
            "Supply L/min",
            "Healthy",
            "Flagged zones",
            "Pending",
          ]}
          rows={[
            [
              s.source + " NK-P001",
              s.settings.homes.reduce((a: number, b: number) => a + b),
              b.delivered,
              pct(b.completeness),
              b.zones.filter((z: any) => z.detected).length,
              s.alerts.filter((a: any) => a.status !== "Closed").length,
            ],
            ...(data || []).map((v: any) => [
              v.id,
              v.homes,
              v.delivered,
              pct(v.quality),
              v.flags,
              v.pending,
            ]),
          ]}
        />
      )}
    </Panel>
  );
}
function Settings({ s, post, choose, source, language, sim }: any) {
  const [c, set] = useState(s.settings);
  return (
    <Panel title="NK-P001 • local operator">
      <div className="buttons">
        <Select
          list={hosted ? ["SIMULATED"] : ["SIMULATED", "HARDWARE", "IMPORTED"]}
          value={source}
          set={choose}
        />
        <button onClick={language}>English / தமிழ்</button>
      </div>
      <p>
        Fixed boundaries • S1 + S2 → T1 → Z1–Z3, S3 → T2 → Z4–Z5. Adjust virtual
        meters, demand and schedules below.
      </p>
      {sim && (
        <>
          <div className="form">
            {ids.map((z, i) => (
              <Field
                key={z}
                label={z + " homes"}
                value={c.homes[i]}
                set={(v: number) =>
                  set({
                    ...c,
                    homes: c.homes.map((x: number, j: number) =>
                      i === j ? v : x,
                    ),
                  })
                }
              />
            ))}
            {Object.keys(c)
              .slice(1)
              .map((k) => (
                <Field
                  key={k}
                  label={
                    (
                      {
                        capacity: "Tank capacity L",
                        pump: "Pump L/min",
                        supply: "Supply min/hour",
                        noise: "Meter noise (fraction)",
                        sample: "Sample fraction",
                        threshold: "CUSUM threshold",
                        cooldown: "Cooldown min",
                      } as any
                    )[k] || k
                  }
                  value={c[k]}
                  set={(v: number) => set({ ...c, [k]: v })}
                />
              ))}
          </div>
          <button
            className="primary"
            onClick={() =>
              post("control", { action: "Configure", settings: c })
            }
          >
            Save & start new run
          </button>
        </>
      )}
    </Panel>
  );
}
export function Other(p: any) {
  const { s, b, zone, pick, page, go } = p;
  switch (page) {
    case "Network map":
      return <MapView {...p} />;
    case "Simulator":
      return <Simulator {...p} />;
    case "Settings":
      return <Settings {...p} />;
    case "Hydraulics":
    case "Validation":
      return <Studies {...p} />;
    case "District":
      return <District {...p} />;
    case "Supply cycles":
    case "Reports":
      return <Reports {...p} />;
    case "Alerts":
    case "Maintenance":
      return <Work {...p} />;
    case "Live sensors":
      return <Sensors {...p} />;
    case "Water balance":
      return (
        <>
          <Panel
            title="Residual and uncertainty • L"
            extra={<Badge>{b.valid ? "Valid" : "Invalid"}</Badge>}
          >
            <Chart data={s.history} band keys={["residual"]} />
            <p>
              R = inflow − consumption − storage change • {pct(b.completeness)}{" "}
              healthy • standard uncertainty {unit(b.standard)} • interval [
              {fmt(b.lower)}, {fmt(b.upper)}] L
            </p>
          </Panel>
          <Panel title="Boundary ledger • current minute">
            <Table
              heads={[
                "Boundary",
                "In L",
                "Out L",
                "ΔS L",
                "R L",
                "R %",
                "± L",
                "Valid",
              ]}
              rows={[
                "Panchayat",
                "Sources → tanks",
                "Tank 1",
                "Tank 2",
                "Tanks → zones",
                ...ids,
              ].map((k, i) => {
                const v = [b, b.source, ...b.tanks, b.network, ...b.zones][i];
                return [
                  k,
                  v.inflow,
                  v.outflow,
                  v.delta,
                  v.residual,
                  v.percent,
                  v.bound,
                  v.valid,
                ];
              })}
            />
          </Panel>
          <div className="grid">
            <Panel title="Inflow and estimated use • L">
              <Chart data={s.history} keys={["inflow", "outflow"]} />
            </Panel>
            <Panel title="Storage • L">
              <Chart data={s.history} keys={["stored"]} />
            </Panel>
          </div>
          <Flow b={b} />
          <button onClick={() => go("Reports")}>
            Compare daily and cycle reports
          </button>
        </>
      );
    case "Zones": {
      const z = b.zones[ids.indexOf(zone)];
      return (
        <>
          <Panel title="Monitored boundaries">
            <Zones b={b} pick={pick} />
          </Panel>
          <Panel
            title={zone + " • " + z.name}
            extra={<Select list={ids} value={zone} set={pick} />}
          >
            <Evidence z={z} />
            <Table
              heads={[
                "Sample homes",
                "Coverage",
                "Metered L",
                "Estimated L",
                "Standard u L",
                "Residual L",
                "Bound L",
              ]}
              rows={[
                [
                  z.sampled,
                  pct(z.sampled / z.homes),
                  z.sample,
                  z.outflow,
                  z.estimate_u,
                  z.residual,
                  z.bound,
                ],
              ]}
            />
            <p>
              Two demand groups weighted by household count. Sample estimates
              can be biased by uneven participation.
            </p>
          </Panel>
        </>
      );
    }
    default:
      return (
        <section className="hero">
          <small>KKH-13 • Kanniyakumari Hackathon</small>
          <h1>
            NeerKanakku
            <br />
            நீர்க்கணக்கு
          </h1>
          <h2>Every Litre Accounted For.</h2>
          <p>
            Map water sources, storage and household demand in one Panchayat.
            Track discrepancies, inspect zones and verify repairs using
            uncertainty-aware water accounting.
          </p>
          <p>
            Working software demonstration with synthetic data. Physical devices
            and field testing are pending.
          </p>
          <button className="primary" onClick={() => go("Overview")}>
            Open dashboard <ArrowRight />
          </button>
        </section>
      );
  }
}

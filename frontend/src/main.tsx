import { hosted } from "./hosted";
import React, { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Droplets,
  LayoutDashboard,
  Map,
  ChartNoAxesCombined,
  Layers,
  RadioTower,
  Bell,
  Timer,
  SlidersHorizontal,
  GitFork,
  Wrench,
  FileChartColumn,
  FlaskConical,
  Building2,
  Settings,
  BookOpen,
  Menu,
  Play,
  Pause,
  Clock3,
  CalendarDays,
  Waves,
  ArrowRight,
  ArrowDownUp,
  GlassWater,
  Activity,
  ShieldCheck,
  Languages,
  MapPin,
} from "lucide-react";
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
} from "./ui";
import { Other } from "./pages";
import "@fontsource-variable/inter";
import "./style.css";
const names = [
  "Overview",
  "Network map",
  "Water balance",
  "Zones",
  "Live sensors",
  "Alerts",
  "Supply cycles",
  "Simulator",
  "Hydraulics",
  "Maintenance",
  "Reports",
  "Validation",
  "District",
  "Settings",
  "Project",
];
const tamil = [
  "கண்ணோட்டம்",
  "வலையமைப்பு",
  "நீர் கணக்கு",
  "மண்டலங்கள்",
  "உணரிகள்",
  "எச்சரிக்கைகள்",
  "விநியோக சுழற்சி",
  "உருவகப்படுத்தல்",
  "நீரியல்",
  "பராமரிப்பு",
  "அறிக்கைகள்",
  "சோதனை",
  "மாவட்டம்",
  "அமைப்புகள்",
  "திட்டம்",
];
const icons = [
  LayoutDashboard,
  Map,
  ChartNoAxesCombined,
  Layers,
  RadioTower,
  Bell,
  Timer,
  SlidersHorizontal,
  GitFork,
  Wrench,
  FileChartColumn,
  FlaskConical,
  Building2,
  Settings,
  BookOpen,
];
function App() {
  const activeSource = React.useRef("SIMULATED");

  const [s, set] = useState<any>(),
    [err, error] = useState(""),
    [failed, fail] = useState(""),
    [page, nav] = useState(location.hash.slice(1) || "Overview"),
    [open, toggle] = useState(false),
    [ta, lang] = useState(localStorage.lang === "ta"),
    [source, choose] = useState("SIMULATED"),
    [zone, pick] = useState("Z2"),
    [range, period] = useState("60 min");
  activeSource.current = source;
  const go = (x: string) => {
    location.hash = x;
    nav(x);
    toggle(false);
    error("");
    window.scrollTo(0, 0);
  };
  async function refresh() {
    try {
      const snapshot = await api("state?source=" + source);
      if (activeSource.current !== snapshot.source) return;
      set(snapshot);
      fail("");
    } catch (e: any) {
      fail(e.message);
    }
  }
  async function post(path: string, data: any) {
    try {
      error("");
      const result = await api(path, data);
      if (hosted) {
        set(result);
        fail("");
      } else await refresh();
      return true;
    } catch (e: any) {
      error(e.message);
      return false;
    }
  }
  useEffect(() => {
    set(undefined);
    refresh();
    const stream = hosted ? null : new EventSource("/api/live");
    if (stream) stream.onmessage = refresh;
    const poll = hosted ? undefined : setInterval(refresh, 6000);
    window.onhashchange = () =>
      nav(decodeURIComponent(location.hash.slice(1)) || "Overview");
    return () => {
      stream?.close();
      clearInterval(poll);
    };
  }, [source]);
  useEffect(() => {
    if (!hosted || !s?.running || err || failed) return;
    const speed = s.control.speed;
    const timer = setTimeout(
      () =>
        post("control", {
          action: "Advance",
          minutes: Math.max(1, Math.ceil(speed / 2)),
        }),
      speed === 1 ? 2000 : 1000,
    );
    return () => clearTimeout(timer);
  }, [s, err, failed]);
  if (!s || s.source !== source)
    return (
      <div className="loading">{failed || "Connecting to NeerKanakku…"}</div>
    );
  const b = s.current,
    t = s.totals,
    sim = source === "SIMULATED",
    labels = ta ? tamil : names,
    idx = Math.max(0, names.indexOf(decodeURIComponent(page))),
    title = labels[idx];
  const pending = s.alerts.filter((a: any) => a.status !== "Closed").length;
  const run = () => post("control", { action: s.running ? "Pause" : "Start" });
  const language = () => {
    document.documentElement.lang = ta ? "en" : "ta";
    localStorage.lang = ta ? "en" : "ta";
    lang(!ta);
  };
  const selectZone = (z: string) => {
    pick(z);
    go("Zones");
  };
  const props = {
    s,
    b,
    go,
    post,
    zone,
    pick,
    ta,
    language,
    choose,
    source,
    sim,
    run,
    page: names[idx],
  };
  return (
    <div className={ta ? "ta" : ""}>
      {open && <div className="shade" onClick={() => toggle(false)} />}
      <aside className={open ? "open" : ""}>
        <div className="brand">
          <i>
            <Droplets size={27} />
          </i>
          <div>
            Neer<span>Kanakku</span>
            <small>நீர்க்கணக்கு</small>
          </div>
        </div>
        <nav>
          {labels.map((name, i) => {
            const Icon = icons[i];
            return (
              <React.Fragment key={name}>
                {[0, 7, 11].includes(i) && (
                  <h5>
                    {
                      (ta
                        ? ["கண்காணிப்பு", "செயல்பாடு", "நிர்வாகம்"]
                        : ["Monitoring", "Operations", "System"])[
                        [0, 7, 11].indexOf(i)
                      ]
                    }
                  </h5>
                )}
                <button
                  className={i === idx ? "active" : ""}
                  onClick={() => go(names[i])}
                >
                  <Icon size={17} />
                  {name}
                  {i === 5 && pending > 0 && <em>{pending}</em>}
                </button>
              </React.Fragment>
            );
          })}
        </nav>
        <div className="profile">
          <strong>NK</strong>
          <div>
            {ta ? "இயக்குநர்" : "Demo operator"}
            <small>
              NK-P001 • {hosted ? "Browser demo" : ta ? "உள்ளூர்" : "Local"}
            </small>
          </div>
        </div>
      </aside>
      <main>
        <header>
          <button
            className="mobile"
            aria-label="Menu"
            onClick={() => toggle(true)}
          >
            <Menu />
          </button>
          <MapPin size={18} />
          <b>{ta ? "மாதிரி ஊராட்சி" : "Pilot Panchayat"}</b>
          <span className="location">/ &nbsp; Kanniyakumari</span>
          <div className="spacer" />
          <span className="sim">
            <FlaskConical size={14} />
            {sim ? (ta ? "மாதிரி தரவு" : "Simulated data") : source}
          </span>
          <button className="plain" onClick={language}>
            <Languages size={17} />
            {ta ? "English" : "தமிழ்"}
          </button>
          <button
            className="plain"
            aria-label="Notifications"
            onClick={() => go("Alerts")}
          >
            <Bell size={19} />
          </button>
        </header>
        <article>
          {hosted && (
            <small>
              Interactive simulation • Changes stay in this tab. Use fictional
              names and notes only.
            </small>
          )}
          {(err || failed) && (
            <div className="error" role="alert">
              {err || failed}
              <button
                onClick={() => {
                  error("");
                  refresh();
                }}
              >
                Retry connection
              </button>
            </div>
          )}
          <div className="title">
            <div>
              <h1>
                {idx === 0
                  ? ta
                    ? "ஊராட்சி கண்ணோட்டம்"
                    : "Panchayat overview"
                  : title}
              </h1>
              <div className="subtitle">
                <CalendarDays size={15} />
                {new Date(s.now).toLocaleDateString("en-GB", {
                  day: "numeric",
                  month: "short",
                  year: "numeric",
                  timeZone: "Asia/Kolkata",
                })}
                <Clock3 size={15} />
                {time(s.now)} IST <span>•</span>{" "}
                {sim
                  ? s.running
                    ? ta
                      ? "இயங்குகிறது"
                      : "Simulation running"
                    : ta
                      ? "இடைநிறுத்தம்"
                      : "Simulation paused"
                  : source}
              </div>
            </div>
            {sim && (
              <div className="buttons">
                <button onClick={run}>
                  {s.running ? <Pause /> : <Play />}
                  {s.running
                    ? ta
                      ? "நிறுத்து"
                      : "Pause"
                    : ta
                      ? "தொடங்கு"
                      : "Start"}
                </button>
                <button
                  className="primary"
                  onClick={() => (idx === 7 ? go("Overview") : go("Simulator"))}
                >
                  {idx === 7 ? <LayoutDashboard /> : <SlidersHorizontal />}
                  {labels[idx === 7 ? 0 : 7]}
                </button>
              </div>
            )}
          </div>
          {s.stale && (
            <div className="error">
              Telemetry unavailable • {s.buffered} buffered packets. Last known
              balances are stale. Investigation suspended.
            </div>
          )}
          {!b && ![13, 14, 6, 10, 11].includes(idx) ? (
            <Panel title="Waiting for a completed telemetry interval">
              <p>Register monitoring points or return to Settings.</p>
              <button onClick={() => choose("SIMULATED")}>
                Return to simulator
              </button>
            </Panel>
          ) : idx === 0 ? (
            <>
              <div className="cards">
                {[
                  [
                    ta ? "இன்று எடுக்கப்பட்டது" : "Pumped today",
                    t.pumped,
                    "inflow",
                    ArrowDownUp,
                    "#1575e5",
                    ta ? "நீர் ஆதாரங்கள்" : "All sources",
                  ],
                  [
                    ta ? "தற்போதைய இருப்பு" : "Current storage",
                    b.stored,
                    "stored",
                    GlassWater,
                    "#009e92",
                    pct(b.stored / s.settings.capacity / 2) +
                      (ta ? " நிரம்பியது" : " of capacity"),
                  ],
                  [
                    ta ? "இன்று விநியோகம்" : "Distributed today",
                    t.delivered,
                    "delivered",
                    Waves,
                    "#7162d6",
                    ta ? "அனைத்து மண்டலங்கள்" : "All zones",
                  ],
                  [
                    ta ? "கணக்கில் வராத நீர்" : "Unaccounted today",
                    t.residual,
                    "residual",
                    Activity,
                    "#df8b23",
                    "± " + fmt(t.bound, 0) + " L " + (ta ? "வரம்பு" : "bound"),
                  ],
                ].map(([label, val, key, Icon, color, note]: any) => (
                  <section key={label} className="metric">
                    <div>
                      <i style={{ color, background: color + "13" }}>
                        <Icon size={18} />
                      </i>
                      {label}
                    </div>
                    <strong>
                      {fmt(val, 0)} <small>L</small>
                    </strong>
                    <div className="mini">
                      <Chart
                        small
                        data={s.history.slice(-32)}
                        keys={[key]}
                        color={color}
                      />
                    </div>
                    <small>{note}</small>
                  </section>
                ))}
              </div>
              {!t.valid && (
                <p className="error">
                  Incomplete daily readings • provisional totals only
                </p>
              )}
              <div className="grid">
                <Panel
                  title={ta ? "நீர் ஓட்டம்" : "Water flow trends"}
                  extra={
                    <Select
                      list={["30 min", "60 min", "120 min"]}
                      value={range}
                      set={period}
                    />
                  }
                >
                  <div className="units">L/min</div>
                  <Chart
                    data={s.history.slice(-parseInt(range))}
                    keys={["inflow", "delivered"]}
                    height={245}
                  />
                </Panel>
                <Tanks {...props} />
              </div>
              <Panel
                title={ta ? "மண்டல நிலை" : "Zone performance"}
                extra={
                  <button className="link" onClick={() => go("Zones")}>
                    {ta ? "அனைத்தும்" : "View zones"} <ArrowRight />
                  </button>
                }
              >
                <Zones b={b} pick={selectZone} ta={ta} />
              </Panel>
              <div className="grid">
                <Flow b={b} />
                <Panel title="Operations">
                  <p>
                    Estimated use today <b>{fmt(t.consumed)} L</b>
                  </p>
                  <p>
                    Supply stage <b>{b.phase}</b>
                  </p>
                  <p>
                    Healthy sensors{" "}
                    <b>
                      {
                        s.sensors.filter((a: any) => a.health === "Healthy")
                          .length
                      }{" "}
                      / {Object.keys(b.health).length}
                    </b>
                  </p>
                  <p>
                    Suspected zones{" "}
                    <b>{b.zones.filter((z: any) => z.detected).length}</b>
                  </p>
                  <p>
                    Open inspections <b>{pending}</b>
                  </p>
                </Panel>
              </div>
              <Panel title="Recent alerts & maintenance">
                <Table
                  heads={["IST", "Boundary", "Finding", "Stage", "Notes"]}
                  rows={s.alerts
                    .slice(0, 5)
                    .map((a: any) => [
                      time(a.time),
                      a.asset,
                      a.category,
                      a.status,
                      a.notes,
                    ])}
                />
              </Panel>
            </>
          ) : (
            <Other {...props} key={idx + source} />
          )}
          <footer>
            NeerKanakku • KKH-13 &nbsp; / &nbsp;{" "}
            {sim ? "Synthetic network • Every Litre Accounted For." : source}
          </footer>
        </article>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);

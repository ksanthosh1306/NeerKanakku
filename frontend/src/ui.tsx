import { hosted, request } from "./hosted";
import React, { useState, useEffect } from "react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ReferenceLine,
  Sankey,
} from "recharts";
import { ArrowUpRight, Activity, ArrowRight } from "lucide-react";

export const fmt = (n: any, d = 1) =>
  typeof n === "number"
    ? n.toLocaleString("en-IN", { maximumFractionDigits: d })
    : (n ?? "—");
export const time = (s: string) => s?.slice(11, 16);
export const pct = (n: number) => fmt(n * 100) + "%";
export async function api(path: string, data?: any) {
  if (hosted) return request(path, data);
  const r = await fetch(
    "/api/" + path,
    data
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        }
      : {},
  );
  if (!r.ok) {
    const e = await r.json();
    throw Error(
      typeof e.detail === "string" ? e.detail : JSON.stringify(e.detail),
    );
  }
  return r.json();
}
export function useData(path: string, key: any = "") {
  const [data, set] = useState<any>(),
    [error, fail] = useState("");
  useEffect(() => {
    let live = true;
    api(path)
      .then((x) => {
        if (live) {
          set(x);
          fail("");
        }
      })
      .catch((e) => {
        if (live) fail(e.message);
      });
    return () => {
      live = false;
    };
  }, [path, key]);
  return [data, error] as const;
}
export function Panel({ title, extra, children, cls = "" }: any) {
  return (
    <section className={cls}>
      <div className="paneltitle">
        <h3>{title}</h3>
        {extra}
      </div>
      {children}
    </section>
  );
}
export function Badge({ children: v }: any) {
  return (
    <span
      className={
        "badge " +
        (/Healthy|Normal|Verified|Running|Closed|Valid|சீராக/.test(v)
          ? "green"
          : /Critical|High|loss|Offline|Fault|Invalid/.test(v)
            ? "red"
            : "amber")
      }
    >
      {v}
    </span>
  );
}
export function Table({ heads, rows, onPick }: any) {
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr>
            {heads.map((h: string) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r: any, i: number) => (
            <tr
              key={i}
              className={onPick ? "pick" : ""}
              onClick={() => onPick?.(i)}
            >
              {r.map((v: any, j: number) => (
                <td key={j}>
                  {typeof v === "boolean"
                    ? String(v)
                    : typeof v === "number"
                      ? fmt(v, 2)
                      : (v ?? "—")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {!rows.length && <p className="empty">No matching records</p>}
    </div>
  );
}
export function Select({ list, value, set, label }: any) {
  return (
    <select
      aria-label={label || "Select"}
      value={value}
      onChange={(e) => set(e.target.value)}
    >
      {list.map((x: any) => (
        <option key={x}>{x}</option>
      ))}
    </select>
  );
}
export function Field({ label, value, set, type = "number" }: any) {
  return (
    <label>
      {label}
      <input
        type={type}
        value={value}
        onChange={(e) =>
          set(type === "number" ? Number(e.target.value) : e.target.value)
        }
      />
    </label>
  );
}
const colors = ["#1674e8", "#00a88e", "#e49422", "#9269ed"];
export function Chart({
  data,
  keys,
  small = false,
  color,
  band = false,
  height = 240,
}: any) {
  const id = React.useId().replace(/:/g, "");
  return (
    <div style={{ height: small ? 42 : height, minWidth: 0 }}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart
          data={data.map((d: any) => ({
            ...d,
            clock: time(d.time || d.timestamp),
            range: [-d.bound, d.bound],
          }))}
          margin={
            small
              ? { left: 0, right: 0, top: 4, bottom: 0 }
              : { left: 0, right: 18, top: 12, bottom: 0 }
          }
        >
          <defs>
            {keys.map((k: string, i: number) => (
              <linearGradient id={id + i} key={k} x1="0" y1="0" x2="0" y2="1">
                <stop
                  offset="0"
                  stopColor={color || colors[i]}
                  stopOpacity=".22"
                />
                <stop
                  offset="1"
                  stopColor={color || colors[i]}
                  stopOpacity=".015"
                />
              </linearGradient>
            ))}
          </defs>
          {!small && (
            <CartesianGrid
              vertical={false}
              stroke="#e2e9f2"
              strokeDasharray="4 4"
            />
          )}
          <XAxis
            dataKey="clock"
            hide={small}
            minTickGap={32}
            axisLine={false}
            tickLine={false}
            tickMargin={9}
          />
          <YAxis
            hide={small}
            width={58}
            axisLine={false}
            tickLine={false}
            domain={["auto", "auto"]}
          />
          {!small && (
            <Tooltip
              formatter={(v: any) =>
                Array.isArray(v) ? v.map((x) => fmt(x)).join(" to ") : fmt(v, 2)
              }
            />
          )}
          {!small && (
            <Legend
              verticalAlign="top"
              align="left"
              iconType="circle"
              iconSize={8}
              wrapperStyle={{ paddingLeft: 22, paddingBottom: 12 }}
            />
          )}
          {band && (
            <Area
              dataKey="range"
              name="Uncertainty ±"
              fill="#b1dcd7"
              stroke="#47ad9f"
              fillOpacity={0.55}
              isAnimationActive={false}
            />
          )}
          {keys.map((k: string, i: number) => (
            <Area
              key={k}
              name={
                (
                  {
                    inflow: "Source inflow",
                    delivered: "Distributed",
                    outflow: "Est. consumption",
                    residual: "Residual",
                    stored: "Stored water",
                  } as any
                )[k] || k
              }
              dataKey={k}
              type="monotone"
              stroke={color || colors[i]}
              strokeWidth={small ? 1.7 : 2.4}
              fill={"url(#" + id + i + ")"}
              dot={false}
              isAnimationActive={false}
            />
          ))}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
export function Zones({ b, pick, ta = false }: any) {
  return (
    <Table
      heads={
        ta
          ? [
              "மண்டலம்",
              "வீடுகள்",
              "விநியோகம் L",
              "பயன்பாடு L",
              "மீதம் L",
              "வரம்பு L",
              "நிலை",
              "",
            ]
          : [
              "Distribution zone",
              "Homes",
              "Delivered L",
              "Est. use L",
              "Residual L",
              "Bound L",
              "Status",
              "",
            ]
      }
      rows={b.zones.map((z: any) => [
        <b>{z.name}</b>,
        z.homes,
        z.inflow,
        z.outflow,
        z.residual,
        "± " + fmt(z.bound, 2),
        <Badge>{ta && z.status === "Normal" ? "சீராக" : z.status}</Badge>,
        <button className="link" aria-label={z.name} onClick={() => pick(z.id)}>
          <ArrowUpRight size={16} />
        </button>,
      ])}
    />
  );
}
export function Tanks({ s, b, ta }: any) {
  return (
    <Panel
      title={ta ? "தொட்டி இருப்பு" : "Tank storage"}
      extra={<span className="muted">OHT • L</span>}
    >
      <div className="tanks">
        {b.tanks.map((t: any, i: number) => {
          const p = t.level / s.settings.capacity;
          return (
            <div key={t.id}>
              <div className="tank">
                <div style={{ height: p * 100 + "%" }} />
                <strong>{fmt(p * 100, 0)}%</strong>
              </div>
              <b>
                {ta ? "தொட்டி" : "Tank"} 0{i + 1}
              </b>
              <div>{fmt(t.level, 0)} L</div>
              <small>
                {ta ? "கொள்ளளவு" : "of"} {fmt(s.settings.capacity)} L
              </small>
            </div>
          );
        })}
      </div>
      <div className="foot">
        {ta ? "மொத்த இருப்பு" : "Combined capacity"}
        <b>{pct(b.stored / (s.settings.capacity * 2))}</b>
      </div>
    </Panel>
  );
}
export function Flow({ b }: any) {
  const vals = [
    b.inflow,
    Math.max(0, -b.delta),
    b.outflow,
    Math.max(0, b.delta),
    Math.max(0, b.residual),
    Math.max(0, -b.residual),
  ];
  const names = [
    "Sources",
    "Drawdown",
    "Households",
    "Filling",
    "Residual",
    "Excess estimate",
  ];
  const nodes = [{ name: "Network" }],
    links: any[] = [];
  vals.forEach((v, i) => {
    if (v > 0) {
      const n = nodes.push({ name: names[i] }) - 1;
      links.push(
        [0, 1, 5].includes(i)
          ? { source: n, target: 0, value: v }
          : { source: 0, target: n, value: v },
      );
    }
  });
  return (
    <Panel title="Water pathways" extra="L / minute">
      {links.length > 1 ? (
        <ResponsiveContainer width="100%" height={212}>
          <Sankey
            data={{ nodes, links }}
            margin={{ top: 15, left: 18, bottom: 15, right: 18 }}
            nodePadding={22}
            link={{ stroke: "#15bcb1" }}
            node={({ x, y, width, height, payload }: any) => (
              <g>
                <rect
                  x={x}
                  y={y}
                  width={width}
                  height={height}
                  fill="#157bdd"
                />
                <text
                  x={x > 280 ? x - 6 : x + 13}
                  y={y + height / 2 + 4}
                  textAnchor={x > 280 ? "end" : "start"}
                >
                  {payload.name} {fmt(payload.value)}
                </text>
              </g>
            )}
          >
            <Tooltip />
          </Sankey>
        </ResponsiveContainer>
      ) : (
        <p>No transfers</p>
      )}
    </Panel>
  );
}

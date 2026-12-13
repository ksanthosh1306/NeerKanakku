// Hosted visitors replay their own synthetic actions against an immutable seed.
export const hosted = import.meta.env.VITE_PUBLIC_DEMO === "1";
let operations: any[] = JSON.parse(sessionStorage.getItem("nk.ops.v1") || "[]");
let pending: Promise<any> = Promise.resolve();
export function request(path: string, data?: any) {
  const task = pending.then(async () => {
    const [route, query] = path.split("?");
    const [name, arg] = route.split("/");
    const params = new URLSearchParams(query);
    let history = operations.slice();
    if (data) {
      if (name === "work") history.push({ ticket: Number(arg), work: data });
      else if (data.action === "Configure") history = [data];
      else if (data.action === "Reset")
        history = history[0]?.action === "Configure" ? [history[0]] : [];
      else {
        const last = history.at(-1);
        if (
          data.action === "Advance" &&
          last?.action === "Advance" &&
          last.minutes + data.minutes <= 180
        )
          history[history.length - 1] = {
            ...last,
            minutes: last.minutes + data.minutes,
          };
        else history.push(data);
      }
    }
    if (history.length > 128)
      throw Error("Demo limit reached. Reset run to start over.");
    const r = await fetch("/api/index", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        history,
        view: data ? "state" : name === "studies" ? arg : name,
        sensor: name === "readings" ? arg : undefined,
        start: params.get("start") || undefined,
        end: params.get("end") || undefined,
      }),
    });
    if (!r.ok) {
      const e = await r.json().catch(() => ({}));
      throw Error(
        typeof e.detail === "string"
          ? e.detail
          : e.detail
            ? JSON.stringify(e.detail)
            : "Demo server unavailable. Please retry.",
      );
    }
    const result = await r.json();
    if (data) {
      operations = history;
      sessionStorage.setItem("nk.ops.v1", JSON.stringify(history));
    }
    return result;
  });
  pending = task.catch(() => {});
  return task;
}

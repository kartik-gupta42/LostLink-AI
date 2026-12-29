import axios from "axios";
export const api = axios.create({
  baseURL: "/api",
  headers: { "X-LostLink": "1" },
});
export function message(e) {
  const d = e.response?.data?.detail;
  return Array.isArray(d)
    ? d.map((v) => v.loc.at(-1) + " · " + v.msg).join(", ")
    : d || e.message || "Unable to reach LostLink";
}
export function visible(items, query, kind, mine) {
  return items.filter(
    (r) =>
      (mine ? r.mine : r.status === "open") &&
      (!kind || r.kind === kind) &&
      [r.title, r.description, r.category, r.location]
        .join(" ")
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  );
}
export function overview(items) {
  const counts = { lost: 0, found: 0, mine: 0 };
  for (const item of items) {
    if (item.status !== "open") continue;
    if (item.mine) counts.mine++;
    counts[item.kind]++;
  }
  return counts;
}

// Background EventSources can consume all HTTP/1.1 connections in a browser.
export function watchNotices(org, refresh, env = window) {
  const doc = env.document;
  let events, timer;
  function stop() {
    events?.close();
    events = null;
    env.clearInterval(timer);
  }
  function sync(event) {
    stop();
    if (doc.hidden) return;
    if (event) refresh();
    timer = env.setInterval(refresh, 30000);
    if (!env.EventSource) return;
    events = new env.EventSource("/api/events?workspace=" + org);
    events.onmessage = refresh;
    events.addEventListener("revoked", () => {
      stop();
      refresh();
    });
  }
  doc.addEventListener("visibilitychange", sync);
  sync();
  return () => {
    stop();
    doc.removeEventListener("visibilitychange", sync);
  };
}


// Preserve server order within each section, including repeated custody events.
export function noticeGroups(notices) {
  return [
    ["Unread", notices.filter(n => !n.seen)],
    ["Read history", notices.filter(n => n.seen)],
  ].filter(([,rows]) => rows.length);
}

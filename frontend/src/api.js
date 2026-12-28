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

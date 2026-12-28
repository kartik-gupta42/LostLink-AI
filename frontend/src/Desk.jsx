import React from "react";
import {
  BarChart,
  Bar,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Submit } from "./common";
import { api } from "./api";

export function Passports({ tags, refresh, oid }) {
  return (
    <>
      <Submit
        className="panel"
        action={async (d, f) => {
          await api.post("/passports", d);
          f.reset();
          refresh();
        }}
      >
        <h3>Create a recovery tag</h3>
        <p>
          Attach a QR code to an item. A finder can notify you without seeing
          your contact details.
        </p>
        <label>
          Private label
          <input
            name="label"
            placeholder="Laptop sleeve"
            required
            minLength={2}
            maxLength={60}
          />
        </label>
        <button>Create passport</button>
      </Submit>
      <div className="cards">
        {tags.map((t) => (
          <article className="panel stack" key={t.id}>
            <h3>{t.label}</h3>
            <img
              src={"/api/passports/" + t.id + "/qr?workspace=" + oid}
              alt="Recovery code"
            />
            <a href={t.path} target="_blank" rel="noreferrer">
              Open finder page ↗
            </a>
            <a
              href={"/api/passports/" + t.id + "/qr?workspace=" + oid}
              download={"lostlink-" + t.id + ".png"}
            >
              Download QR
            </a>
            <Submit
              action={async () => {
                if (confirm("Permanently revoke this QR code?")) {
                  await api.delete("/passports/" + t.id);
                  refresh();
                }
              }}
            >
              <button className="soft">Revoke</button>
            </Submit>
          </article>
        ))}
      </div>
    </>
  );
}
export function Desk({ claims, analytics, refresh }) {
  return (
    <>
      {analytics && (
        <>
          <div className="cards">
            {[
              ["Open reports", analytics.reports.open],
              ["Pending claims", analytics.claims.pending],
              ["Handovers", analytics.claims.completed],
            ].map(([label, value]) => (
              <div className="panel" key={label}>
                <p>{label}</p>
                <h2>{value || 0}</h2>
              </div>
            ))}
          </div>
          <div className="panel stack">
            <h3>Recovery overview</h3>
            <p>
              {analytics.kinds.lost || 0} lost · {analytics.kinds.found || 0}{" "}
              found ·{" "}
              {analytics.recovery_rate == null
                ? "No found items"
                : analytics.recovery_rate + "% handed over"}
            </p>
            <p>
              {Object.entries(analytics.claims)
                .map(([k, v]) => v + " " + k)
                .join(" · ")}
            </p>
            <h3>Location hotspots</h3>
            {analytics.hotspots.map((h) => (
              <p key={h.location}>
                {h.location} · {h.count}
              </p>
            ))}
            <h3>Monthly reports</h3>
            {analytics.monthly.map((t) => (
              <p key={t.month + t.kind}>
                {t.month} · {t.kind} · {t.count}
              </p>
            ))}
          </div>
          <div className="panel category-chart">
            <h3>Reports by category</h3>
            <ul className="sr-only">
              {analytics.categories.map(({ category, reports }) => (
                <li key={category}>{category}: {reports}</li>
              ))}
            </ul>
            <ResponsiveContainer width="100%" height={200}>
              <BarChart data={analytics.categories}>
                <XAxis dataKey="category" />
                <YAxis allowDecimals={false} width={32} />
                <Tooltip />
                <Bar dataKey="reports" fill="#10897d" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </>
      )}
      {!claims.length && (
        <div className="empty">
          <h3>No claims yet</h3>
          <p>Submitted claims will appear here.</p>
        </div>
      )}
      {claims.map((c) => (
        <div className="stack panel" key={c.id}>
          <div className="row">
            <h3>
              #{c.id} · {c.title}
            </h3>
            <strong>{c.status}</strong>
          </div>
          <p>
            Found #{c.found} {c.lost && " · Lost #" + c.lost} ·{" "}
            {new Date(c.created).toLocaleString()}
          </p>
          {c.evidence && (
            <div className="score stack">
              <b>Claimant · {c.claimant}</b>
              <p>{c.evidence}</p>
              {c.lost_check && <p>Lost report detail · {c.lost_check}</p>}
              <b>Finder · {c.finder}</b>
              <p>Private check · {c.check}</p>
            </div>
          )}
          {c.request && <p>Reviewer request · {c.request}</p>}
          {c.supplement && <p>Response · {c.supplement}</p>}
          {c.status === "pending" &&
            ((c.evidence && !c.request) ||
              (!c.evidence && c.request && !c.supplement)) && (
              <Submit
                action={async (d) => {
                  await api.post("/claims/" + c.id + "/evidence", d);
                  refresh();
                }}
              >
                <label>
                  {c.evidence
                    ? "Ask for additional evidence"
                    : "Private evidence response"}
                  <textarea
                    name="note"
                    required
                    minLength={5}
                    maxLength={500}
                  />
                </label>
                <button className="soft">
                  {c.evidence ? "Request evidence" : "Send evidence"}
                </button>
              </Submit>
            )}
          {c.note && <p>Decision · {c.note}</p>}
          {c.receipt && (
            <p>
              Handed over {new Date(c.handed_at).toLocaleString()} · {c.receipt}
            </p>
          )}
          {c.evidence && ["pending", "approved"].includes(c.status) && (
            <Submit
              key={c.status}
              action={async (d, f, action) => {
                if (!action) return;
                if (
                  action === "handover" &&
                  !confirm(
                    "Confirm the item was physically returned to the verified owner?",
                  )
                )
                  return;
                await api.post("/claims/" + c.id + "/decision", {
                  ...d,
                  action,
                });
                refresh();
              }}
            >
              <label>
                {c.status === "approved"
                  ? "Handover receipt"
                  : "Decision reason"}{" "}
                · visible to claimant
                <input
                  name="note"
                  minLength={5}
                  maxLength={300}
                  required
                  placeholder="Keep private evidence out of this note"
                />
              </label>
              {c.status === "approved" ? (
                <button value="handover">Record handover</button>
              ) : (
                <div className="line">
                  <button value="approve">Approve</button>
                  <button value="reject" className="soft">
                    Reject
                  </button>
                </div>
              )}
            </Submit>
          )}
        </div>
      ))}
    </>
  );
}

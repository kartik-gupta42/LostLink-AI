import React, { useState, useEffect } from "react";
import { api, message } from "./api";
import { Submit, MatchDecision } from "./common";

function History({ record }) {
  return (
    <div className="stack score">
      <h3>
        #{record.id} · {record.title}
      </h3>
      <b>{record.status}</b>
      {record.events.map((event, i) => (
        <p key={i}>
          {new Date(event.created).toLocaleString()} · user {event.actor} ·{" "}
          {event.status} · {event.detail}
        </p>
      ))}
    </div>
  );
}

export function Lookup() {
  const [record, set] = useState(),
    [error, E] = useState("");
  useEffect(() => {
    api
      .get("/custody/" + location.pathname.split("/").pop())
      .then((r) => set(r.data))
      .catch((e) => E(message(e)));
  }, []);
  return record ? (
    <History record={record} />
  ) : (
    <p role={error ? "alert" : "status"}>{error || "Checking custody…"}</p>
  );
}

function Operation({ r, user, refresh }) {
  const base = "/operations/" + r.id;
  const [record, set] = useState(),
    [review, R] = useState(null),
    [error, E] = useState("");
  async function reviewPairs(duplicates) {
    try {
      E("");
      R({
        duplicates,
        rows: (await api.get(base + "/similar", { params: { duplicates } }))
          .data,
      });
    } catch (e) {
      E(message(e));
    }
  }
  return (
    <section className="panel stack">
      <div className="row">
        <h3>
          #{r.id} · {r.title}
        </h3>
        <strong>
          {r.kind} · {r.status}
        </strong>
      </div>
      <p>
        {r.location} · {r.day} · {r.category}
      </p>
      {r.kind === "found" && (
        <>
          <div className="line">
            <b>Custody · {r.custody}</b>
            {r.tagged && (
              <a
                download={"custody-" + r.id + ".png"}
                href={"/api" + base + "/qr?workspace=" + user.org_id}
              >
                Download QR
              </a>
            )}
          </div>
          {["open", "reserved"].includes(r.status) && (
            <Submit
              key={String(r.tagged)}
              action={async (d, f) => {
                await api.post(base + "/custody", d);
                f.reset();
                set((await api.get(base + "/history")).data);
                refresh();
              }}
            >
              <label>
                Custody action
                <select name="status">
                  {(r.tagged ? ["stored", "transferred"] : ["accepted"]).map(
                    (s) => (
                      <option key={s}>{s}</option>
                    ),
                  )}
                </select>
              </label>
              <label>
                Private staff note
                <input required minLength={5} name="note" maxLength={500} />
              </label>
              <button>Record custody</button>
            </Submit>
          )}
          <Submit
            action={async () =>
              set(record ? null : (await api.get(base + "/history")).data)
            }
          >
            <button className="soft">
              {record ? "Hide history" : "Custody history"}
            </button>
          </Submit>
          {record && <History record={record} />}
        </>
      )}
      {user.admin && ["open", "hidden"].includes(r.status) && (
        <>
          {!r.tagged && (
            <Submit
              action={async () => {
                await api.post(
                  base +
                    "/moderate?action=" +
                    (r.status === "open" ? "hide" : "restore"),
                );
                refresh();
              }}
            >
              <button className="soft">
                {r.status === "open" ? "Hide report" : "Restore report"}
              </button>
            </Submit>
          )}
          {r.status === "open" && (
            <>
              <div className="row">
                <button className="soft" onClick={() => reviewPairs(false)}>
                  Review matches
                </button>
                <button className="soft" onClick={() => reviewPairs(true)}>
                  Compare duplicates
                </button>
              </div>
              {review?.rows.length === 0 && <p>No candidates.</p>}
              {review?.rows.map((other) => (
                <Submit
                  key={other.id}
                  className="score"
                  action={async (d, f, action) => {
                    if (
                      action === "merge" &&
                      !confirm(
                        "Keep the lower report ID and archive the other as merged?",
                      )
                    )
                      return;
                    await api.post(
                      base + "/duplicates/" + other.id + "?action=" + action,
                    );
                    R(null);
                    refresh();
                  }}
                >
                  <b>
                    #{other.id} · {other.title} · {other.score}% similarity
                  </b>
                  <p>
                    {other.day} · {other.explanation.join(" · ")}
                  </p>
                  {!review.duplicates && <MatchDecision result={other} />}
                  {review.duplicates && (
                    <div className="line">
                      <button value="merge">Merge</button>
                      <button value="dismiss" className="soft">
                        Dismiss
                      </button>
                    </div>
                  )}
                </Submit>
              ))}
            </>
          )}
        </>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}

export default function Operations({ user, refresh, items }) {
  return (
    <>
      {items.length === 0 && <p>No eligible reports at this location.</p>}
      {items.map((r) => (
        <Operation key={r.id} r={r} user={user} refresh={refresh} />
      ))}
    </>
  );
}

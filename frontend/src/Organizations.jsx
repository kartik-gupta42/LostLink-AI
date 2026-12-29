import React, { useState } from "react";
import { api } from "./api";
import { Submit } from "./common";

export function switchOrg(id) {
  sessionStorage.setItem("lostlink.org", String(id));
  window.location.assign("/");
}

export function Places({ places, field = "place_id", value = "" }) {
  const names = {};
  return (
    <select name={field} defaultValue={value || ""}>
      <option value="">No location selected</option>
      {places.map((p) => {
        const path = (names[p.parent] ? names[p.parent] + " / " : "") + p.name;
        names[p.id] = path;
        return (
          <option key={p.id} value={p.id}>
            {path} · {p.kind}
          </option>
        );
      })}
    </select>
  );
}

function OrganizationForm({ types, org, refresh }) {
  const [saved, set] = useState("");
  return (
    <details className="panel">
      <summary>
        {org ? "Update organization profile" : "Register an organization"}
      </summary>
      <Submit
        className="mt-4"
        action={async (d) => {
          if (!d.website) delete d.website;
          if (org) await api.put("/organization", d);
          else await api.post("/organizations", d);
          set(org ? "Changes saved" : "Submitted for platform review");
          refresh();
        }}
      >
        <label>
          Organization type
          <select name="kind" defaultValue={org?.kind}>
            {types.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
        </label>
        <div className="pair">
          {[
            "name",
            "email",
            "phone",
            "website",
            "country",
            "state",
            "city",
            "address",
            "timezone",
            "description",
          ].map((k) => (
            <label className="capitalize" key={k}>
              {k}
              <input
                name={k}
                type={
                  k === "email" ? "email" : k === "website" ? "url" : "text"
                }
                required={[
                  "name",
                  "email",
                  "country",
                  "city",
                  "timezone",
                ].includes(k)}
                defaultValue={
                  org?.[k] ||
                  (k === "timezone"
                    ? Intl.DateTimeFormat().resolvedOptions().timeZone
                    : "")
                }
              />
            </label>
          ))}
        </div>
        <button>{org ? "Save profile" : "Submit for review"}</button>
        {saved && <p role="status">{saved}</p>}
      </Submit>
    </details>
  );
}

function Invite({ path, places, refresh }) {
  const [result, set] = useState("");
  return (
    <Submit
      action={async (d) => {
        await api.post(path, { ...d, place_id: Number(d.place_id) || null });
        set("Membership updated. New members must accept their invitation.");
        refresh();
      }}
    >
      <label>
        Registered account email
        <input name="email" type="email" required />
      </label>
      <label>
        Role
        <select name="role">
          {["member", "staff", "admin"].map((r) => (
            <option key={r}>{r}</option>
          ))}
        </select>
      </label>
      {places && (
        <label>
          Staff assignment
          <Places places={places} />
        </label>
      )}
      <button>Invite or update member</button>
      {result && <p role="status">{result}</p>}
    </Submit>
  );
}

export function Organizations({ data, user, refresh }) {
  const org = data.organization;
  const { organizations, types } = data.organizations;
  return (
    <>
      <section className="panel stack">
        <h3>Your organizations</h3>
        {organizations.map((o) => (
          <div key={o.id} className="row">
            <div>
              <b>{o.name}</b>
              <p>
                {o.status} · {o.role}
              </p>
            </div>
            {o.status === "active" &&
              (o.accepted ? (
                <button
                  className="soft"
                  disabled={org.id === o.id}
                  onClick={() => switchOrg(o.id)}
                >
                  {org.id === o.id ? "Current" : "Switch"}
                </button>
              ) : (
                <Submit
                  action={async () => {
                    await api.post("/organizations/" + o.id + "/accept");
                    refresh();
                  }}
                >
                  <button>Accept invitation</button>
                </Submit>
              ))}
          </div>
        ))}
      </section>
      <OrganizationForm types={types} refresh={refresh} />
      <section className="panel stack">
        {org.logo && (
          <img
            className="w-20"
            src={"/api/organization/logo?workspace=" + org.id}
            alt="Organization logo"
          />
        )}
        <h3>{org.name}</h3>
        <p>
          {[org.kind, org.city, org.country, org.timezone]
            .filter(Boolean)
            .join(" · ")}
        </p>
        <p>{org.description}</p>
        {org.website && (
          <a href={org.website} target="_blank" rel="noreferrer">
            Website
          </a>
        )}
        <p>
          {data.places.length} configured locations · {org.window} day matching
          window
        </p>
      </section>
      {user.role === "owner" && (
        <>
          <OrganizationForm types={types} org={org} refresh={refresh} />
          <section className="panel stack">
            <h3>Organization settings</h3>
            <Submit
              action={async (d) => {
                const form = new FormData();
                form.append("photo", d.logo);
                await api.post("/organization/logo", form);
                refresh();
              }}
            >
              <label>
                Logo
                <input
                  type="file"
                  name="logo"
                  required
                  accept="image/jpeg,image/png,image/webp"
                />
              </label>
              <button className="soft">Upload logo</button>
            </Submit>
            <Submit
              action={async (d) => {
                await api.put("/organization/policy", {
                  public: !!d.public,
                  share: !!d.share,
                  window: Number(d.window),
                });
                refresh();
              }}
            >
              <label>
                <input
                  type="checkbox"
                  name="public"
                  defaultChecked={org.public}
                />{" "}
                Allow public reports
              </label>
              <label>
                <input
                  type="checkbox"
                  name="share"
                  defaultChecked={org.share}
                />{" "}
                Match public reports with other participating organizations
              </label>
              <label>
                Maximum days between reports
                <input
                  name="window"
                  type="number"
                  min="1"
                  max="3650"
                  defaultValue={org.window}
                />
              </label>
              <button>Save policy</button>
            </Submit>
          </section>
          <section className="panel stack">
            <h3>Manage membership</h3>
            <Invite path="/members" places={data.places} refresh={refresh} />
          </section>
        </>
      )}
      {user.admin && (
        <>
          <section className="panel stack">
            <Insights path="/insights" />
            <h3>Complaints</h3>
            <p>Investigate in Custody before closing a flag. Closing leaves the report unchanged.</p>
            {!data.complaints.length && <p>No open complaints.</p>}
            {data.complaints.map(c => <Submit key={c.report+"-"+c.author} action={async (_,f,decision)=>{
              await api.post("/complaints/"+c.report+"/"+c.author+"/"+decision);
              await refresh();
            }}>Report #{c.report} · {c.reason}
              <button value="reviewed">Mark reviewed</button><button className="soft" value="dismissed">Dismiss</button>
            </Submit>)}
            <h3>Members</h3>
            {data.members.map((m) => (
              <Access key={m.id} m={m} path="/members" refresh={refresh}
                allow={m.role !== "owner" && (m.role !== "admin" || user.role === "owner")} />
            ))}
          </section>
          <section className="panel stack">
            <h3>Branches and locations</h3>
            <Submit
              action={async (d, f) => {
                await api.post("/places", {
                  ...d,
                  parent: Number(d.parent) || null,
                  lat: d.lat ? Number(d.lat) : null,
                  lng: d.lng ? Number(d.lng) : null,
                });
                f.reset();
                refresh();
              }}
            >
              <label>
                Parent location
                <Places field="parent" places={data.places} />
              </label>
              <div className="pair">
                <label>
                  Type
                  <input
                    required
                    name="kind"
                    placeholder="Branch, building, floor…"
                  />
                </label>
                <label>
                  Name
                  <input required name="name" />
                </label>
                <label>
                  Latitude (optional)
                  <input name="lat" type="number" step="any" />
                </label>
                <label>
                  Longitude (optional)
                  <input name="lng" type="number" step="any" />
                </label>
              </div>
              <button>Add location</button>
            </Submit>
          </section>
          <details className="panel">
            <summary>Recent audit events</summary>
            {data.audit.map((a, i) => (
              <p key={i}>
                {new Date(a.created).toLocaleString()} · {a.action} · #
                {a.target || org.id} · user {a.actor}
              </p>
            ))}
          </details>
        </>
      )}
    </>
  );
}

export function Platform({ accounts, stats, refresh }) {
  return (
    <>
      <Insights path="/platform/insights" />
      <details className="panel"><summary>Platform accounts</summary>
        {accounts.map(m => <Access key={m.id} m={m} allow={!m.platform} path="/accounts" refresh={refresh}/>)}
      </details>
      <div className="cards">
        {Object.entries({
          Organizations: stats.organizations.length,
          Active: stats.statuses.active || 0,
          Suspended: stats.statuses.suspended || 0,
          Users: stats.users,
          "Unique reporters": stats.reporters,
          Reports: stats.reports,
          Handovers: stats.recovered,
        }).map(([name, count]) => (
          <div key={name} className="panel">
            <p>{name}</p>
            <h2>{count}</h2>
          </div>
        ))}
      </div>
      <Submit
        className="panel"
        action={async (d) => {
          await api.put("/platform", {
            registration: !!d.registration,
            public_search: !!d.public_search,
          });
          refresh();
        }}
      >
        <label>
          <input
            type="checkbox"
            name="registration"
            defaultChecked={stats.registration}
          />{" "}
          Allow organization registration
        </label>
        <label>
          <input
            type="checkbox"
            name="public_search"
            defaultChecked={stats.public_search}
          />{" "}
          Enable public search and shared matching
        </label>
        <button>Update platform settings</button>
      </Submit>
      {stats.organizations.map((o) => (
        <section className="panel stack" key={o.id}>
          <h3>{o.name}</h3>
          <p>
            {o.kind} · {o.city} · {o.email} · {o.status} · {o.reports} reports
          </p>
          {o.id !== 2 && (
            <Submit
              action={async () => {
                if (confirm("Change access for " + o.name + "?")) {
                  await api.post(
                    "/platform/" +
                      o.id +
                      "/" +
                      (o.status === "active" ? "suspended" : "active"),
                  );
                  refresh();
                }
              }}
            >
              <button className="soft">
                {o.status === "active" ? "Suspend" : "Activate"}
              </button>
            </Submit>
          )}
          {o.status === "active" && (
            <details>
              <summary>Manage roles</summary>
              <Invite
                refresh={refresh}
                path={"/platform/" + o.id + "/members"}
              />
            </details>
          )}
        </section>
      ))}
      <section className="panel stack">
        <h3>Monthly report activity</h3>
        {stats.activity.map((t) => (
          <p key={t.month + t.kind}>
            {t.month} · {t.kind} · {t.count}
          </p>
        ))}
        <h3>Completed handovers by month</h3>
        {stats.handovers.map((t) => (
          <p key={t.month}>
            {t.month} · {t.count}
          </p>
        ))}
        <h3>Moderation and security events</h3>
        <p>{stats.throttled} requests rate limited since API startup</p>
        {stats.alerts.map((a, i) => (
          <p key={i}>
            {a.action} · organization #{a.org} ·{" "}
            {new Date(a.created).toLocaleString()}
          </p>
        ))}
      </section>
    </>
  );
}


function Access({m, path, refresh, allow}) {
  return <Submit action={async () => {
    await api.post(path+"/"+m.id+"/"+(m.suspended?"active":"suspended"));
    await refresh();
  }}>
    <span>#{m.id} {m.name} · {m.role || (m.platform?"platform admin":"account")} · {m.suspended?"suspended":m.accepted===false?"invited":"active"}</span>
    {allow && <button className="soft">{m.suspended?"Activate":"Suspend"} {m.name}</button>}
  </Submit>;
}

function Insights({path}) {
  const [stats,setStats] = useState(null);
  return <details className="panel"><summary>Recovery by date and {path==="/insights"?"branch":"organization"}</summary>
    <p>Item dates include subsequent handovers. Notices use their own dates. Leave both blank for all dates.</p>
    <Submit action={async ({start,end})=>{
      setStats(null);
      setStats((await api.get(path,{params:{start:start||undefined,end:end||undefined}})).data);
    }}>
      <label>From<input type="date" name="start"/></label><label>Through<input type="date" name="end"/></label>
      <button>Calculate results</button>
    </Submit>
    {stats && <div role="status">
      <p>{stats.lost} lost · {stats.found} found · {stats.pending} pending claims · {stats.recovered} recovered</p>
      <p>Found items returned {stats.recovery_percent==null?"—":stats.recovery_percent+"%"} · Mean submission to handover {stats.mean_hours==null?"—":stats.mean_hours+" h"}</p>
      <p>{stats.notices} notices including {stats.match_alerts} match alerts and {stats.review_requests} review requests</p>
      {!stats.groups.length && <p>No reports for these dates.</p>}
      {stats.groups.map((g,i)=><p key={i}><b>{g.name}</b> · {g.lost} lost · {g.found} found · {g.pending} pending · {g.recovered} returned</p>)}
    </div>}
  </details>;
}

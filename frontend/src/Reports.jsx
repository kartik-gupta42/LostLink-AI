import React, { useEffect, useState, useRef } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import {
  Search,
  MapPin,
  Package,
  CalendarDays,
  Sparkles,
  ArrowRight,
} from "lucide-react";
import { api, message, visible } from "./api";
import { Overview, Loading } from "./Overview";
import { Submit, Modal, MatchDecision } from "./common";

import { Places } from "./Organizations";
import { Voice } from "./Discovery";
export function CampusMap({ items = [], pick, initial }) {
  const [offline, setOffline] = useState(false);
  const ref = useRef();
  const activeMarker = useRef();
  useEffect(() => {
    if (pick && !initial) activeMarker.current?.remove();
  }, [initial, pick]);
  useEffect(() => {
    const pins = items.filter((i) => i.lat != null);
    const map = L.map(ref.current).setView([0, 0], 2);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).on("tileerror", () => setOffline(true)).addTo(map);
    const dot = (p) =>
      L.circleMarker(p, {
        color: "#085d64",
        fillColor: "#54e3bd",
        fillOpacity: 1,
      }).addTo(map);
    for (const p of pins) {
      const el = document.createElement("span");
      el.textContent =
        p.kind +
        " · " +
        p.title +
        " · " +
        (p.location || p.organization || "Approximate area");
      dot([p.lat, p.lng]).bindPopup(el);
    }
    if (pins.length)
      map.fitBounds(
        pins.map((p) => [p.lat, p.lng]),
        { maxZoom: 17, padding: [25, 25] },
      );
    let marker;
    if (initial) {
      marker = activeMarker.current = dot(initial);
      map.setView(initial, 16);
    }
    const container = map.getContainer();
    function chooseCentre(event) {
      if (event.key === "Enter" && event.target === container) {
        event.preventDefault();
        map.fire("click", { latlng: map.getCenter() });
      }
    }
    if (pick) {
      container.addEventListener("keydown", chooseCentre);
      map.on("click", (e) => {
        marker?.remove();
        marker = activeMarker.current = dot(e.latlng);
        pick({
          lat: +e.latlng.lat.toFixed(3),
          lng: +e.latlng.wrap().lng.toFixed(3),
        });
      });
    }
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(ref.current);
    return () => {
      container.removeEventListener("keydown", chooseCentre);
      observer.disconnect();
      map.remove();
    };
  }, [pick ? null : items]);
  return (
    <>{offline && <p role="status">Some map tiles are unavailable. Use the written location and branch instead.</p>}
    <div
      ref={ref}
      className="map"
      role="region"
      aria-describedby={pick ? "picker-instructions" : undefined}
      aria-label={pick ? "Approximate location picker" : "Report locations"}
    /></>
  );
}
export function NewReport({ close, refresh, original, places, org }) {
  const [pin, setPin] = useState(
      original?.lat != null ? { lat: original.lat, lng: original.lng } : null,
    ),
    [kind, setKind] = useState(original?.kind || "lost");
  return (
    <Modal title={original ? "Edit report" : "Report an item"} close={close}>
      <Submit
        action={async ({ photo, remove_photo, ...data }) => {
          data.place_id = Number(data.place_id) || null;
          const body = new FormData();
          body.append("details", JSON.stringify({ ...data, ...pin, kind }));
          if (photo.size) body.append("photo", photo);
          if (remove_photo) body.append("remove_photo", "true");
          if (original) await api.put("/reports/" + original.id, body);
          else await api.post("/reports", body);
          close();
          refresh();
        }}
      >
        {!original && (
          <div className="tabs">
            {["lost", "found"].map((k) => (
              <button
                type="button"
                aria-pressed={kind === k}
                className={kind === k ? "chosen" : ""}
                key={k}
                onClick={() => setKind(k)}
              >
                I {k} something
              </button>
            ))}
          </div>
        )}
        <label>
          Item name
          <input
            name="title"
            defaultValue={original?.title}
            placeholder="Black leather wallet"
            required
            minLength={3}
            maxLength={90}
          />
        </label>
        <div className="pair">
          <label>
            Category
            <select name="category" defaultValue={original?.category}>
              {[
                "Electronics",
                "Bags",
                "Wallets",
                "Keys",
                "Cards",
                "Clothing",
                "Books",
                "Accessories",
                "Other",
              ].map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
          <label>
            Date {kind}
            <input
              type="date"
              name="day"
              defaultValue={original?.day}
              required
            />
          </label>
        </div>
        <div className="pair">
          <label>
            Brand
            <input name="brand" maxLength={80} defaultValue={original?.brand} />
          </label>
          <label>
            Colour
            <input
              name="colour"
              maxLength={50}
              defaultValue={original?.colour}
            />
          </label>
        </div>
        <label>
          Visible distinctive features
          <input
            name="distinctive"
            maxLength={240}
            defaultValue={original?.distinctive}
          />
        </label>
        <label>
          Branch or location
          <Places places={places} value={original?.place_id} />
        </label>
        <div className="pair">
          <label>
            Visibility
            <select name="visibility" defaultValue={original?.visibility}>
              <option value="organization">Organization members</option>
              <option value="private">Private · only me</option>
              {org.public && <option value="public">Public summary</option>}
            </select>
          </label>
          <label>
            Contact preference
            <select name="contact" defaultValue={original?.contact}>
              <option value="in-app">In app</option>
              <option value="staff">Through staff</option>
            </select>
          </label>
        </div>
        <p>
          Public summaries include category, brand, colour, date, organization
          and a rounded pin. Do not enter personal details.
        </p>
        <Voice />
        <label>
          Item description
          <textarea
            name="description"
            defaultValue={original?.description}
            minLength={5}
            maxLength={800}
            required
            placeholder="Colour, material and general appearance"
          />
        </label>
        <label>
          Private verification detail
          <textarea
            name="secret"
            defaultValue={original?.secret}
            maxLength={500}
            placeholder="A hidden mark or contents only the owner would know"
          />
        </label>
        <label>
          Approximate location
          <input
            name="location"
            defaultValue={original?.location}
            minLength={2}
            maxLength={100}
            required
            placeholder="Central library"
          />
        </label>
        <details>
          <summary>Drop an optional map pin {pin ? "✓" : ""}</summary>
          <p id="picker-instructions">
            Focus the map, pan with arrow keys, zoom with + or - and press Enter
            to place a pin at the centre.
          </p>
          <CampusMap initial={pin} pick={setPin} />
          <p role="status">
            {pin
              ? "Approximate pin: " + pin.lat + ", " + pin.lng
              : "Use the location field above to skip the map."}
          </p>
          {pin && (
            <button
              type="button"
              className="soft"
              onClick={(event) => {
                const picker = event.currentTarget
                  .closest("details")
                  .querySelector(".map");
                setPin(null);
                picker.focus();
              }}
            >
              Remove pin
            </button>
          )}
        </details>
        <label>
          Public photo · optional, up to 5 MB
          <input
            name="photo"
            type="file"
            accept="image/jpeg,image/png,image/webp"
          />
        </label>
        <p>
          Keep names, ID numbers and proof of ownership out of public fields and
          photos.
        </p>
        {original?.photo && (
          <label className="line">
            <input
              style={{ width: "auto" }}
              type="checkbox"
              name="remove_photo"
            />
            Remove existing photo
          </label>
        )}
        <button>
          {original ? "Save changes" : "Publish " + kind + " report"}
        </button>
      </Submit>
    </Modal>
  );
}
function Claim({ item, lostId, items, close, refresh }) {
  return (
    <Modal title={"Claim · " + item.title} close={close}>
      <Submit
        action={async (d) => {
          await api.post("/claims", {
            ...d,
            found: item.id,
            lost: Number(d.lost) || null,
          });
          close();
          refresh();
        }}
      >
        <label>
          Link your lost report
          <select name="lost" defaultValue={lostId || ""}>
            <option value="">No linked report</option>
            {items
              .filter((i) => i.mine && i.kind === "lost" && i.status === "open")
              .map((i) => (
                <option value={i.id} key={i.id}>
                  {i.title} #{i.id}
                </option>
              ))}
          </select>
        </label>
        <label>
          Private proof for the reviewer
          <textarea
            name="evidence"
            required
            minLength={12}
            maxLength={1000}
            placeholder="Describe a unique detail hidden from the listing."
          />
        </label>
        <p>Never include passwords, PINs or full card numbers.</p>
        <button>Submit private claim</button>
      </Submit>
    </Modal>
  );
}
export default function Reports({
  items,
  mine,
  refresh,
  claims,
  places,
  org,
  totals,
  filters,
  updateFilters,
}) {
  const [editing, setEditing] = useState(null);
  async function manage(report, withdraw) {
    const url = "/reports/" + report.id;
    E("");
    try {
      if (withdraw) {
        if (
          !confirm(
            "Withdraw this report from search and matching? It will stay in your history.",
          )
        )
          return;
        await api.post(url + "/withdraw");
        refresh();
      } else setEditing((await api.get(url + "/edit")).data);
    } catch (error) {
      E(message(error));
    }
  }
  const [query, Q] = useState(filters.q || "");
  const kind = filters.kind || "";
  const K = (kind) => updateFilters({ kind });
  useEffect(() => {
    Q(filters.q || "");
  }, [filters.q]);
  const [map, M] = useState(false),
    [item, I] = useState(null),
    [selected, S] = useState(null),
    [results, R] = useState([]),
    [error, E] = useState("");
  const show = items;
  useEffect(() => {
    if (!selected) return;
    let active = true;
    R(null);
    E("");
    api
      .get("/reports/" + selected.id + "/matches")
      .then((r) => active && R(r.data))
      .catch((e) => active && E(message(e)));
    return () => {
      active = false;
    };
  }, [selected, items]);
  const list = selected ? results : show;
  return (
    <>
      {!mine && !selected && (
        <Overview totals={totals} items={items} filter={kind} onFilter={K} />
      )}
      {selected ? (
        <div className="row panel">
          <div>
            <h3>Matches for {selected.title}</h3>
            <p>
              Alert eligibility reflects the current ranking. It does not confirm delivery or ownership.
            </p>
          </div>
          <button
            className="soft"
            onClick={() => {
              S(null);
              E("");
            }}
          >
            Back to reports
          </button>
        </div>
      ) : (
        <div className="tools">
          <form
            className="search"
            onSubmit={(e) => {
              e.preventDefault();
              updateFilters({ q: query });
            }}
          >
            <button className="soft" aria-label="Search reports">
              <Search size={18} />
            </button>
            <input
              aria-label="Search"
              placeholder="Search items, categories or places"
              value={query}
              onChange={(e) => {
                Q(e.target.value);
                if (!e.target.value) updateFilters({ q: "" });
              }}
            />
          </form>
          <div className="tabs">
            {["", "lost", "found"].map((k) => (
              <button
                key={k}
                aria-pressed={kind === k}
                className={kind === k ? "chosen" : ""}
                onClick={() => K(k)}
              >
                {k || "All"}
              </button>
            ))}
          </div>
          <button className="soft" aria-pressed={map} onClick={() => M(!map)}>
            <MapPin size={17} />
            {map ? "Cards" : "Map"}
          </button>
        </div>
      )}
      {map && !selected && (
        <>
          <CampusMap
            items={[
              ...show,
              ...places.map((p) => ({
                ...p,
                kind: p.kind,
                title: p.name,
                location: org.name,
              })),
            ]}
          />
          <p>Only reports with a pin appear on the map.</p>
        </>
      )}
      {error && <p role="alert">{error}</p>}
      {!list && !error && <Loading label="Comparing reports" />}
      {list?.length === 0 && (
        <div className="empty">
          <Package />
          <h3>
            {selected ? "No opposite reports yet" : "No reports here yet"}
          </h3>
          <p>
            {selected
              ? "Check back when someone posts a new item."
              : "Try a different filter or report an item above."}
          </p>
        </div>
      )}
      <div className="cards">
        {list?.map((r) => (
          <article className="card" key={r.id}>
            <div className="cover">
              {r.photo ? (
                <img loading="lazy" src={r.photo} alt={r.title} />
              ) : (
                <Package size={56} strokeWidth={1.3} />
              )}
              <span className={r.kind}>{r.kind}</span>
            </div>
            <div className="stack p-5">
              <small>
                {r.category} · #{r.id} {r.mine ? " · Yours" : ""}
              </small>
              <h3>{r.title}</h3>
              <p>{r.description}</p>
              <p>
                {[r.brand, r.colour, r.distinctive].filter(Boolean).join(" · ")}
              </p>
              <p className="line">
                <MapPin size={16} />
                {r.location || r.organization}
              </p>
              <p className="line">
                <CalendarDays size={16} />
                {r.day}
              </p>
              {r.reasons && (
                <div className="score match-breakdown">
                  <b>
                    {r.score}% ·{" "}
                    {r.engine === "local"
                      ? "Local features"
                      : r.reasons.image != null
                        ? "MiniLM + CLIP"
                        : "MiniLM"}
                  </b>
                  <MatchDecision result={r} />
                  {Object.entries(r.reasons).map(([key, val]) => (
                    <div className="row" key={key}>
                      {key}
                      <progress
                        aria-label={key + " similarity"}
                        max="100"
                        value={val}
                      />
                      {val}%
                    </div>
                  ))}
                  <ul className="mt-3 list-disc pl-4 text-sm">
                    {r.explanation?.map((note) => (
                      <li key={note}>{note}</li>
                    ))}
                  </ul>
                </div>
              )}
              {!r.mine && !r.external && r.status === "open" && (
                <details><summary>Flag for review</summary>
                  <Submit action={async ({reason}, form) => {
                    await api.post("/complaints/"+r.id, null, {params:{reason}});
                    form.querySelector("output").textContent = "Flag recorded.";
                  }}>
                    <label>Concern<select name="reason">
                      {["suspicious","spam","privacy","duplicate"].map(x => <option key={x}>{x}</option>)}
                    </select></label><button>Send to moderators</button><output />
                  </Submit>
                </details>
              )}
              {r.status !== "open" ? (
                <strong>{r.status}</strong>
              ) : r.mine ? (
                <>
                  <button className="soft" onClick={() => S(r)}>
                    <Sparkles size={16} />
                    View matches
                  </button>
                  <div className="row">
                    <button className="plain" onClick={() => manage(r, false)}>
                      Edit
                    </button>
                    <button className="plain" onClick={() => manage(r, true)}>
                      Withdraw
                    </button>
                  </div>
                </>
              ) : r.external ? (
                <p>
                  Public match at {r.organization} · report #{r.id}. Contact the
                  venue’s lost property desk.
                </p>
              ) : r.kind === "found" ? (
                claims.some((c) => c.found === r.id && !c.claimant) ? (
                  <b>Claim submitted</b>
                ) : (
                  <button onClick={() => I(r)}>
                    Claim item <ArrowRight size={16} />
                  </button>
                )
              ) : (
                <small>Lost report · If found, publish a found report.</small>
              )}
            </div>
          </article>
        ))}
      </div>
      {editing && (
        <NewReport
          places={places}
          org={org}
          original={editing}
          close={() => setEditing(null)}
          refresh={refresh}
        />
      )}
      {item && (
        <Claim
          item={item}
          items={items}
          lostId={selected?.id}
          close={() => I(null)}
          refresh={refresh}
        />
      )}
    </>
  );
}

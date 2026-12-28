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
import { Submit, Modal } from "./common";

function CampusMap({ items = [], pick, initial }) {
  const ref = useRef();
  useEffect(() => {
    const pins = items.filter((i) => i.lat != null);
    const map = L.map(ref.current).setView([27.605, 77.594], 16);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution:
        '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);
    const dot = (p) =>
      L.circleMarker(p, {
        color: "#085d64",
        fillColor: "#54e3bd",
        fillOpacity: 1,
      }).addTo(map);
    for (const p of pins) {
      const el = document.createElement("span");
      el.textContent = p.kind + " · " + p.title + " · " + p.location;
      dot([p.lat, p.lng]).bindPopup(el);
    }
    if (pins.length)
      map.fitBounds(
        pins.map((p) => [p.lat, p.lng]),
        { maxZoom: 17, padding: [25, 25] },
      );
    let marker;
    if (initial) {
      marker = dot(initial);
      map.setView(initial, 16);
    }
    if (pick)
      map.on("click", (e) => {
        marker?.remove();
        marker = dot(e.latlng);
        pick({ lat: +e.latlng.lat.toFixed(3), lng: +e.latlng.lng.toFixed(3) });
      });
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(ref.current);
    return () => {
      observer.disconnect();
      map.remove();
    };
  }, [pick ? null : items]);
  return <div ref={ref} className="map" />;
}
export function NewReport({ close, refresh, original }) {
  const [pin, setPin] = useState(
      original?.lat != null ? { lat: original.lat, lng: original.lng } : null,
    ),
    [kind, setKind] = useState(original?.kind || "lost");
  return (
    <Modal title={original ? "Edit report" : "Report an item"} close={close}>
      <Submit
        action={async ({ photo, remove_photo, ...data }) => {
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
        <label>
          Public description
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
            minLength={8}
            maxLength={500}
            required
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
          <CampusMap
            key={pin ? "with-pin" : "no-pin"}
            initial={pin}
            pick={setPin}
          />
          {pin && (
            <button type="button" className="soft" onClick={() => setPin(null)}>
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
export default function Reports({ items, mine, refresh, claims }) {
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
  const [query, Q] = useState(""),
    [kind, K] = useState(""),
    [map, M] = useState(false),
    [item, I] = useState(null),
    [selected, S] = useState(null),
    [results, R] = useState([]),
    [error, E] = useState("");
  const show = visible(items, query, kind, mine);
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
        <Overview items={items} filter={kind} onFilter={K} />
      )}
      {selected ? (
        <div className="row panel">
          <div>
            <h3>Matches for {selected.title}</h3>
            <p>
              Similarity scores help compare reports. Verify every suggestion.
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
          <label className="search">
            <Search size={18} />
            <input
              aria-label="Search"
              placeholder="Search items, categories or places"
              value={query}
              onChange={(e) => Q(e.target.value)}
            />
          </label>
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
          <CampusMap items={show} />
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
              <p className="line">
                <MapPin size={16} />
                {r.location}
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

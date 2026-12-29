import React, { useEffect, useState, useRef } from "react";
import { api, message } from "./api";
import { Places } from "./Organizations";
import { CampusMap } from "./Reports";
import { Mic } from "lucide-react";

export function Voice() {
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  const [language, L] = useState("en-IN"),
    [status, S] = useState("");
  const recorder = useRef(null);
  useEffect(() => () => recorder.current?.abort(), []);
  if (!Speech)
    return (
      <p>Speech input is unavailable here. Type your description below.</p>
    );
  function listen(e) {
    const input = e.currentTarget.form.elements.description;
    if (recorder.current) {
      recorder.current.stop();
      return;
    }
    const mic = new Speech();
    recorder.current = mic;
    mic.lang = language;
    mic.onresult = (e) => {
      input.value = (input.value + " " + e.results[0][0].transcript)
        .trim()
        .slice(0, 800);
      S("Review the description before submitting.");
    };
    mic.onerror = () => S("Speech unavailable. You can type instead.");
    mic.onend = () => {
      recorder.current = null;
      S((s) => (s === "Listening…" ? "" : s));
    };
    try {
      mic.start();
      S("Listening…");
    } catch {
      recorder.current = null;
      S("Type your description instead.");
    }
  }
  return (
    <div>
      <div className="pair">
        <select
          aria-label="Speech language"
          value={language}
          onChange={(e) => L(e.target.value)}
        >
          <option value="en-IN">English</option>
          <option value="hi-IN">हिन्दी</option>
        </select>
        <button type="button" className="soft" onClick={listen}>
          <Mic size={17} />
          {status === "Listening…" ? "Stop" : "Dictate description"}
        </button>
      </div>
      <p role="status">
        {status ||
          "Your browser may process speech online. Avoid private details."}
      </p>
    </div>
  );
}

export function Filters({ places, apply, guest = false }) {
  return (
    <details className="panel">
      <summary>Advanced search</summary>
      <form
        className="stack mt-4"
        onSubmit={(e) => {
          e.preventDefault();
          apply(
            Object.fromEntries(
              [...new FormData(e.currentTarget)].filter(([, v]) => v),
            ),
          );
        }}
      >
        <div className="pair">
          {[
            "q",
            "category",
            "brand",
            "colour",
            "country",
            "city",
            ...(guest ? ["org_id"] : ["location"]),
            "start",
            "end",
          ].map((k) => (
            <label key={k} className="capitalize">
              {{
                q: "Keyword",
                org_id: "Organization ID",
                start: "From date",
                end: "To date",
              }[k] || k}
              <input
                name={k}
                type={
                  ["start", "end"].includes(k)
                    ? "date"
                    : k === "org_id"
                      ? "number"
                      : "text"
                }
              />
            </label>
          ))}
          <label>
            Report type
            <select name="kind">
              <option value="">All</option>
              <option>lost</option>
              <option>found</option>
            </select>
          </label>
          {!guest && (
            <>
              <label>
                Visibility
                <select name="visibility"><option value="">All permitted</option>
                  <option value="public">Public</option><option value="organization">Organization</option>
                  <option value="private">Private</option></select>
              </label>
              <label>Sort by
                <select name="sort"><option value="newest">Newest submission</option>
                  <option value="oldest">Oldest submission</option><option value="day">Latest item date</option>
                  <option value="title">Title A–Z</option></select>
              </label>
              <label>
                Status
                <select name="status">
                  <option value="">All available</option>
                  {[
                    "open",
                    "reserved",
                    "recovered",
                    "withdrawn",
                    "hidden",
                    "merged",
                  ].map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </label>
              <label>
                Branch or location
                <Places places={places} />
              </label>
            </>
          )}
        </div>
        <div className="line">
          <button>Apply filters</button>
          <button className="soft" type="reset" onClick={() => apply({})}>
            Clear
          </button>
        </div>
      </form>
    </details>
  );
}

export function Pager({ page, change, more }) {
  return page > 0 || more ? (
    <div className="row">
      <button
        className="soft"
        disabled={!page}
        onClick={() => change(page - 1)}
      >
        Previous
      </button>
      <span>Page {page + 1}</span>
      <button
        className="soft"
        disabled={!more}
        onClick={() => change(page + 1)}
      >
        Next
      </button>
    </div>
  ) : null;
}

export function PublicSearch() {
  const [rows, R] = useState(null),
    [filters, F] = useState({}),
    [page, P] = useState(0),
    [error, E] = useState("");
  useEffect(() => {
    let active = true;
    E("");
    R(null);
    api
      .get("/public", { params: { ...filters, offset: page * 24, limit: 25 } })
      .then((r) => active && R(r.data))
      .catch((e) => active && E(message(e)));
    return () => {
      active = false;
    };
  }, [filters, page]);
  const visible = rows?.slice(0, 24) || [];
  return (
    <main className="work">
      <div className="row">
        <h2>Public lost &amp; found</h2>
        <a href="/">My account</a>
      </div>
      <p>
        These listings show only basic item details and approximate pins. Sign
        in to report an item.
      </p>
      <Filters
        guest
        apply={(d) => {
          F(d);
          P(0);
        }}
      />
      {error && <p role="alert">{error}</p>}
      {visible.some((r) => r.lat != null) && <CampusMap items={visible} />}
      <div className="cards">
        {visible.map((r) => (
          <section key={r.id} className="panel stack">
            <small>
              {r.kind} · #{r.id}
            </small>
            <h3>{[r.colour, r.brand, r.category].filter(Boolean).join(" ")}</h3>
            <p>
              {r.day} · {r.organization} (#{r.org_id}) · {r.city}
            </p>
          </section>
        ))}
      </div>
      {!error && !rows && <p role="status">Loading public listings…</p>}
      {!error && rows?.length === 0 && <p role="status">No public listings found.</p>}
      <Pager page={page} change={P} more={rows?.length > 24} />
    </main>
  );
}

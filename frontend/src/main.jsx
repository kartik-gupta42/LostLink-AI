import React, { useEffect, useState, useCallback, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  NavLink,
  Routes,
  Route,
  useLocation,
  Navigate,
} from "react-router-dom";
import {
  Compass,
  Files,
  BadgeCheck,
  QrCode,
  Bell,
  ShieldCheck,
  LogOut,
  Settings,
  Plus,
  RefreshCw,
} from "lucide-react";
import Profile from "./Profile";
import { Entry, Brand } from "./common";
import Reports, { NewReport } from "./Reports";
import { ThemeButton, Loading } from "./Overview";
const Desk = React.lazy(() =>
  import("./Desk").then((m) => ({ default: m.Desk })),
);
const Passports = React.lazy(() =>
  import("./Desk").then((m) => ({ default: m.Passports })),
);
import { api, message } from "./api";
import "./style.css";

function Home() {
  const [user, U] = useState(),
    [data, D] = useState(null),
    [err, E] = useState(""),
    [adding, A] = useState(false);
  const [settings, setSettings] = useState(false);
  const { pathname } = useLocation();
  const seq = useRef(0);
  const refresh = useCallback(async () => {
    const id = ++seq.current;
    try {
      const me = (await api.get("/me")).data;
      const keys = [
        "reports",
        "claims",
        "passports",
        "notices",
        ...(me.admin ? ["analytics"] : []),
      ];
      const entries = await Promise.all(
        keys.map(async (k) => [k, (await api.get("/" + k)).data]),
      );
      if (id === seq.current) {
        D(Object.fromEntries(entries));
        U(me);
        E("");
      }
    } catch (e) {
      if (id !== seq.current) return;
      if (e.response?.status === 401) {
        U(null);
        D(null);
        E("");
        A(false);
        setSettings(false);
      } else E(message(e));
    }
  }, []);
  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 30000);
    return () => clearInterval(timer);
  }, [refresh]);
  if (user === null)
    return (
      <Entry
        onAuth={() => {
          U(undefined);
          refresh();
        }}
      />
    );
  if (!data && !err)
    return (
      <div className="work">
        <Loading />
      </div>
    );
  if (!data)
    return (
      <div className="empty">
        {err || "Opening LostLink…"}
        {err && <button onClick={refresh}>Retry</button>}
      </div>
    );
  const nav = [
    ["/", "Explore", Compass],
    ["/mine", "My reports", Files],
    [
      "/claims",
      user.admin ? "Review desk" : "My claims",
      user.admin ? ShieldCheck : BadgeCheck,
    ],
    ["/tags", "QR passports", QrCode],
    ["/inbox", "Notifications", Bell],
  ];
  const active = nav.find((n) => n[0] === pathname);
  if (!active) return <Navigate to="/" replace />;
  const unread = data.notices.filter((n) => !n.seen).length;
  async function run(fn) {
    try {
      await fn();
      refresh();
    } catch (e) {
      E(message(e));
    }
  }
  return (
    <div className="shell">
      <aside>
        <Brand />
        <nav>
          {nav.map(([to, name, Icon]) => (
            <NavLink key={to} to={to}>
              <Icon size={19} />
              <span>{name}</span>
              {to === "/inbox" && unread > 0 && <small>{unread}</small>}
            </NavLink>
          ))}
        </nav>
        <footer>
          <b>{user.name}</b>
          <p>{user.admin ? "Administrator" : "Campus member"}</p>
          <button onClick={() => run(() => api.post("/logout"))}>
            <LogOut size={16} />
            Sign out
          </button>
        </footer>
      </aside>
      <main className="work">
        <header className="row">
          <div>
            <small>Lost &amp; found</small>
            <h2>{active[1]}</h2>
          </div>
          <div className="line">
            <button
              className="soft"
              aria-label="Account settings"
              title="Account settings"
              onClick={() => setSettings(true)}
            >
              <Settings size={17} />
            </button>
            <ThemeButton />
            <button className="soft" aria-label="Refresh" onClick={refresh}>
              <RefreshCw size={17} />
            </button>
            <button onClick={() => A(true)}>
              <Plus size={18} />
              Report item
            </button>
          </div>
        </header>
        {err && <p role="alert">{err}</p>}
        {pathname === "/" && (
          <section className="hero">
            <div>
              <small>Campus network</small>
              <h2>Lost something?</h2>
              <p>
                Explore open reports or post yours to find possible matches.
              </p>
            </div>
            <img src="/campus.svg" alt="" />
          </section>
        )}
        {["/", "/mine"].includes(pathname) && (
          <Reports
            key={pathname}
            items={data.reports}
            mine={pathname === "/mine"}
            claims={data.claims}
            refresh={refresh}
          />
        )}
        {pathname === "/claims" && (
          <Desk
            claims={data.claims}
            analytics={data.analytics}
            refresh={refresh}
          />
        )}
        {pathname === "/tags" && (
          <Passports tags={data.passports} refresh={refresh} />
        )}
        {pathname === "/inbox" && (
          <>
            {unread > 0 && (
              <button onClick={() => run(() => api.post("/notices/read"))}>
                Mark all read
              </button>
            )}
            {data.notices.length === 0 && <p>No updates yet.</p>}
            {data.notices.map((n) => (
              <div key={n.id} className="panel">
                {!n.seen && <strong>New · </strong>}
                {n.message}
                <p>{new Date(n.created).toLocaleString()}</p>
              </div>
            ))}
          </>
        )}
        {settings && (
          <Profile
            user={user}
            refresh={refresh}
            close={() => setSettings(false)}
          />
        )}
        {adding && <NewReport close={() => A(false)} refresh={refresh} />}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Routes>
      <Route path="/return/:token" element={<Entry />} />
      <Route
        path="*"
        element={
          <React.Suspense fallback={<Loading />}>
            <Home />
          </React.Suspense>
        }
      />
    </Routes>
  </BrowserRouter>,
);

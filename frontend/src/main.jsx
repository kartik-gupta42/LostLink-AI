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
  Building2,
  Globe,
  ClipboardList,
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
import { Organizations, Platform, switchOrg } from "./Organizations";
import Operations, { Lookup } from "./Operations";
import { PublicSearch, Filters, Pager } from "./Discovery";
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
import { api, message, noticeGroups, watchNotices } from "./api";
import "./style.css";

function Home() {
  const [user, U] = useState(),
    [data, D] = useState(null),
    [err, E] = useState(""),
    [adding, A] = useState(false);
  const [settings, setSettings] = useState(false);
  const { pathname } = useLocation();
  const seq = useRef(0);
  const [filters, F] = useState({}),
    [page, P] = useState(0);
  const tokenRoute = pathname.match(/^\/custody\/(\d+)\//);
  const selected = tokenRoute?.[1] || sessionStorage.getItem("lostlink.org");
  const listing = ["/", "/mine"].includes(pathname);
  const params = listing
    ? {
        ...filters,
        offset: page * 24,
        limit: 25,
        mine: pathname === "/mine",
        explore: pathname === "/",
      }
    : {};
  useEffect(() => {
    P(0);
    F({});
  }, [pathname]);
  const refresh = useCallback(async () => {
    const id = ++seq.current;
    try {
      const me = (await api.get("/me")).data;
      const directory = (await api.get("/organizations")).data;
      const eligible = directory.organizations.filter(
        (o) => o.accepted && o.status === "active",
      );
      const oid =
        eligible.find((o) => o.id === Number(selected))?.id ||
        eligible.find((o) => o.id === me.home)?.id ||
        eligible[0]?.id;
      if (!oid)
        throw new Error("No active organization. Contact platform support.");
      if (id !== seq.current) return;
      api.defaults.headers.common["X-Organization"] = String(oid);
      const workspace = (await api.get("/workspace")).data;
      Object.assign(me, {
        org_id: oid,
        admin: workspace.admin,
        role: workspace.role,
        org: workspace,
      });
      const keys = [
        "organization",
        "places",
        "totals",
        ...(me.admin ? ["members", "audit", "complaints"] : []),
        ...(me.platform && pathname === "/platform" ? ["platform", "accounts"] : []),
        ...(pathname === "/operations" && (me.admin || me.role === "staff")
          ? ["operations"]
          : []),
        "reports",
        "claims",
        "passports",
        "notices",
        ...(me.admin ? ["analytics"] : []),
      ];
      const entries = await Promise.all(
        keys.map(async (k) => [
          k,
          (
            await api.get("/" + k, {
              params:
                k === "reports"
                  ? params
                  : k === "operations"
                    ? { offset: page * 50 }
                    : {},
            })
          ).data,
        ]),
      );
      if (id === seq.current) {
        D({ ...Object.fromEntries(entries), organizations: directory });
        U(me);
        E("");
      }
    } catch (e) {
      if (id !== seq.current) return;
      D(null);
      if (e.response?.status === 401) {
        sessionStorage.removeItem("lostlink.org");
        U(null);
        D(null);
        E("");
        A(false);
        setSettings(false);
      } else E(message(e));
    }
  }, [page, filters, pathname]);
  useEffect(() => {
    refresh();
  }, [refresh]);
  useEffect(() => {
    if (!user?.org_id) return;
    return watchNotices(user.org_id, refresh);
  }, [user?.org_id, refresh]);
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
        <p role={err ? "alert" : "status"}>{err || "Opening LostLink..."}</p>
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
    ["/organizations", "Organizations", Building2],
    ...(user.admin || user.role === "staff"
      ? [["/operations", "Custody", ClipboardList]]
      : []),
    ...(user.platform ? [["/platform", "Platform", Globe]] : []),
    ...(tokenRoute ? [[pathname, "Custody tag", ClipboardList]] : []),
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
          <p>{user.role}</p>
          <button onClick={() => run(() => api.post("/logout"))}>
            <LogOut size={16} />
            Sign out
          </button>
        </footer>
      </aside>
      <main className="work">
        <div className="row">
          <select
            className="org-select"
            aria-label="Active organization"
            value={user.org_id}
            onChange={(e) => switchOrg(e.target.value)}
          >
            {data.organizations.organizations
              .filter((o) => o.accepted && o.status === "active")
              .map((o) => (
                <option key={o.id} value={o.id}>
                  {o.name} · {o.role}
                </option>
              ))}
          </select>
          <a href="/public">Public search</a>
        </div>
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
              <small>{user.org.name}</small>
              <h2>Lost something?</h2>
              <p>
                Explore open reports or post yours to find possible matches.
              </p>
            </div>
            <img src="/campus.svg" alt="" />
          </section>
        )}
        {pathname === "/organizations" && (
          <Organizations data={data} user={user} refresh={refresh} />
        )}
        {pathname === "/platform" && data.platform && (
          <Platform accounts={data.accounts} stats={data.platform} refresh={refresh} />
        )}
        {pathname === "/operations" && data.operations && (
          <>
            <Operations items={data.operations} user={user} refresh={refresh} />
            <Pager
              page={page}
              change={P}
              more={data.operations.length === 50}
            />
          </>
        )}
        {tokenRoute && <Lookup />}
        {listing && (
          <Filters
            key={"filters-" + pathname}
            places={data.places}
            apply={(f) => {
              F(f);
              P(0);
            }}
          />
        )}
        {["/", "/mine"].includes(pathname) && (
          <Reports
            key={"reports-" + pathname}
            places={data.places}
            org={user.org}
            totals={data.totals}
            filters={filters}
            updateFilters={(values) => {
              P(0);
              F({ ...filters, ...values });
            }}
            items={data.reports.slice(0, 24)}
            mine={pathname === "/mine"}
            claims={data.claims}
            refresh={refresh}
          />
        )}
        {listing && (
          <Pager page={page} change={P} more={data.reports.length > 24} />
        )}
        {pathname === "/claims" && (
          <Desk
            claims={data.claims}
            analytics={data.analytics}
            refresh={refresh}
          />
        )}
        {pathname === "/tags" && (
          <Passports
            oid={user.org_id}
            tags={data.passports}
            refresh={refresh}
          />
        )}
        {pathname === "/inbox" && (
          <>
            {unread > 0 && (
              <button onClick={() => run(() => api.post("/notices/read"))}>
                Mark all read
              </button>
            )}
            {data.notices.length === 0 && <p>No updates yet.</p>}
            <p role="status">{unread} unread notifications</p>
            {noticeGroups(data.notices).map(([label,rows]) => (
              <section key={label} aria-label={label} className="stack">
              <h2>{label} ({rows.length})</h2>
              {rows.map((n) => (
              <div key={n.id} className="panel">
                {!n.seen && <strong>New · </strong>}
                {n.message}
                <p>{new Date(n.created).toLocaleString()}</p>
              </div>
              ))}
              </section>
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
        {adding && (
          <NewReport
            org={user.org}
            places={data.places}
            close={() => A(false)}
            refresh={refresh}
          />
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Routes>
      <Route path="/public" element={<PublicSearch />} />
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

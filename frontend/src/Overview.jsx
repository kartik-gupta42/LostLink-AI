import React, { useState } from "react";
import {
  Moon,
  Sun,
  Search,
  PackageCheck,
  Files,
  ArrowUpRight,
} from "lucide-react";
import { Link } from "react-router-dom";
import { overview } from "./api";

export function ThemeButton() {
  const [dark, setDark] = useState(
    document.documentElement.dataset.theme === "dark",
  );
  const label = dark ? "Switch to light mode" : "Switch to dark mode";
  function change() {
    const value = dark ? "light" : "dark";
    document.documentElement.dataset.theme = value;
    try {
      localStorage.setItem("lostlink.theme", value);
    } catch {}
    setDark(!dark);
  }
  return (
    <button
      type="button"
      className="soft theme-toggle"
      aria-label={label}
      title={label}
      onClick={change}
    >
      {dark ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  );
}

export function Loading({ label = "Opening LostLink" }) {
  return (
    <div className="skeleton" role="status">
      <span className="sr-only">{label}</span>
      {[1, 2, 3].map((key) => (
        <div key={key}>
          <i />
          <i />
          <i />
        </div>
      ))}
    </div>
  );
}

export function Overview({ items, filter, onFilter, totals }) {
  const counts = totals || overview(items);
  return (
    <section aria-label="Report totals" className="totals">
      {[
        [Search, "Lost items", "lost"],
        [PackageCheck, "Found items", "found"],
      ].map(([Icon, name, key]) => (
        <button
          key={key}
          aria-pressed={filter === key}
          onClick={() => onFilter(filter === key ? "" : key)}
        >
          <Icon />
          <span>{name}</span>
          <b>{counts[key]}</b>
        </button>
      ))}
      <Link to="/mine">
        <Files />
        <span>My open reports</span>
        <b>{counts.mine}</b>
        <ArrowUpRight size={15} />
      </Link>
    </section>
  );
}

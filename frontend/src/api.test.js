import { it, expect } from "vitest";
import { visible, noticeGroups, message } from "./api";
const a = {
  kind: "lost",
  status: "open",
  location: "Main Library",
  mine: false,
};
const b = { kind: "found", status: "recovered", title: "Red bag", mine: true };
it("searches locations ignoring case", () =>
  expect(visible([a, b], "LIB", "lost", false)).toEqual([a]));
it("hides recovered items on Explore", () =>
  expect(visible([a, b], "", "found", false)).toEqual([]));
it("keeps personal recovery history", () =>
  expect(visible([a, b], "bag", "", true)).toEqual([b]));
it("explains validation failures", () =>
  expect(
    message({
      response: {
        data: { detail: [{ loc: ["body", "name"], msg: "Required" }] },
      },
    }),
  ).toContain("name"));
it("counts only active campus and personal reports", async () => {
  const { overview } = await import("./api");
  expect(overview([a, b, { ...b, status: "open" }])).toEqual({
    lost: 1,
    found: 1,
    mine: 1,
  });
  expect(overview([])).toEqual({ lost: 0, found: 0, mine: 0 });
});

import { watchNotices } from "./api";
import { it as scenario, vi } from "vitest";
scenario("hidden tabs release notice connections and refresh on return", () => {
  const doc = new EventTarget(),
    close = vi.fn(),
    refresh = vi.fn();
  const env = {
    document: doc,
    setInterval: vi.fn(),
    clearInterval: vi.fn(),
    EventSource: class {
      constructor(url) {
        expect(url).toBe("/api/events?workspace=3");
      }
      close() {
        close();
      }
      addEventListener() {}
    },
  };
  const cleanup = watchNotices(3, refresh, env);
  doc.hidden = true;
  doc.dispatchEvent(new Event("visibilitychange"));
  expect(close).toHaveBeenCalledTimes(1);
  doc.hidden = false;
  doc.dispatchEvent(new Event("visibilitychange"));
  expect(refresh).toHaveBeenCalledTimes(1);
  cleanup();
  doc.dispatchEvent(new Event("visibilitychange"));
  expect(close).toHaveBeenCalledTimes(2);
  expect(env.setInterval).toHaveBeenCalledTimes(2);
});

it("keeps newest-first history within read and unread groups", () => {
  const data = [{id:3,seen:false},{id:2,seen:true},{id:1,seen:false}];
  expect(noticeGroups(data)).toEqual([["Unread",[data[0],data[2]]],["Read history",[data[1]]]]);
  expect(noticeGroups([])).toEqual([]);
});

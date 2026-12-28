import { it, expect } from "vitest";
import { visible, message } from "./api";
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

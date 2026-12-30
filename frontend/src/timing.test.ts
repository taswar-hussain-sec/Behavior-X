import { test, expect, vi, afterEach } from "vitest";
import { Capture } from "./timing";
import { api, setToken, client } from "./api";
let time = 300;
const key = (key: string, code = "Key" + key.toUpperCase()) => ({
  key,
  code,
  location: 0,
  repeat: false,
});
function enter(c: Capture, text: string) {
  let payload;
  for (const char of text) {
    c.press(key(char));
    time += 2;
    payload = c.release(key(char));
  }
  return payload;
}
const sample = "abcdefghijk";
const make = (s = sample) => new Capture(s, () => time);
test("relative integer times and complete payload", () => {
  const c = make(),
    p = enter(c, sample)!;
  expect(p.press).toEqual(Array.from({ length: 11 }, (_, i) => 2 * i));
  expect(p.release[10]).toBe(22);
  expect(c.preview().text).toBe("");
});
test("ties, rollover and submission on final matched release", () => {
  const c = make();
  c.press(key("a"));
  time += 0.2;
  c.press(key("b"));
  time += 1;
  expect(c.release(key("b"))).toBeUndefined();
  expect(enter(c, sample.slice(2))).toBeUndefined();
  const p = c.release(key("a"))!;
  expect(p.press.slice(0, 2)).toEqual([0, 0]);
  expect(p.release.slice(0, 2)).toEqual([19, 1]);
});
test("modifier and backspace are physical actions, repeat is ignored", () => {
  const c = make("A" + sample),
    shift = key("Shift", "ShiftLeft");
  c.press(shift);
  c.press(key("A"));
  c.press({ ...key("A"), repeat: true });
  c.release(shift);
  c.release(key("a"));
  enter(c, "x");
  const b = key("Backspace", "Backspace");
  c.press(b);
  c.release(b);
  expect(enter(c, sample)?.press).toHaveLength(15);
});
test("exact text required", () =>
  expect(enter(make(), sample.toUpperCase())).toBeUndefined());
test("missing release requires restart", () => {
  const c = make();
  c.press(key("a"));
  expect(() => c.press(key("a"))).toThrow();
});
test("wrong location cannot release a key", () => {
  const c = make();
  c.press(key("a"));
  expect(() => c.release({ ...key("a"), location: 1 })).toThrow();
});
test("cancellation erases partial state and blocks continuation", () => {
  const c = make();
  enter(c, "abc");
  c.cancel();
  expect(c.preview().count).toBe(0);
  expect(() => enter(c, sample)).toThrow();
});
test("rejects too few pairs", () =>
  expect(() => enter(make("a"), "a")).toThrow());
test("rejects more than 256 events", () =>
  expect(() => enter(make(), "z".repeat(257))).toThrow());
afterEach(() => {
  vi.unstubAllGlobals();
  setToken("");
});
test("401 ends session and removes private queries", async () => {
  const onEnd = vi.fn(),
    w = new EventTarget();
  w.addEventListener("session-ended", onEnd);
  vi.stubGlobal("window", w);
  setToken("temporary");
  client.setQueryData(["/profiles"], []);
  vi.stubGlobal("fetch", async () =>
    Response.json({ detail: "Expired" }, { status: 401 }),
  );
  await expect(api("/profiles")).rejects.toThrow("Expired");
  expect(onEnd).toHaveBeenCalledOnce();
  expect(client.getQueryData(["/profiles"])).toBeUndefined();
});
test("failed submission is never retried", async () => {
  const fetch = vi.fn().mockRejectedValue(Error());
  vi.stubGlobal("fetch", fetch);
  await expect(api("/verify", {})).rejects.toThrow("Connection interrupted");
  expect(fetch).toHaveBeenCalledOnce();
});

test("preview uses completed pairs and latest release during rollover", () => {
  const c = make();
  c.press(key("a"));
  time += 10;
  c.press(key("b"));
  time += 20;
  c.release(key("b"));
  expect(c.preview()).toMatchObject({ durations: [20], elapsed: 30 });
  time += 15;
  c.release(key("a"));
  expect(c.preview()).toMatchObject({ durations: [45, 20], elapsed: 45 });
  c.cancel();
  expect(c.preview()).toMatchObject({ durations: [], elapsed: 0 });
});

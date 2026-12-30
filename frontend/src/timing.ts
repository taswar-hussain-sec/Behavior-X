export type Stroke = {
  code: string;
  location: number;
  key: string;
  repeat: boolean;
  isComposing?: boolean;
};
export type Payload = {
  press: number[];
  release: number[];
  unit: "ms";
  interrupted: false;
  text_matches: true;
};
const id = (e: Stroke) => e.code + ":" + e.location;
export class Capture {
  private origin?: number;
  private down: number[] = [];
  private up: number[] = [];
  private held = new Map<string, number>();
  private text = "";
  private cancelled = false;
  constructor(
    private sentence: string,
    private clock = () => performance.now(),
  ) {}
  cancel() {
    this.cancelled = true;
    this.text = "";
    this.down = [];
    this.up = [];
    this.held.clear();
    this.origin = undefined;
  }
  private fail(): never {
    this.cancel();
    throw Error("Incomplete or interrupted input. Request a fresh sentence.");
  }
  press(e: Stroke) {
    const now = this.clock();
    if (this.cancelled || e.isComposing || !e.code || e.code === "Unidentified")
      this.fail();
    if (e.repeat && this.held.has(id(e))) return;
    if (e.repeat || this.held.has(id(e)) || this.down.length >= 256)
      this.fail();
    const ms = Math.round(now - (this.origin ??= now));
    if (!Number.isFinite(ms) || ms > 180000 || ms < (this.down.at(-1) ?? 0))
      this.fail();
    if (e.key === "Backspace") this.text = this.text.slice(0, -1);
    else if (e.key.length === 1) this.text += e.key;
    else if (
      !["Shift", "Control", "Alt", "Meta", "CapsLock", "AltGraph"].includes(
        e.key,
      )
    )
      this.fail();
    this.held.set(id(e), this.down.length);
    this.down.push(ms);
  }
  release(e: Stroke): Payload | undefined {
    const now = this.clock(),
      index = this.held.get(id(e));
    if (this.cancelled || index === undefined || this.origin === undefined)
      this.fail();
    const ms = Math.round(now - this.origin);
    if (!Number.isFinite(ms) || ms < this.down[index] || ms > 180000)
      this.fail();
    this.up[index] = ms;
    this.held.delete(id(e));
    if (this.text !== this.sentence || this.held.size) return;
    if (
      this.down.length < 11 ||
      this.down.length !== this.up.length ||
      Math.max(...this.up) === 0
    )
      this.fail();
    const payload: Payload = {
      press: this.down,
      release: this.up,
      unit: "ms",
      interrupted: false,
      text_matches: true,
    };
    this.cancel();
    return payload;
  }
  preview() {
    const durations = this.up.flatMap((u, i) => [u - this.down[i]]);
    return {
      durations,
      elapsed: Math.max(0, ...this.up.filter(Number.isFinite)),
      text: this.text,
      held: [...this.held.keys()].map((k) => k.split(":")[0]),
      count: this.down.length,
      intervals: this.down.slice(1).map((v, i) => v - this.down[i]),
      hold: durations.length
        ? Math.round(durations.reduce((a, b) => a + b) / durations.length)
        : null,
    };
  }
}

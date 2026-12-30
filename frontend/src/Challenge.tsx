import { useEffect, useRef, useState } from "react";
import { RefreshCw } from "lucide-react";
import { Capture, type Payload } from "./timing";
import type { Prompt } from "./api";

const layout = [
  "Q W E R T Y U I O P",
  "A S D F G H J K L",
  "Z X C V B N M",
  "Space",
];
const labels: Record<string, string> = {
  Backspace: "⌫",
  Comma: ",",
  Period: ".",
  Quote: "’",
  Slash: "/",
  Semicolon: ";",
  BracketLeft: "[",
  BracketRight: "]",
  Minus: "−",
  Equal: "=",
  Backquote: "`",
  Backslash: "\\",
  Space: "",
};
export function VirtualKeyboard({ held }: { held: string[] }) {
  return (
    <div className="keyboard" aria-hidden>
      <div className="extras">
        {held
          .filter((k) => !/^Key[A-Z]$/.test(k) && k !== "Space")
          .map((k) => (
            <kbd key={k} className="lit">
              {labels[k] ?? k.replace(/Left|Right/, "")}
            </kbd>
          ))}
      </div>
      {layout.map((row) => (
        <div key={row}>
          {row.split(" ").map((code) => {
            const key = code.length === 1 ? "Key" + code : code;
            return (
              <kbd
                key={key}
                className={
                  (held.includes(key) ? "lit " : "") +
                  (code === "Space" ? "space" : code.length > 1 ? "wide" : "")
                }
              >
                {labels[code] ?? code.replace(/Left|Right|Digit/, "")}
              </kbd>
            );
          })}
        </div>
      ))}
    </div>
  );
}

function Rhythm({ view }: { view: ReturnType<Capture["preview"]> }) {
  const holds = view.durations,
    values = holds.slice(-20),
    sorted = [...holds].sort((a, b) => a - b),
    n = sorted.length;
  const median = n
    ? (sorted[Math.floor(n / 2)] + sorted[Math.floor((n - 1) / 2)]) / 2
    : null;
  const top = Math.max(40, Math.ceil(Math.max(0, ...values) / 40) * 40);
  return (
    <section className="rhythm panel">
      <div>
        <h2>Typing rhythm</h2>
        <p>Key hold duration · ms</p>
        <div className="plot">
          {[0, 1, 2, 3, 4].map((i) => (
            <div key={i} style={{ bottom: i * 25 + "%" }}>
              <span>{(top * i) / 4}</span>
            </div>
          ))}
          {values.length ? (
            values.map((v, i) => (
              <i
                key={n - values.length + i}
                style={{ height: (v / top) * 100 + "%" }}
                title={v + " ms"}
              />
            ))
          ) : (
            <small>Release a key to see your rhythm</small>
          )}
        </div>
      </div>
      <div className="readings">
        <div>
          Median hold<strong>{median ?? "—"} ms</strong>
        </div>
        <div>
          Speed
          <strong>
            {view.elapsed && n >= 2
              ? Math.round((n * 60000) / view.elapsed)
              : "—"}{" "}
            keys/min
          </strong>
        </div>
      </div>
    </section>
  );
}
export function EnrollmentProgress({ count }: { count: number }) {
  return (
    <div className="steps" aria-label={count + " of 5 saved"}>
      {[1, 2, 3, 4, 5].map((i) => (
        <span
          key={i}
          className={count >= i ? "done" : count === i - 1 ? "next" : ""}
        >
          {i}
        </span>
      ))}
    </div>
  );
}
export function TypingChallenge({
  side,
  prompt,
  submit,
  restart,
}: {
  side: (count: number) => React.ReactNode;
  prompt: Prompt;
  submit: (data: Payload) => void;
  restart: () => void;
}) {
  const cap = useRef(new Capture(prompt.sentence));
  const [view, set] = useState(() => cap.current.preview()),
    [error, stop] = useState("");
  const frame = useRef(0),
    end = useRef(false),
    field = useRef<HTMLDivElement>(null);
  function update() {
    if (!frame.current)
      frame.current = requestAnimationFrame(() => {
        frame.current = 0;
        set(cap.current.preview());
      });
  }
  function cancel(message = "Attempt interrupted. Request a fresh sentence.") {
    if (end.current) return;
    end.current = true;
    cap.current.cancel();
    cancelAnimationFrame(frame.current);
    set(cap.current.preview());
    stop(message);
  }
  useEffect(() => {
    const target = field.current!;
    const off = () => cancel();
    const hide = () => {
      if (document.hidden) cancel();
    };
    const paste = (ev: Event) => {
      ev.preventDefault();
      cancel();
    };
    const valid = () =>
      !document.hidden &&
      document.activeElement === target &&
      Date.now() < prompt.expires * 1000;
    const down = (e: KeyboardEvent) => {
      if (e.key === "Tab") {
        cancel();
        return;
      }
      e.preventDefault();
      if (end.current) return;
      if (
        !valid() ||
        e.key === "Escape" ||
        ((e.ctrlKey || e.metaKey) && e.key.length === 1) ||
        (e.shiftKey && e.key === "Insert")
      ) {
        cancel();
        return;
      }
      try {
        cap.current.press(e);
        update();
      } catch {
        cancel();
      }
    };
    const up = (e: KeyboardEvent) => {
      if (end.current) return;
      if (!valid()) {
        cancel();
        return;
      }
      try {
        const payload = cap.current.release(e);
        if (payload) {
          end.current = true;
          cancelAnimationFrame(frame.current);
          set(cap.current.preview());
          submit(payload);
        } else update();
      } catch {
        cancel();
      }
    };
    const timer = setTimeout(
      () => cancel("Challenge expired. Please restart."),
      Math.max(0, prompt.expires * 1000 - Date.now()),
    );
    target.addEventListener("keydown", down);
    target.addEventListener("keyup", up);
    target.addEventListener("blur", off);
    for (const evt of ["paste", "drop", "compositionstart"])
      target.addEventListener(evt, paste);
    window.addEventListener("pagehide", off);
    window.addEventListener("blur", off);
    document.addEventListener("visibilitychange", hide);
    const observer = new IntersectionObserver((entries) => {
      if (!entries[0].isIntersecting) cancel();
    });
    target.focus();
    observer.observe(target);
    return () => {
      clearTimeout(timer);
      observer.disconnect();
      cancelAnimationFrame(frame.current);
      cap.current.cancel();
      target.removeEventListener("keydown", down);
      target.removeEventListener("keyup", up);
      target.removeEventListener("blur", off);
      for (const evt of ["paste", "drop", "compositionstart"])
        target.removeEventListener(evt, paste);
      window.removeEventListener("pagehide", off);
      window.removeEventListener("blur", off);
      document.removeEventListener("visibilitychange", hide);
    };
    // A challenge is mounted once with its own key and immutable submission callback.
  }, []);
  const n = view.text.length,
    wrong = !prompt.sentence.startsWith(view.text);
  useEffect(() => {
    if (error || view.text !== prompt.sentence || !view.held.length) return;
    const timeout = setTimeout(
      () => cancel("Missing key release. Restart this attempt."),
      5000,
    );
    return () => clearTimeout(timeout);
  }, [view, error, prompt.sentence]);
  return (
    <div className="lab">
      <section className="panel challenge">
        <div className="between">
          <span className="eyebrow">Typing challenge</span>
          <button aria-label="Restart attempt" onClick={restart}>
            <RefreshCw />
            Restart
          </button>
        </div>
        <div
          role="textbox"
          aria-describedby="capture-help"
          aria-readonly="true"
          aria-label="Typing challenge"
          className="sentence"
          tabIndex={error ? -1 : 0}
          ref={field}
        >
          {prompt.sentence.split("").map((ch, i) => (
            <span
              key={i}
              className={
                i === n
                  ? "caret"
                  : i < n
                    ? view.text[i] === ch
                      ? "correct"
                      : "incorrect"
                    : ""
              }
            >
              {ch}
            </span>
          ))}
        </div>

        {!error && <VirtualKeyboard held={view.held} />}
        <div
          className={
            wrong || error || n === prompt.sentence.length
              ? "feedback"
              : "sr-only"
          }
        >
          <span
            id="capture-help"
            role="status"
            className={wrong || error ? "bad" : "muted"}
          >
            {error ||
              (wrong
                ? "Use Backspace to correct the highlighted text."
                : n === prompt.sentence.length
                  ? "Release all keys to submit."
                  : "Type exactly as shown. Your final release submits automatically.")}
          </span>
        </div>
      </section>
      {side(n)}
      <Rhythm view={view} />
      <small className="footnote">
        Live preview · Last 20 completed holds · Speed uses completed keys per
        elapsed minute through the latest release. Physical keyboard required.
        Expires {new Date(prompt.expires * 1000).toLocaleTimeString()}.
      </small>
    </div>
  );
}

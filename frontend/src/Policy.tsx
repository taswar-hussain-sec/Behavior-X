import { useState } from "react";
import {
  api,
  client,
  useAction,
  useData,
  type Point,
  type Metrics,
} from "./api";
import { Failure, pct } from "./common";

export const modeName = (name: string | null) =>
  name === "security"
    ? "Security"
    : name === "balanced"
      ? "Balanced"
      : "Unspecified";
export function PolicyMenu() {
  const q = useData<Point>("/policy");
  const { run, busy, error } = useAction();
  const [saved, setSaved] = useState(false);
  if (q.error) return <Failure message={q.error.message} retry={q.refetch} />;
  if (!q.data) return <small>Loading policy…</small>;
  const point = q.data;
  const policy = point.policy === "security" ? "balanced" : "security";
  return (
    <form
      className="stack"
      onSubmit={(e) => {
        e.preventDefault();
        const input = e.currentTarget.elements.namedItem(
          "proof",
        ) as HTMLInputElement;
        const key = input.value.trim();
        input.value = "";
        setSaved(false);
        void run(async (signal) => {
          const next = await api<Point>("/policy", { policy, key }, signal);
          await client.cancelQueries({ queryKey: ["/policy"] });
          if (!signal.aborted) {
            client.setQueryData(["/policy"], next);
            setSaved(true);
          }
        });
      }}
    >
      <div>
        <b>
          {modeName(point.policy)} mode · {point.threshold.toFixed(4)}
        </b>
        <p>
          Applies to new challenges in this session. Security is the default.
        </p>
      </div>
      <label>
        Confirm operator key
        <input
          name="proof"
          type="password"
          autoComplete="off"
          required
          maxLength={128}
        />
      </label>
      <button disabled={busy}>Switch to {modeName(policy)}</button>
      {saved && (
        <small role="status">Policy updated for future challenges.</small>
      )}
      <Failure message={error} />
    </form>
  );
}
export function PolicyComparison({
  points,
}: {
  points: Metrics["operating_points"];
}) {
  const q = useData<Point>("/policy");
  return (
    <section className="panel stack">
      <span className="eyebrow">Phase 6 · Validation only</span>
      <h2>Operating thresholds</h2>
      {q.data && (
        <p>
          Live policy for new challenges ·{" "}
          <b>
            {modeName(q.data.policy)} {q.data.policy_version}
          </b>
        </p>
      )}
      <Failure message={q.error?.message ?? ""} retry={q.refetch} />
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Mode</th>
              <th>Threshold</th>
              <th>FAR</th>
              <th>FRR</th>
            </tr>
          </thead>
          <tbody>
            {[points.balanced, points.security].map((p) => (
              <tr key={p.policy}>
                <td>
                  {modeName(p.policy)} {p.policy_version}
                </td>
                <td className="mono">{p.threshold}</td>
                <td>{pct(p.far)}</td>
                <td>{pct(p.frr)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Security reduced false accepts on validation but rejected more genuine
        attempts. The 5% target applies to that validation sample. Only Balanced
        has a final test benchmark. Live error rates remain unmeasured.
      </p>
    </section>
  );
}

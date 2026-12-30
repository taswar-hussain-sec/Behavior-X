import { useState, lazy } from "react";
import { Link } from "react-router-dom";
import {
  ScanLine,
  UserPlus,
  Users,
  CheckCircle2,
  XCircle,
  ArrowUpRight,
  Trash2,
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Cpu,
  Activity,
} from "lucide-react";
import {
  api,
  client,
  useProfiles,
  useData,
  useAction,
  type Dashboard,
  type Profile,
  type Entry,
  type Page,
  type Metrics,
} from "./api";
import {
  Failure,
  Wait,
  Empty,
  Badge,
  format,
  date,
  pct,
  FingerprintIllustration,
  modelLabel,
} from "./common";
import { Consent } from "./Workflow";
const Trends = lazy(() => import("./Trends"));

import { modeName } from "./Policy";
function Records({ rows, profiles }: { rows: Entry[]; profiles: Profile[] }) {
  const names = new Map(profiles.map((p) => [p.profile_id, p.name]));
  return (
    <div className="scroll records">
      <table>
        <thead>
          <tr>
            {[
              "Profile",
              "Timestamp",
              "Score",
              "Decision",
              "Model",
              "Latency",
              "Policy",
              "Threshold",
            ].map((x) => (
              <th key={x}>{x}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.verification_id}>
              <td>{names.get(r.profile_id) ?? r.profile_id.slice(0, 8)}</td>
              <td>{date(r.timestamp)}</td>
              <td className="mono">{r.score.toFixed(4)}</td>
              <td>
                <Badge accepted={r.accepted} />
              </td>
              <td>{modelLabel(r.model)}</td>
              <td>{r.duration_ms.toFixed(2)} ms</td>
              <td>
                {modeName(r.policy)} {r.policy_version}
              </td>
              <td className="mono">{r.threshold.toFixed(4)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Overview({ ready }: { ready: boolean }) {
  const q = useData<Dashboard>("/dashboard"),
    m = useData<Metrics>("/model/metrics"),
    users = useProfiles();
  const d = q.data;
  if (q.error) return <Failure message={q.error.message} retry={q.refetch} />;
  if (!d) return <Wait />;
  return (
    <div className="stack">
      <section className="panel hero">
        <div className="stack">
          <span className="eyebrow">
            {ready ? "Model ready" : "Model unavailable"} · Local typing
            laboratory
          </span>
          <h1>Your typing identity.</h1>{" "}
          <p>
            {d.enrolled
              ? "Compare a fresh typing sample with a five-sentence profile."
              : "Begin with five short sentences. Capture timing, build a profile, then verify with a new sentence."}
          </p>
          <div className="actions">
            <Link className="primary" to="/enroll">
              <UserPlus />
              {d.enrolled ? "Enroll profile" : "Enroll first profile"}
            </Link>
            <Link className="button" to="/verify">
              <ScanLine />
              Live verification
            </Link>
          </div>
        </div>
        <FingerprintIllustration />
      </section>
      <div className="stats">
        {[Users, Activity, CheckCircle2, XCircle].map((Icon, i) => (
          <div className="panel stat" key={i}>
            <span>
              <Icon />
              {
                ["Enrolled profiles", "Verifications", "Accepted", "Rejected"][
                  i
                ]
              }
            </span>
            <strong>
              {format([d.enrolled, d.attempts, d.accepted, d.rejected][i])}
            </strong>
          </div>
        ))}
      </div>
      {d.attempts > 0 && <Trends total={d.attempts} yes={d.accepted} />}
      <section className="panel stack">
        <div className="between">
          <h2>Recent activity</h2>
          <Link to="/history">
            View history
            <ArrowUpRight />
          </Link>
        </div>
        {d.recent.length ? (
          <Records rows={d.recent} profiles={users.data ?? []} />
        ) : (
          <div className="quiet">
            <Activity />
            Verified attempts will appear here with their scores and processing
            times.
          </div>
        )}
      </section>
      {m.data && (
        <section className="panel between">
          <div>
            <span className="eyebrow">
              <Cpu /> Balanced research benchmark
            </span>
            <h2>
              {m.data.algorithm} · Depth {m.data.max_depth}
            </h2>
          </div>
          <div className="mono">
            {pct(m.data.final_test.metrics.accuracy)} accuracy　{" "}
            {m.data.final_test.metrics.roc_auc.toFixed(4)} ROC-AUC
          </div>
          <Link to="/model">
            Research findings <ArrowRight />
          </Link>
        </section>
      )}
      <Failure
        message={m.error?.message || users.error?.message || ""}
        retry={() => client.invalidateQueries()}
      />
    </div>
  );
}
export function History() {
  const [id, setId] = useState(""),
    [filter, setFilter] = useState(""),
    [offset, setOffset] = useState(0);
  const users = useProfiles();
  const q = useData<Page>(
    "/history?limit=10&offset=" +
      offset +
      (id ? "&profile_id=" + id : "") +
      (filter ? "&accepted=" + filter : ""),
  );
  return (
    <div className="stack">
      <div className="panel actions">
        <label>
          Profile
          <select
            value={id}
            onChange={(e) => {
              setId(e.target.value);
              setOffset(0);
            }}
          >
            <option value="">All profiles</option>
            {users.data?.map((p) => (
              <option key={p.profile_id} value={p.profile_id}>
                {p.name} · {p.profile_id.slice(0, 6)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Decision
          <select
            aria-label="Decision"
            value={filter}
            onChange={(e) => {
              setFilter(e.target.value);
              setOffset(0);
            }}
          >
            <option value="">All decisions</option>
            <option value="true">Accepted</option>
            <option value="false">Rejected</option>
          </select>
        </label>
      </div>
      <Failure message={users.error?.message ?? ""} retry={users.refetch} />
      {q.error ? (
        <Failure message={q.error.message} retry={q.refetch} />
      ) : !q.data ? (
        <Wait />
      ) : (
        <section className="panel stack">
          {q.data.items.length ? (
            <Records rows={q.data.items} profiles={users.data ?? []} />
          ) : (
            <Empty title="No matching records">
              Check your filters or complete a verification.
            </Empty>
          )}
          <div className="between">
            <span>
              {q.data.total} {q.data.total === 1 ? "record" : "records"} · Page{" "}
              {offset / 10 + 1}
            </span>
            <div className="actions">
              <button
                aria-label="Previous page"
                disabled={!offset}
                onClick={() => setOffset(offset - 10)}
              >
                <ChevronLeft />
              </button>
              <button
                aria-label="Next page"
                disabled={offset + 10 >= q.data.total}
                onClick={() => setOffset(offset + 10)}
              >
                <ChevronRight />
              </button>
            </div>
          </div>
        </section>
      )}
    </div>
  );
}
export function Profiles({ clear }: { clear: (id: string) => void }) {
  const q = useProfiles(),
    { run, busy, error } = useAction();
  const [open, toggle] = useState(false),
    [name, setName] = useState(""),
    [consent, setConsent] = useState(false);
  return (
    <div className="stack">
      <div className="between">
        <p>
          Pseudonyms, derived enrollment features and decisions stay on this
          computer until deletion.
        </p>
        <button
          onClick={() => {
            toggle(!open);
            setConsent(false);
          }}
        >
          <UserPlus />
          {open ? "Close" : "Create profile"}
        </button>
      </div>
      {open && (
        <form
          className="panel stack"
          onSubmit={(e) => {
            e.preventDefault();
            if (!consent) return;
            run(async (signal) => {
              await api("/profiles", { name, consent }, signal);
              setName("");
              toggle(false);
              setConsent(false);
              void client.invalidateQueries();
            });
          }}
        >
          <label>
            Pseudonym
            <input
              required
              value={name}
              maxLength={48}
              onChange={(e) => setName(e.target.value)}
            />
          </label>
          <Consent value={consent} set={setConsent} />
          <button
            className="primary"
            disabled={busy || !consent || !name.trim()}
          >
            Save profile
          </button>
        </form>
      )}
      <Failure message={error} />
      {q.error ? (
        <Failure message={q.error.message} retry={q.refetch} />
      ) : !q.data ? (
        <Wait />
      ) : !q.data.length ? (
        <Empty title="No profiles yet" to="/enroll" action="Begin enrollment">
          Create a local pseudonym to get started.
        </Empty>
      ) : (
        q.data.map((p) => (
          <section className="panel between" key={p.profile_id}>
            <div>
              <h2 className="profileName">
                <span>{p.name.slice(0, 1).toUpperCase()}</span>
                {p.name}
              </h2>
              <p>Created {date(p.created)}</p>
              <small className={p.enrolled ? "good" : ""}>
                {p.enrolled ? "Enrolled" : "Pending"} ·{" "}
                {p.profile_id.slice(0, 8)}
              </small>
              <details>
                <summary>Profile details</summary>
                <p>
                  Last attempt{" "}
                  {p.last_verified ? date(p.last_verified) : "Never"}
                  <br />
                  {p.profile_id}
                </p>
              </details>
            </div>
            <div className="actions">
              <Link className="button" to={"/enroll?id=" + p.profile_id}>
                {p.enrolled ? "Re-enroll" : "Enroll"}
              </Link>
              {p.enrolled && (
                <Link className="primary" to={"/verify?id=" + p.profile_id}>
                  Verify
                </Link>
              )}
              <button
                aria-label={"Delete " + p.name}
                className="bad"
                disabled={busy}
                onClick={() => {
                  if (
                    confirm(
                      "Permanently delete " +
                        p.name +
                        ", their template, consent and all history?",
                    )
                  )
                    run(async (signal) => {
                      await api(
                        "/profiles/" + p.profile_id,
                        undefined,
                        signal,
                        "DELETE",
                      );
                      clear(p.profile_id);
                      void client.invalidateQueries();
                    });
                }}
              >
                <Trash2 />
              </button>
            </div>
          </section>
        ))
      )}
    </div>
  );
}

import { modeName } from "./Policy";
import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  ArrowRight,
  Check,
  ShieldCheck,
  ShieldX,
  ScanFace,
  RotateCcw,
} from "lucide-react";
import {
  api,
  client,
  useAction,
  useProfiles,
  useData,
  type Point,
  type Profile,
  type Result,
  type Prompt,
  type Progress,
} from "./api";
import {
  FingerprintIllustration,
  modelLabel,
  Empty,
  Wait,
  Failure,
  date,
  pct,
} from "./common";
import { TypingChallenge, EnrollmentProgress } from "./Challenge";
import type { Payload } from "./timing";

const measures: Record<string, [string, string]> = {
  hold_median: ["Median hold", "ms"],
  iki_median: ["Median press interval", "ms"],
  iki_mad: ["Interval variability (MAD)", "ms"],
  rollover_ratio: ["Rollover", "%"],
  pause_ratio: ["Pauses", "%"],
  keys_per_min: ["Typing speed", "keys/min"],
};

const notes: Record<string, string> = {
  hold_median: "How long a key stays pressed.",
  iki_median: "Time from one press to the next.",
  iki_mad: "How much press intervals vary around the median.",
  rollover_ratio: "How often the next key starts before the previous release.",
  pause_ratio: "Share of intervals classified as pauses.",
  keys_per_min: "Physical key actions per minute.",
};
export function ComparisonChart({
  result,
  details = false,
}: {
  result: Result;
  details?: boolean;
}) {
  return (
    <section className="panel stack">
      <div className="between">
        <h2>Behavioral comparison</h2>
        <small>
          <span className="current">● Current</span>
          {" · "}
          <span className="enrolled">● Enrolled</span>
        </small>
      </div>
      {Object.entries(measures).map(([key, [label, unit]]) => {
        const v = result.summary[key];
        if (!v) return null;
        const vals = [v.current, v.enrolled],
          max = unit === "%" ? 1 : Math.max(...vals.map((n) => n ?? 0), 1);
        return (
          <div className="measure" key={key}>
            <div>
              <b>{label}</b>
              {details && (
                <>
                  <p>{notes[key]}</p>
                  {v.current != null && v.enrolled != null && (
                    <small>
                      Change {v.current > v.enrolled ? "+" : ""}
                      {(
                        (v.current - v.enrolled) *
                        (unit === "%" ? 100 : 1)
                      ).toFixed(2)}{" "}
                      {unit === "%" ? "percentage points" : unit}
                    </small>
                  )}
                </>
              )}
            </div>
            <div>
              {vals.map((n, i) => (
                <div key={i} className="barline">
                  <div>
                    <i style={{ width: ((n ?? 0) * 100) / max + "%" }} />
                  </div>
                  <span>
                    {n == null
                      ? "Unavailable"
                      : unit === "%"
                        ? pct(n)
                        : n.toFixed(1) + " " + unit}
                  </span>
                </div>
              ))}
            </div>
          </div>
        );
      })}
      <small>
        Each row uses its own scale. Enrolled values are five-sentence medians.
        These differences do not explain the model’s decision.
      </small>
    </section>
  );
}
export function BehavioralScoreGauge({ result: r }: { result: Result }) {
  const arc = (v: number) =>
    `M25 130A105 105 0 0 1 ${130 - 105 * Math.cos(Math.PI * v)} ${130 - 105 * Math.sin(Math.PI * v)}`;
  return (
    <svg
      viewBox="0 0 260 162"
      className="gauge"
      role="img"
      aria-label={
        "Match score " +
        r.score.toFixed(4) +
        " threshold " +
        r.threshold.toFixed(4)
      }
    >
      <g strokeWidth="14" strokeLinecap="round" fill="none">
        <path d={arc(1)} stroke={r.accepted ? "#45685b" : "#804147"} />
        <path d={arc(r.score)} stroke="currentColor" />
      </g>
      <path
        d="M130 10V40"
        stroke="#fff"
        strokeWidth="3"
        transform={`rotate(${180 * r.threshold - 90} 130 130)`}
      />
      <text
        x="130"
        y="108"
        textAnchor="middle"
        fill="currentColor"
        fontSize={30}
      >
        {r.score.toFixed(4)}
      </text>
      <text x="130" y="132" textAnchor="middle" fontSize={11} fill="#ffffff">
        MATCH SCORE
      </text>
    </svg>
  );
}
export function VerificationResult({
  result: r,
  profile,
  again,
}: {
  result: Result;
  profile?: string;
  again: () => void;
}) {
  return (
    <div className="stack">
      <section className={"panel result " + (r.accepted ? "accept" : "reject")}>
        <BehavioralScoreGauge result={r} />
        <div className="stack">
          <span className="eyebrow">
            {profile} · {r.accepted ? "Accepted" : "Rejected"}
          </span>
          <h2>
            {r.accepted ? <ShieldCheck /> : <ShieldX />} Behavioral{" "}
            {r.accepted ? "match" : "mismatch"}
          </h2>
          <p>
            {!r.accepted && (
              <>
                Your typing pattern differs from the enrolled behavioral
                profile.
                <br />
              </>
            )}
            {date(r.timestamp)} · {modelLabel(r.model)} ·{" "}
            {r.duration_ms.toFixed(2)} ms
          </p>
          <div className="mono">
            Score {r.score.toFixed(4)}
            <br />
            Required threshold {r.threshold.toFixed(4)}
            <br />
            {modeName(r.policy)} mode · {r.policy_version}
          </div>
          <small>
            The marker shows the locked cutoff. Decisions use full precision.
            This score is not an identity probability.
          </small>
          <div className="actions">
            <button className="primary" onClick={again}>
              <RotateCcw />
              Try again
            </button>
            <Link to="/analytics">
              View analytics <ArrowRight />
            </Link>
            <Link to="/">Return to overview</Link>
          </div>
        </div>
      </section>
      <ComparisonChart result={r} />
    </div>
  );
}
export function Analytics({ result }: { result: Result | null }) {
  const profiles = useProfiles();
  if (!result)
    return (
      <Empty
        title="No comparison in this session"
        action="Start verification"
        to="/verify"
      >
        History stores decisions only. Verify a profile to view its latest
        measurements here.
      </Empty>
    );
  return (
    <div className="stack">
      <div className="panel">
        <h2>
          {profiles.data?.find((p) => p.profile_id === result.profile_id)
            ?.name ?? "Latest verification"}
        </h2>
        <p>
          {date(result.timestamp)} · Latest in-memory comparison only. Flight
          times and historical feature distributions are unavailable.
        </p>
      </div>
      <ComparisonChart details result={result} />
    </div>
  );
}
export function Consent({
  value,
  set,
}: {
  value: boolean;
  set: (v: boolean) => void;
}) {
  return (
    <label className="consent">
      <input
        type="checkbox"
        checked={value}
        onChange={(e) => set(e.target.checked)}
      />
      <span>
        I consent to collecting timing during these challenges and storing
        derived features and decisions locally until I delete my profile.
        Participation is voluntary. I can stop at any time.
      </span>
    </label>
  );
}
export function Workflow({
  verify,
  remember,
}: {
  verify: boolean;
  remember: (r: Result) => void;
}) {
  const [params] = useSearchParams();
  const profiles = useProfiles();
  const live = useData<Point>("/policy");
  const [id, setId] = useState(params.get("id") ?? ""),
    [name, setName] = useState("");
  const [progress, setProgress] = useState<Progress | null>(null),
    [prompt, setPrompt] = useState<Prompt | null>(null);
  const [consent, setConsent] = useState(false),
    [result, setResult] = useState<Result | null>(null),
    [saved, setSaved] = useState(false);
  const { run, error, busy, setError } = useAction();
  const list = profiles.data?.filter((p) => !verify || p.enrolled) ?? [];
  const selected = list.find((p) => p.profile_id === id);
  const target = { profile_id: id };
  const issue = async (uid: string, signal: AbortSignal) => {
    setPrompt(null);
    setPrompt(
      await api<Prompt>(
        "/challenges",
        { profile_id: uid, purpose: verify ? "verify" : "enroll" },
        signal,
      ),
    );
  };
  const begin = () =>
    run(async (signal) => {
      if (!consent || (!selected && !!id)) return;
      if (verify) {
        await issue(id, signal);
        return;
      }
      let uid = id;
      if (!uid) {
        const row = await api<Profile>(
          "/profiles",
          { name: name.trim(), consent: true },
          signal,
        );
        uid = row.profile_id;
        setId(uid);
        void client.invalidateQueries();
      }
      const status = await api<Progress>(
        "/enrollment/" + uid + "/status",
        undefined,
        signal,
      );
      if (status.enrollment_id) {
        setProgress(status);
        return;
      }
      if (
        status.enrolled &&
        !confirm(
          "Re-enroll this profile? Saving five new attempts will replace its current template.",
        )
      )
        return;
      const next = await api<Progress>(
        "/enrollment/start",
        { profile_id: uid, confirm_replace: status.enrolled },
        signal,
      );
      setProgress(next);
      await issue(uid, signal);
    });
  const restart = () => run((signal) => issue(id, signal));
  const submit = (payload: Payload) =>
    run(async (signal) => {
      if (!prompt) return;
      setPrompt(null);
      const data = { ...target, challenge_id: prompt.challenge_id, ...payload };
      try {
        if (verify) {
          const res = await api<Result>("/verify", data, signal);
          remember(res);
          setResult(res);
          void client.invalidateQueries();
        } else
          setProgress(await api<Progress>("/enrollment/attempt", data, signal));
      } catch (e) {
        if (!verify && !signal.aborted) setProgress(null);
        if (verify) void client.invalidateQueries();
        throw e;
      }
    });
  const finish = (cancel: boolean) =>
    run(async (signal) => {
      if (cancel && !confirm("Discard pending enrollment attempts?")) return;
      if (
        !cancel &&
        progress?.enrolled &&
        !confirm("Replace the current template with this enrollment?")
      )
        return;
      setPrompt(null);
      try {
        await api<Progress>(
          "/enrollment/" + (cancel ? "cancel" : "complete"),
          { ...target, enrollment_id: progress?.enrollment_id },
          signal,
        );
        setSaved(!cancel);
        setConsent(false);
        void client.invalidateQueries();
      } finally {
        setProgress(null);
      }
    });
  if (result)
    return (
      <VerificationResult
        profile={selected?.name}
        result={result}
        again={() => {
          setResult(null);
          setConsent(false);
        }}
      />
    );
  if (saved)
    return (
      <Empty
        title="Enrollment complete"
        to={"/verify?id=" + id}
        action="Verify profile"
      >
        All five attempts were saved as a single behavioral profile. Temporary
        vectors have been discarded.
      </Empty>
    );
  if (profiles.isPending) return <Wait />;
  if (profiles.error && !prompt && !progress)
    return (
      <Failure message={profiles.error.message} retry={profiles.refetch} />
    );
  if (verify && !list.length)
    return (
      <Empty
        title="Enroll a profile first"
        action="Start enrollment"
        to="/enroll"
      >
        A five-sentence baseline is required before verification.
      </Empty>
    );
  const active = !!progress || !!prompt;

  const count = progress?.count ?? 0;
  const side = (typed: number) => (
    <section className="profilePanel stack">
      <FingerprintIllustration />
      <div className="identity">
        <span className="eyebrow">
          {verify ? "Verification" : "Enrollment"}
        </span>
        <h2>
          {selected?.name ||
            name.trim() ||
            (verify ? "Select a profile" : "New profile")}
        </h2>
      </div>
      {verify ? (
        <>
          <h2>
            {prompt
              ? "In progress"
              : selected
                ? "Ready to verify"
                : "Awaiting selection"}
          </h2>
          {prompt && <progress value={typed} max={prompt.sentence.length} />}
          <p>
            {prompt ? (
              <b>
                Locked · {modeName(prompt.policy)} {prompt.policy_version} ·{" "}
                {prompt.threshold?.toFixed(4)}
              </b>
            ) : live.data ? (
              <b>
                {modeName(live.data.policy)} mode ·{" "}
                {live.data.threshold.toFixed(4)}
              </b>
            ) : (
              "Checking policy…"
            )}
            <br />
            One fresh sentence compares your rhythm with the enrolled profile.
          </p>
        </>
      ) : (
        <>
          <div className="number">
            <strong>{count}</strong> / 5<small>Sentences saved</small>
          </div>
          <EnrollmentProgress count={count} />
          <h3>
            {count === 5
              ? "5/5 confirmed"
              : prompt
                ? "Sentence " + (count + 1) + " in progress"
                : progress
                  ? count + "/5 confirmed"
                  : "Five sentences to enroll"}
          </h3>
        </>
      )}
      {prompt && (
        <small>
          {typed} / {prompt.sentence.length} characters ·{" "}
          {progress ? count + "/5 confirmed" : "Release all keys to submit"}
        </small>
      )}
      {active && (
        <button
          disabled={busy}
          onClick={() =>
            verify ? (setPrompt(null), setConsent(false)) : finish(true)
          }
        >
          Cancel {verify ? "attempt" : "enrollment"}
        </button>
      )}
    </section>
  );
  return (
    <div className="stack">
      <Failure message={error} />
      {busy ? (
        <div className="panel empty" role="status">
          Processing local request…
        </div>
      ) : prompt ? (
        <TypingChallenge
          key={prompt.challenge_id}
          prompt={prompt}
          restart={restart}
          submit={submit}
          side={side}
        />
      ) : (
        <div className="lab">
          {progress ? (
            <div className="panel stack">
              <h2>
                {progress.count === 5
                  ? "Five attempts confirmed"
                  : "Continue enrollment"}
              </h2>
              <p>
                Session expires {date(progress.expires!)}. Use a physical
                keyboard and stay in the challenge until the final key release.
              </p>
              <div className="actions">
                <button
                  className="primary"
                  onClick={() =>
                    progress.count === 5 ? finish(false) : restart()
                  }
                >
                  {progress.count === 5 ? "Save profile" : "Next sentence"}
                  <ArrowRight />
                </button>
                <button
                  onClick={() =>
                    run(async (signal) => {
                      if (!confirm("Restart and discard pending attempts?"))
                        return;
                      setProgress(null);
                      setProgress(
                        await api<Progress>(
                          "/enrollment/start",
                          {
                            ...target,
                            restart: true,
                            confirm_replace: progress.enrolled,
                          },
                          signal,
                        ),
                      );
                    })
                  }
                >
                  Restart enrollment
                </button>
                <button
                  onClick={() => {
                    setProgress(null);
                    setConsent(false);
                  }}
                >
                  Back to profiles
                </button>
              </div>
            </div>
          ) : (
            <div className="panel stack setup">
              <div className="glyph">
                <ScanFace />
              </div>
              <label>
                Profile
                <select
                  value={id}
                  onChange={(e) => {
                    setId(e.target.value);
                    setConsent(false);
                    setError("");
                  }}
                >
                  <option value="">
                    {verify ? "Choose enrolled profile" : "Create new profile"}
                  </option>
                  {list.map((p) => (
                    <option key={p.profile_id} value={p.profile_id}>
                      {p.name} · {p.enrolled ? "Enrolled" : "Pending"} ·{" "}
                      {p.profile_id.slice(0, 6)}
                    </option>
                  ))}
                </select>
              </label>
              {!verify && !id && (
                <label>
                  Display name or pseudonym
                  <input
                    maxLength={48}
                    value={name}
                    placeholder="Enter a pseudonym"
                    onChange={(e) => setName(e.target.value)}
                  />
                </label>
              )}
              {selected?.enrolled && (
                <span className="good">
                  <Check /> Enrolled profile
                </span>
              )}
              <p>
                {verify
                  ? "Type one new sentence to compare with your enrolled rhythm."
                  : "Type five different sentences to establish your timing baseline."}{" "}
                A physical keyboard is required. Type exactly as displayed.
                Leaving the challenge cancels the attempt.
              </p>
              <Consent value={consent} set={setConsent} />
              <button
                className="primary"
                disabled={
                  !consent || (!selected && (verify || !!id || !name.trim()))
                }
                onClick={begin}
              >
                {verify
                  ? "Start verification"
                  : selected?.enrolled
                    ? "Re-enroll profile"
                    : "Begin enrollment"}
                <ArrowRight />
              </button>
              <small>
                Research demonstration only. No passwords, typed text or key
                identities are sent.
              </small>
            </div>
          )}
          {side(0)}
        </div>
      )}
    </div>
  );
}

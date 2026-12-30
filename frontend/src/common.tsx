import { type ReactNode } from "react";
import { Activity, ArrowRight, RotateCw } from "lucide-react";
import { Link } from "react-router-dom";
export const format = (n: number) => n.toLocaleString("en-US");
export const pct = (x: number) => (x * 100).toFixed(2) + "%";
export const date = (n: number) =>
  new Date(n * 1000).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  });
export const modelLabel = (model: string) =>
  model === "phase6/xgb7" ? "XGBoost · Depth 7" : model;
export function Logo() {
  return (
    <span className="brand">
      Behavior
      <img src="/symbol.svg" alt="X" />
    </span>
  );
}
export function SystemStatus({
  online,
  pending = false,
}: {
  online: boolean;
  pending?: boolean;
}) {
  return (
    <span className={"status " + (online ? "good" : pending ? "" : "bad")}>
      <i />
      {online ? "Connected" : pending ? "Connecting" : "API offline"}
    </span>
  );
}
export function Failure({
  message,
  retry,
}: {
  message: string;
  retry?: () => unknown;
}) {
  return message ? (
    <div role="alert" className="notice">
      {message}
      {retry && (
        <button className="link" onClick={retry}>
          <RotateCw />
          Retry
        </button>
      )}
    </div>
  ) : null;
}
export function Wait() {
  return (
    <div role="status" className="empty">
      <Activity /> Loading local data…
    </div>
  );
}
export function Empty({
  title,
  children,
  to,
  action,
}: {
  title: string;
  children: ReactNode;
  to?: string;
  action?: string;
}) {
  return (
    <div className="panel empty">
      <Activity className="glyph" />
      <h2>{title}</h2>
      <p>{children}</p>
      {to && (
        <Link className="primary" to={to}>
          {action}
          <ArrowRight />
        </Link>
      )}
    </div>
  );
}
export function Badge({ accepted }: { accepted: boolean }) {
  return (
    <span className={"status " + (accepted ? "good" : "bad")}>
      <i />
      {accepted ? "Accepted" : "Rejected"}
    </span>
  );
}
export function FingerprintIllustration() {
  return (
    <svg
      className="finger"
      aria-hidden="true"
      viewBox="0 0 240 245"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.55"
      strokeLinecap="round"
    >
      <g transform="rotate(24 120 118)">
        {Array.from({ length: 12 }, (_, i) => {
          const r = 108 - i * 9;
          return (
            <path
              key={i}
              d={`M${117 - r - i * 3} ${138 + i * 9} Q${120 - r} ${125 + i * 6} ${120 - r} 109 A${r} ${r * 1.02} 0 0 1 ${120 + r} 109 Q${120 + r} ${185 - i * 2} ${173 - i * 8} ${220 - i * 6}`}
            />
          );
        })}
      </g>
    </svg>
  );
}

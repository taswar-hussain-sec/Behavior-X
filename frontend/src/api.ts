import { QueryClient, useQuery } from "@tanstack/react-query";
import { useEffect, useRef, useState } from "react";
export interface Profile {
  profile_id: string;
  name: string;
  enrolled: boolean;
  created: number;
  last_verified: number | null;
}
export interface Progress {
  profile_id: string;
  enrollment_id: string | null;
  count: number;
  required: number;
  enrolled: boolean;
  expires: number | null;
}
export interface Point {
  policy: "security" | "balanced";
  policy_version: string;
  threshold: number;
  far: number;
  frr: number;
}
export interface Prompt {
  policy: Point["policy"] | null;
  policy_version: string | null;
  threshold: number | null;
  challenge_id: string;
  purpose: "verify" | "enroll";
  sentence: string;
  expires: number;
}
export interface Entry {
  policy: Point["policy"] | null;
  policy_version: string | null;
  verification_id: string;
  profile_id: string;
  timestamp: number;
  score: number;
  accepted: boolean;
  threshold: number;
  model: string;
  duration_ms: number;
}
export interface Result extends Entry {
  message: string;
  summary: Record<string, { current: number | null; enrolled: number | null }>;
}
export interface Page {
  items: Entry[];
  total: number;
  offset: number;
  limit: number;
}
export interface Dashboard {
  profiles: number;
  enrolled: number;
  attempts: number;
  accepted: number;
  rejected: number;
  average_ms: number | null;
  recent: Entry[];
}
export interface Metrics {
  operating_points: Record<Point["policy"], Point>;
  version: string;
  algorithm: string;
  max_depth: number;
  features: number;
  enrollment: string;
  training_participants: number;
  validation_participants: number;
  validation: Record<
    string,
    { roc_auc: number; balanced_accuracy: number; eer: number; n: number }
  >;
  final_test: {
    participants: number;
    comparisons: number;
    threshold: number;
    metrics: Record<string, number>;
    ci95: Record<string, [number, number]>;
    matrix: number[][];
  };
}
export const base =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api";
if (!/^http:\/\/(127\.0\.0\.1|localhost):\d{1,5}\/api$/.test(base))
  throw Error("Use a loopback API URL ending in /api");
export const client = new QueryClient({
  defaultOptions: {
    queries: { retry: false, refetchOnWindowFocus: false, staleTime: 10000 },
  },
});
let token = "";
export const setToken = (value: string) => {
  token = value;
};
export function expire() {
  setToken("");
  client.removeQueries({ predicate: (q) => q.queryKey[0] !== "/health" });
  window.dispatchEvent(new Event("session-ended"));
}
export async function api<T>(
  path: string,
  body?: unknown,
  signal?: AbortSignal,
  method = body ? "POST" : "GET",
): Promise<T> {
  const auth = token;
  const timer = AbortSignal.timeout(15000);
  const r = await fetch(base + path, {
    method,
    headers: {
      ...(auth ? { Authorization: "Bearer " + auth } : {}),
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
    signal: signal ? AbortSignal.any([signal, timer]) : timer,
  }).catch(() => {
    throw Error(
      "Connection interrupted. Check the local API and refresh the record before retrying.",
    );
  });
  if (!r.ok) {
    if (r.status === 401 && auth && token === auth) expire();
    const err = await r.json().catch(() => null);
    throw Error(
      typeof err?.detail === "string"
        ? err.detail
        : "Request failed (" + r.status + ").",
    );
  }
  if (signal?.aborted) throw Error("Canceled");
  return r.status === 204 ? (undefined as T) : await r.json();
}
export function useData<T>(path: string) {
  return useQuery({
    queryKey: [path],
    queryFn: ({ signal }) => api<T>(path, undefined, signal),
  });
}
export function useProfiles() {
  return useQuery({
    queryKey: ["/profiles"],
    queryFn: async ({ signal }) => {
      const all: Profile[] = [];
      for (;;) {
        const page = await api<Profile[]>(
          "/profiles?limit=100&offset=" + all.length,
          undefined,
          signal,
        );
        all.push(...page);
        if (page.length < 100) return all;
      }
    },
  });
}
export function useAction() {
  const control = useRef<AbortController | null>(null);
  const [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  useEffect(() => () => control.current?.abort(), []);
  async function run(fn: (signal: AbortSignal) => Promise<void>) {
    if (control.current) return;
    const ctrl = new AbortController();
    control.current = ctrl;
    setBusy(true);
    setError("");
    try {
      await fn(ctrl.signal);
    } catch (e) {
      if (!ctrl.signal.aborted)
        setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      control.current = null;
      setBusy(false);
    }
  }
  return { busy, error, run, setError };
}

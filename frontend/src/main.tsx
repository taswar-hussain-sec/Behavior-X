import { useEffect, useState, useRef, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  NavLink,
  Routes,
  Route,
  Navigate,
  useLocation,
  Link,
} from "react-router-dom";
import { QueryClientProvider, useQuery } from "@tanstack/react-query";
import { MotionConfig, motion } from "motion/react";
import {
  Menu,
  X,
  LogOut,
  KeyRound,
  Eye,
  EyeOff,
  ArrowRight,
  ShieldCheck,
  LockKeyhole,
  Activity,
} from "lucide-react";
import { api, setToken, expire, useAction, client, type Result } from "./api";
import {
  Logo,
  FingerprintIllustration,
  Failure,
  Wait,
  SystemStatus,
} from "./common";
import { Overview, History, Profiles } from "./Records";
import { Workflow, Analytics } from "./Workflow";
import "@fontsource-variable/manrope";
import "@fontsource-variable/dm-sans";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@fontsource/ibm-plex-mono/latin-600.css";
import "./style.css";
const Model = lazy(() => import("./Model"));

const nav = [
  ["/", "Overview"],
  ["/enroll", "Live Lab"],
  ["/analytics", "Analytics"],
  ["/model", "Research"],
  ["/history", "History"],
  ["/profiles", "Profiles"],
];
const titles: Record<string, string> = {
  "/analytics": "Inside your typing pattern.",
  "/model": "The science behind Behavior X.",
  "/history": "Every attempt, recorded.",
  "/profiles": "Behavioral identities.",
};
type Connection = { online: boolean; pending: boolean };
function Access({
  connect,
  status,
  retry,
  expired,
}: {
  connect: (expires: number) => void;
  status: Connection;
  retry: () => unknown;
  expired: boolean;
}) {
  const input = useRef<HTMLInputElement>(null);
  const [show, toggle] = useState(false);
  const { busy, error, run } = useAction();
  return (
    <div className="access">
      <header className="between">
        <Logo />
        <SystemStatus {...status} />
      </header>
      <main className="entry">
        <div className="art">
          <FingerprintIllustration />
          <div className="artlabel">
            <span>01</span> Behavioral Biometric Authentication
          </div>
          <h1>
            Your identity is more
            <br /> than your <em>password.</em>
          </h1>
          <p>
            Explore how the timing of everyday keystrokes can help verify
            identity.
          </p>
        </div>
        <motion.form
          initial={{ y: 10, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          className="panel stack login"
          onSubmit={(e) => {
            e.preventDefault();
            run(async (signal) => {
              const key = input.current!.value.trim();
              input.current!.value = "";
              toggle(false);
              const result = await api<{ token: string; expires: number }>(
                "/session",
                { key },
                signal,
              );
              setToken(result.token);
              connect(result.expires);
            });
          }}
        >
          <div className="glyph">
            <LockKeyhole />
          </div>
          <div>
            <span className="eyebrow">Local workspace</span>
            <h2>Operator access</h2>
            <p>
              Enter your local key to manage profiles and run typing challenges.
            </p>
          </div>
          {expired && (
            <small role="status">
              Session ended. Connect again to continue.
            </small>
          )}
          <label>
            Operator key
            <span className="secret">
              <KeyRound />
              <input
                ref={input}
                type={show ? "text" : "password"}
                aria-label="Operator key"
                placeholder="Enter operator key"
                required
                autoComplete="off"
                spellCheck={false}
                maxLength={128}
              />
              <button
                type="button"
                className="icon"
                onClick={() => toggle(!show)}
                aria-label={show ? "Hide key" : "Show key"}
              >
                {show ? <EyeOff /> : <Eye />}
              </button>
            </span>
          </label>
          <Failure message={error} />
          {!status.online && !status.pending && (
            <Failure
              message="Start the local FastAPI server first."
              retry={retry}
            />
          )}
          <button className="primary" disabled={!status.online || busy}>
            {busy ? "Connecting…" : "Connect to workspace"} <ArrowRight />
          </button>
          <details>
            <summary>Where do I find my key?</summary>
            <p>
              On the host Mac, privately read{" "}
              <code>data/local_demo/operator.key</code> from the project folder.
              Keep it out of shared screenshots.
            </p>
          </details>
          <small className="privacy">
            <ShieldCheck />
            Operator access is separate from biometric verification. No typing
            rhythm is captured here.
          </small>
        </motion.form>
      </main>
      <footer className="between">
        <span>BEHAVIOR X　 /　 UNIVERSITY RESEARCH DEMO</span>
        <span>LOCAL ONLY　 ·　 V1.0</span>
      </footer>
    </div>
  );
}
import { PolicyMenu } from "./Policy";
function Shell({ status, logout }: { status: Connection; logout: () => void }) {
  const { pathname, search } = useLocation();
  const [drawer, setDrawer] = useState(false),
    [last, remember] = useState<Result | null>(null);
  useEffect(() => {
    setDrawer(false);
    window.scrollTo(0, 0);
  }, [pathname, search]);
  return (
    <div className="layout">
      <header className="mast">
        <Link to="/">
          <Logo />
        </Link>
        <nav className={drawer ? "open" : ""}>
          {nav.map(([path, label]) => (
            <NavLink
              key={path}
              to={path}
              className={({ isActive }) =>
                isActive || (path === "/enroll" && pathname === "/verify")
                  ? "active"
                  : ""
              }
              onClick={() => setDrawer(false)}
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="tools">
          <SystemStatus {...status} />
          <details
            className="session"
            key={pathname + search}
            onToggle={(e) => {
              if (!e.currentTarget.open)
                e.currentTarget.querySelector("form")?.reset();
            }}
          >
            <summary aria-label="Operator menu">O</summary>
            <div className="panel stack">
              <b>Local operator</b>
              <small>
                {status.online ? "XGBoost ready" : "Model unavailable"}
              </small>
              <PolicyMenu />
              <button onClick={logout}>
                <LogOut />
                End session
              </button>
            </div>
          </details>
          <button
            className="mobile"
            aria-expanded={drawer}
            aria-label={drawer ? "Close navigation" : "Open navigation"}
            onClick={() => setDrawer(!drawer)}
          >
            {drawer ? <X /> : <Menu />}
          </button>
        </div>
      </header>
      <div className="body">
        <main>
          <motion.div
            key={pathname + search}
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.18 }}
          >
            <Suspense fallback={<Wait />}>
              {titles[pathname] && <h1>{titles[pathname]}</h1>}
              {(pathname === "/enroll" || pathname === "/verify") && (
                <div className="between intro">
                  <div>
                    <h1>
                      {pathname === "/verify"
                        ? "Is it really you?"
                        : "Learn your rhythm."}
                    </h1>
                    <p>
                      {pathname === "/verify"
                        ? "Type a fresh sentence to compare your rhythm with your enrolled profile."
                        : "Type five sentences at your natural pace to build your profile."}
                    </p>
                  </div>
                  <div className="switch">
                    <NavLink to="/enroll">Enroll</NavLink>
                    <NavLink to="/verify">Verify</NavLink>
                  </div>
                </div>
              )}
              <Routes>
                <Route path="/" element={<Overview ready={status.online} />} />
                <Route
                  path="/enroll"
                  element={<Workflow verify={false} remember={remember} />}
                />
                <Route
                  path="/verify"
                  element={<Workflow verify remember={remember} />}
                />
                <Route
                  path="/profiles"
                  element={
                    <Profiles
                      clear={(id) => {
                        if (last?.profile_id === id) remember(null);
                      }}
                    />
                  }
                />
                <Route
                  path="/analytics"
                  element={<Analytics result={last} />}
                />
                <Route path="/history" element={<History />} />
                <Route path="/model" element={<Model />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </Suspense>
          </motion.div>
          <footer>
            <Activity /> Behavioral Biometric Authentication · Research
            demonstration only
          </footer>
        </main>
      </div>
    </div>
  );
}
function App() {
  const [expiry, setExpiry] = useState(0),
    [ended, setEnded] = useState(false);
  const q = useQuery({
    queryKey: ["/health"],
    queryFn: ({ signal }) =>
      api<{ status: string }>("/health", undefined, signal),
    refetchInterval: 30000,
  });
  const status = {
    online: q.data?.status === "ok" && !q.error,
    pending: q.isPending,
  };
  useEffect(() => {
    const end = () => {
      setExpiry(0);
      setEnded(true);
    };
    window.addEventListener("session-ended", end);
    const check = () => {
      if (expiry && Date.now() >= expiry * 1000) expire();
    };
    const timer = expiry
      ? window.setTimeout(check, Math.max(0, expiry * 1000 - Date.now() + 10))
      : 0;
    document.addEventListener("visibilitychange", check);
    return () => {
      clearTimeout(timer);
      window.removeEventListener("session-ended", end);
      document.removeEventListener("visibilitychange", check);
    };
  }, [expiry]);
  function logout() {
    void api("/session", undefined, undefined, "DELETE").catch(() => {});
    expire();
    setEnded(false);
    void q.refetch();
  }
  return expiry ? (
    <Shell status={status} logout={logout} />
  ) : (
    <Access
      status={status}
      expired={ended}
      connect={setExpiry}
      retry={q.refetch}
    />
  );
}
createRoot(document.getElementById("root")!).render(
  <MotionConfig reducedMotion="user">
    <QueryClientProvider client={client}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </MotionConfig>,
);

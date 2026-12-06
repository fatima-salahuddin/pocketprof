import { useEffect, useRef, useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Roo } from "../components/Roo";
import { Brand, ErrorNote } from "../components/ui";
import { get, login, signup } from "../lib/api";
import { homeFor, useAuth } from "../lib/auth";

/** Seed accounts offered by the API in development and demo mode only (never in a pilot). */
interface DemoAccount { role: "student" | "teacher" | "admin"; name: string; email: string; password: string }
const ROLE_LABEL = { student: "Student", teacher: "Teacher", admin: "Admin" };

export default function Login() {
  const { user } = useAuth();
  const nav = useNavigate();
  const from = (useLocation().state as { from?: string } | null)?.from;
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [demo, setDemo] = useState<DemoAccount[]>([]);
  const submitRef = useRef<HTMLButtonElement>(null);

  // The API may still be starting when this page first loads, so keep asking for a while before giving up.
  useEffect(() => {
    let alive = true;
    let timer: number | undefined;
    const load = (attempt: number) => {
      get<DemoAccount[]>("/auth/demo-accounts")
        .then((list) => { if (alive) setDemo(list); })
        .catch(() => { if (alive && attempt < 10) timer = window.setTimeout(() => load(attempt + 1), 1500); });
    };
    load(0);
    return () => { alive = false; window.clearTimeout(timer); };
  }, []);

  function fill(a: DemoAccount) {
    setMode("signin");
    setEmail(a.email);
    setPassword(a.password);
    setError(null);
    submitRef.current?.focus();
  }

  if (user) return <Navigate to={from ?? homeFor(user)} replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const u = mode === "signin" ? await login(email, password) : await signup(name, email, password);
      nav(from ?? homeFor(u), { replace: true });
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-shell">
      <section className="auth-intro">
        <Brand />
        <h1>Your course's own assistant.</h1>
        <p className="lede">
          PocketProf answers from your teacher's Google Classroom material only: the slides, notes, assignment
          briefs and announcements of your class. Every answer shows where it came from, and when the material
          doesn't cover something, it says so.
        </p>
      </section>

      <section className="auth-proof" aria-label="How PocketProf answers">
        <figure className="auth-demo">
          <p className="demo-q">How does a min-heap stay ordered after an insert?</p>
          <p className="demo-a">
            The new element is sifted up: it is swapped with its parent while it is smaller.
            <span className="cite static on">S1</span>
          </p>
          <p className="demo-src">
            <span className="cite static on">S1</span>
            <span><strong>Week 7 - Heaps.pptx</strong>, slide 12</span>
          </p>
          <figcaption>An example. Your answers come from your own class.</figcaption>
        </figure>
        <ul className="auth-points">
          <li><strong className="ink-tag">Cited</strong> Each answer links to the exact slide, page or post.</li>
          <li><strong className="ink-tag">Up to date</strong> New posts on Classroom are picked up within a minute.</li>
          <li><strong className="ink-tag">Honest</strong> No answers from outside your class material.</li>
        </ul>
      </section>

      <section className="auth-side">
        <div className="auth-card card">
          <div className="auth-roo">
            <Roo pose="hello" size={76} />
            <p className="roo-line roo-bubble">
              <strong>Hi, I'm Roo.</strong> I only use what your teacher posted.
            </p>
          </div>
          <h2>{mode === "signin" ? "Sign in" : "Create a student account"}</h2>
          <form onSubmit={submit} className="form">
            {mode === "signup" && (
              <label>
                Full name
                <input value={name} onChange={(e) => setName(e.target.value)} required minLength={2} autoComplete="name" />
              </label>
            )}
            <label>
              University email
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
            </label>
            <label>
              Password
              <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required
                     minLength={mode === "signup" ? 8 : 1}
                     autoComplete={mode === "signin" ? "current-password" : "new-password"} />
            </label>
            <ErrorNote error={error} />
            <button ref={submitRef} className="btn primary block" disabled={busy}>
              {busy ? "Please wait..." : mode === "signin" ? "Sign in" : "Create account"}
            </button>
          </form>
          <p className="switch">
            {mode === "signin" ? (
              <>New student? <button className="linklike" onClick={() => setMode("signup")}>Create an account</button></>
            ) : (
              <>Have an account? <button className="linklike" onClick={() => setMode("signin")}>Sign in</button></>
            )}
          </p>
          <p className="fine">Teachers and administrators receive their accounts from the university administrator.</p>
          {demo.length > 0 && (
            <div className="demo-logins">
              <p className="demo-label">Demo accounts <span className="fine">(for testing and demos)</span></p>
              <div className="demo-buttons">
                {demo.map((a) => (
                  <button key={a.role} type="button" className={`demo-btn ${email === a.email ? "on" : ""}`}
                          onClick={() => fill(a)} aria-label={`Fill in the ${ROLE_LABEL[a.role]} demo account`}>
                    <strong>{ROLE_LABEL[a.role]}</strong>
                    <span>{a.name}</span>
                  </button>
                ))}
              </div>
              <p className="fine">Fills in the email and password; then press Sign in.</p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
}

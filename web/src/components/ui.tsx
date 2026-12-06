import { useEffect, useState, type ReactNode } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { ApiError, logout } from "../lib/api";
import { useAuth } from "../lib/auth";
import { courseName } from "../lib/format";
import type { Course } from "../lib/types";
import { Icon, Mark } from "./icons";
import { Roo, RooSays, type RooPose } from "./Roo";

export function Brand() {
  return (
    <Link to="/" className="brand" aria-label="PocketProf home">
      <Mark />
      <span className="brand-name">PocketProf</span>
    </Link>
  );
}

type Theme = "light" | "dark";

function currentTheme(): Theme {
  const set = document.documentElement.dataset.theme;
  if (set === "light" || set === "dark") return set;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

/** Follows the system scheme until the reader picks one; the choice is kept on this device. */
export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(currentTheme);
  const next: Theme = theme === "dark" ? "light" : "dark";
  function flip() {
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("pp-theme", next);
    } catch {
      // Private browsing can refuse storage; the theme still applies for this visit.
    }
    setTheme(next);
  }
  return (
    <button type="button" className="icon-btn" onClick={flip} aria-label={`Switch to the ${next} theme`}
            title={`Switch to the ${next} theme`}>
      <Icon name={theme === "dark" ? "sun" : "moon"} />
    </button>
  );
}

export function TopBar({ children }: { children?: ReactNode }) {
  const { user } = useAuth();
  const nav = useNavigate();
  return (
    <header className="topbar">
      <Brand />
      <nav className="topnav" aria-label="Main">
        {user?.role === "student" && <NavLink to="/courses">My classes</NavLink>}
        {user?.role === "teacher" && <NavLink to="/teacher" end>My classes</NavLink>}
        {user?.role === "teacher" && <NavLink to="/teacher/style">Teaching style</NavLink>}
        {user?.role === "admin" && <NavLink to="/admin">Administration</NavLink>}
        {children}
      </nav>
      <div className="topbar-tools">
        {user && (
          <div className="who">
            <span className="who-name">{user.name}</span>
            <span className="role-tag">{user.role}</span>
          </div>
        )}
        <ThemeToggle />
        {user && (
          <button className="btn small on-shell" aria-label="Sign out"
                  onClick={async () => { await logout(); nav("/login"); }}>
            <Icon name="signout" size={16} />
            <span className="hide-sm">Sign out</span>
          </button>
        )}
      </div>
    </header>
  );
}

export function Page({ children, wide }: { children: ReactNode; wide?: boolean }) {
  return (
    <>
      <TopBar />
      <main className={wide ? "page wide" : "page"}>{children}</main>
    </>
  );
}

/** A full-height work area under the top bar: the ask, notes and practice screens scroll inside it. */
export function Workspace({ children }: { children: ReactNode }) {
  return (
    <div className="workspace">
      <TopBar />
      {children}
    </div>
  );
}

export function StatusPill({ status, label }: { status: string; label?: string }) {
  const text = label ?? { ready: "Ready", syncing: "Reading", new: "Queued", error: "Needs attention",
    indexed: "Indexed", skipped: "Skipped", failed: "Failed", withdrawn: "Withdrawn", running: "Running",
    done: "Done" }[status] ?? status;
  return <span className={`pill pill-${status}`}>{status === "syncing" || status === "running" ? <i className="spin" aria-hidden="true" /> : null}{text}</span>;
}

export function ErrorNote({ error }: { error: unknown }) {
  if (!error) return null;
  const p = error instanceof ApiError ? error.problem : null;
  return (
    <div className="note error" role="alert">
      <p>
        <strong>{p?.title && p.title !== "Error" ? p.title : "Something went wrong"}.</strong>{" "}
        {p?.detail ?? String(error)}
      </p>
      {p?.errors?.length ? (
        <ul>
          {p.errors.slice(0, 8).map((e, i) => (
            <li key={i}>{e.row ? `Row ${e.row}: ` : e.field ? `${e.field}: ` : ""}{e.message}</li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}

/** An empty state. Students' empty states may carry Roo (brand guide: "no conversations, no notes, no practice yet"). */
export function Empty({ title, children, roo }: { title: string; children?: ReactNode; roo?: RooPose }) {
  if (roo) {
    return (
      <div className="empty with-roo">
        <RooSays pose={roo} size={88} className="stack" title={title}>{children}</RooSays>
      </div>
    );
  }
  return (
    <div className="empty">
      <p className="empty-title">{title}</p>
      {children ? <p className="empty-body">{children}</p> : null}
    </div>
  );
}

/** Loading. With `roo`, Roo looks through the pouch instead of the spinner: for reading a class or writing notes. */
export function Spinner({ label = "Loading", roo }: { label?: string; roo?: boolean }) {
  if (roo) {
    return (
      <div className="loading roo-loading" role="status">
        <Roo pose="looking" size={84} />
        <span>{label}...</span>
      </div>
    );
  }
  return <div className="loading" role="status"><i className="spin" aria-hidden="true" /> {label}...</div>;
}

/** Fetch on mount and when deps change; `reload` refetches. */
export function useLoad<T>(load: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let alive = true;
    load().then((d) => alive && (setData(d), setError(null))).catch((e) => alive && setError(e));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);
  return { data, error, reload: () => setTick((t) => t + 1), setData };
}

/** The tabs of one class: ask (chat), notes (M3) and practice (M4). Staff manage practice on the course page. */
export type CourseTab = "ask" | "notes" | "practice" | "mix";

export function CourseNav({ courseId, active }: { courseId: number; active: CourseTab }) {
  const { user } = useAuth();
  const staff = user?.role === "teacher" || user?.role === "admin";
  const items: [string, string, string][] = [
    ["ask", "Ask", `/courses/${courseId}`],
    ["notes", "Notes", `/courses/${courseId}/notes`],
    ["mix", "Content mix", `/courses/${courseId}/mix`],
    staff ? ["practice", "Manage class", `/teacher/courses/${courseId}`] : ["practice", "Practice", `/courses/${courseId}/practice`],
  ];
  return (
    <nav className="course-nav" aria-label="This class">
      {items.map(([k, label, to]) => (
        <Link key={k} to={to} className={active === k ? "on" : ""} aria-current={active === k ? "page" : undefined}>
          {label}
        </Link>
      ))}
    </nav>
  );
}

/** The header of a class workspace: the class code at display scale, what this screen does, and the class tabs. */
export function CourseHead({ course, sub, active, drawer, children }: {
  course: Course; sub: string; active: CourseTab;
  drawer?: { label: string; onToggle: () => void }; children?: ReactNode;
}) {
  return (
    <header className="conv-head">
      <div className="conv-id">
        <h1 className="conv-title">
          <span className="code">{course.code}</span> <span className="conv-name">{courseName(course)}</span>
        </h1>
        <p className="sub">{sub}</p>
      </div>
      <div className="head-tools">
        {drawer && (
          <button className="btn small threads-toggle" onClick={drawer.onToggle} aria-label={drawer.label}>
            <Icon name="menu" size={16} /><span className="hide-sm">{drawer.label}</span>
          </button>
        )}
        <CourseNav courseId={course.id} active={active} />
        {children}
      </div>
    </header>
  );
}

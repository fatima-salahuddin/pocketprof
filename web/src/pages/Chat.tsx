import { useEffect, useMemo, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { Icon } from "../components/icons";
import { Roo } from "../components/Roo";
import { Markdown } from "../components/Markdown";
import { SourcesPanel } from "../components/Sources";
import { CourseHead, ErrorNote, Spinner, TopBar, Workspace, useLoad } from "../components/ui";
import { ApiError, del, download, get, streamChat } from "../lib/api";
import { relativeTime } from "../lib/format";
import type { ChatMessage, Citation, Course, Scope, Source, Thread } from "../lib/types";

/** Sent as the student's turn when they ask for the full answer after a step-by-step reply (UC-02 6a).
 * The server recognises the reveal flag, not this text. */
const REVEAL_TEXT = "Show me the full answer.";

const SUGGESTIONS = [
  "What did we cover last week?",
  "Explain the hardest idea from this week's slides",
  "When is the next assignment due?",
];

interface ThreadDetail extends Thread {
  messages: { id: number; role: "user" | "assistant"; content: string; outcome: ChatMessage["outcome"];
              citations: Citation[] | null; scope: Scope | null; mode: ChatMessage["mode"] }[];
}

export default function Chat() {
  const courseId = Number(useParams().courseId);
  const [params, setParams] = useSearchParams();
  const threadId = params.get("thread") ? Number(params.get("thread")) : null;
  const { data: course, error: courseError } = useLoad(() => get<Course>(`/courses/${courseId}`), [courseId]);
  const threads = useLoad(() => get<Thread[]>(`/threads?course_id=${courseId}`), [courseId]);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [mode, setMode] = useState<"direct" | "scaffolded">("direct");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [activeSources, setActiveSources] = useState<{ sources: Source[]; focus: number | null } | null>(null);
  const [showThreads, setShowThreads] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const createdHere = useRef<number | null>(null);

  // Load a past thread with its citations intact (FR-16).
  useEffect(() => {
    if (threadId != null && threadId === createdHere.current) {
      createdHere.current = null; // this page just created the thread; its messages are already shown
      return;
    }
    abortRef.current?.abort();
    setError(null);
    setActiveSources(null);
    if (threadId == null) {
      setMessages([]);
      return;
    }
    get<ThreadDetail>(`/threads/${threadId}`)
      .then((t) => setMessages(t.messages.map((m) => ({
        id: m.id, role: m.role, content: m.content, outcome: m.outcome ?? undefined, mode: m.mode ?? undefined,
        citations: m.citations ?? [], scope: m.scope, showPassages: false,
        notice: m.outcome === "fallback" ? m.content : null,
        sources: (m.citations ?? []).map((c) => ({ n: c.n, cited: true, kind: null, post_title: c.post_title,
          topic: null, file: c.file, location: c.location, week: c.week, date: null, url: c.url, snippet: "",
          score: 0, ocr: false })),
      }))))
      .catch(setError);
  }, [threadId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end", behavior: "smooth" });
  }, [messages]);

  useEffect(() => () => abortRef.current?.abort(), []);

  async function send(text: string, opts: { reveal?: boolean } = {}) {
    const question = text.trim();
    if (!question || busy) return;
    const turnMode = opts.reveal ? "direct" : mode;
    setInput("");
    setError(null);
    setBusy(true);
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setMessages((m) => [...m, { role: "user", content: question, mode: turnMode },
                        { role: "assistant", content: "", pending: true, mode: turnMode }]);
    const update = (fn: (m: ChatMessage) => ChatMessage) =>
      setMessages((all) => all.map((m, i) => (i === all.length - 1 ? fn(m) : m)));
    let newThread: number | null = null;
    try {
      await streamChat(courseId, { message: question, thread_id: threadId, mode: turnMode, reveal: !!opts.reveal },
                       ctrl.signal, {
        onEvent(type, data) {
          if (type === "meta") {
            newThread = data.thread_id;
            update((m) => ({ ...m, scope: data.scope, scopeNotes: data.scope_notes, sources: data.sources }));
          } else if (type === "delta") {
            update((m) => ({ ...m, content: m.content + data.text }));
          } else if (type === "done") {
            update((m) => ({ ...m, id: data.message_id, pending: false, content: data.answer, outcome: data.outcome,
                             citations: data.citations, sources: data.sources, notice: data.notice,
                             showPassages: data.show_passages }));
          } else if (type === "error") {
            throw new ApiError({ title: "Error", detail: data.detail, status: 500 });
          }
        },
      });
      if (threadId == null && newThread != null) {
        createdHere.current = newThread;
        setParams({ thread: String(newThread) }, { replace: true });
      }
      threads.reload();
    } catch (err) {
      if ((err as Error).name === "AbortError") return;
      setError(err);
      setMessages((all) => all.filter((m) => !m.pending));
    } finally {
      setBusy(false);
      inputRef.current?.focus();
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    send(input);
  }

  function onKey(e: KeyboardEvent<HTMLTextAreaElement>) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send(input);
    }
  }

  async function exportThread() {
    if (threadId == null) return;
    setError(null);
    try {
      await download("/exports", { kind: "thread", ref: threadId }, "conversation.pdf");
    } catch (err) {
      setError(err);
    }
  }

  async function removeThread(id: number) {
    await del(`/threads/${id}`);
    if (id === threadId) setParams({});
    threads.reload();
  }

  if (courseError) return <><TopBar /><main className="page"><ErrorNote error={courseError} /></main></>;
  if (!course) return <><TopBar /><main className="page"><Spinner /></main></>;
  const notReady = course.n_chunks === 0;

  return (
    <Workspace>
      <div className={`chat-shell ${activeSources ? "with-sources" : ""}`}>
        <aside className={`threads ${showThreads ? "open" : ""}`} aria-label="Conversations">
          <Link to={`/courses/${courseId}`} className="btn primary block" onClick={() => setShowThreads(false)}>
            <Icon name="plus" size={16} />New conversation
          </Link>
          <p className="threads-label">Past conversations</p>
          <ul>
            {threads.data?.map((t) => (
              <li key={t.id} className={t.id === threadId ? "active" : ""}>
                <Link to={`/courses/${courseId}?thread=${t.id}`} onClick={() => setShowThreads(false)}>
                  <span className="t-title">{t.title}</span>
                  <span className="t-time">{relativeTime(t.updated_at ?? t.created_at)}</span>
                </Link>
                <button className="icon-btn" aria-label={`Delete conversation: ${t.title}`}
                        onClick={() => removeThread(t.id)}><Icon name="close" size={16} /></button>
              </li>
            ))}
            {threads.data?.length === 0 && <li className="threads-empty">No conversations yet.</li>}
          </ul>
        </aside>
        {showThreads && <button className="scrim" aria-label="Close conversations" onClick={() => setShowThreads(false)} />}

        <section className="conversation" aria-label="Conversation">
          <CourseHead course={course} active="ask"
                      sub="Answers come only from this class's material on Google Classroom."
                      drawer={{ label: "Conversations", onToggle: () => setShowThreads((s) => !s) }}>
            {threadId != null && messages.length > 0 && (
              <button className="btn small" onClick={exportThread} disabled={busy} aria-label="Download PDF">
                <Icon name="download" size={16} /><span className="hide-sm">Download PDF</span>
              </button>
            )}
          </CourseHead>

          <div className="messages" aria-live="polite">
            {messages.length === 0 && (
              <div className="welcome">
                <Roo pose="found" size={92} className="welcome-roo" />
                <h2>What would you like to understand?</h2>
                <p>
                  Ask about a concept, an assignment, or a week ("what did we cover last week?"). Every answer
                  cites the slide, page or post it came from.
                </p>
                {notReady ? (
                  <div className="note roo-note"><Roo pose="looking" size={48} />
                    <p>This class's material is still being read. Try again in a minute.</p></div>
                ) : (
                  <div className="suggestions">
                    {SUGGESTIONS.map((s) => (
                      <button key={s} className="chip" onClick={() => send(s)}>{s}</button>
                    ))}
                  </div>
                )}
              </div>
            )}
            {messages.map((m, i) =>
              m.role === "user" ? (
                <div key={i} className="msg user"><div className="bubble">{m.content}</div></div>
              ) : (
                <AssistantMessage key={i} m={m}
                  activeCite={activeSources && activeSources.sources === m.sources ? activeSources.focus : null}
                  onReveal={i === messages.length - 1 && !busy && m.mode === "scaffolded" && m.outcome === "answered"
                    ? () => send(REVEAL_TEXT, { reveal: true }) : undefined}
                  onCite={(n) => setActiveSources({ sources: m.sources ?? [], focus: n })}
                  onShowSources={() => setActiveSources({ sources: m.sources ?? [], focus: null })} />
              ),
            )}
            <ErrorNote error={error} />
            <div ref={endRef} />
          </div>

          <div className="mode-bar">
            <div className="mode-toggle" role="radiogroup" aria-label="How should PocketProf answer?">
              <button role="radio" aria-checked={mode === "direct"} className={mode === "direct" ? "on" : ""}
                      onClick={() => setMode("direct")}>Direct answer</button>
              <button role="radio" aria-checked={mode === "scaffolded"} className={mode === "scaffolded" ? "on" : ""}
                      onClick={() => setMode("scaffolded")} title="Hints first, so you work it out yourself">
                Step by step
              </button>
            </div>
            <span className="fine">{mode === "scaffolded" ? "Hints first; the full answer is one click away."
              : "Full answers, with a source for every point."}</span>
          </div>
          <form className="composer" onSubmit={onSubmit}>
            <textarea ref={inputRef} value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={onKey}
                      rows={1} maxLength={2000} placeholder={`Ask about ${course.code}...`} aria-label="Your question"
                      disabled={notReady} />
            {busy ? (
              <button type="button" className="btn" onClick={() => abortRef.current?.abort()}>Stop</button>
            ) : (
              <button className="btn primary" disabled={!input.trim() || notReady}>Ask</button>
            )}
          </form>
        </section>

        {activeSources && (
          <SourcesPanel sources={activeSources.sources} focus={activeSources.focus} onClose={() => setActiveSources(null)} />
        )}
      </div>
    </Workspace>
  );
}

function AssistantMessage({ m, activeCite, onCite, onShowSources, onReveal }: {
  m: ChatMessage; activeCite: number | null; onCite: (n: number) => void; onShowSources: () => void;
  onReveal?: () => void;
}) {
  const citable = useMemo(() => new Set((m.sources ?? []).map((s) => s.n)), [m.sources]);
  const cited = (m.sources ?? []).filter((s) => s.cited);
  const stepByStep = m.mode === "scaffolded" && m.outcome === "answered";
  return (
    <article className={`msg bot outcome-${m.outcome ?? "pending"}`}>
      {(m.scope || stepByStep) && (
        <div className="msg-tags">
          {m.scope && (
            <span className="scope-chip" title={(m.scope.notes ?? []).join(" ")}>
              Searching only <strong>{m.scope.label}</strong>
              {m.scope.notes?.length ? <span className="scope-note"> · {m.scope.notes[0]}</span> : null}
            </span>
          )}
          {stepByStep && <span className="mode-label">Step by step</span>}
        </div>
      )}
      {m.pending && !m.content && <div className="typing" aria-label="PocketProf is answering"><i /><i /><i /></div>}
      {m.outcome === "refused" && (
        <div className="refusal-roo">
          <Roo pose="empty" size={52} />
          <p className="refusal-label">Not in the class material</p>
        </div>
      )}
      {m.content && <Markdown text={m.content} onCite={onCite} citable={citable} active={activeCite} />}
      {onReveal && (
        <button className="btn small reveal" onClick={onReveal}>Show me the full answer</button>
      )}
      {m.notice && m.outcome === "fallback" && <p className="notice">{m.notice}</p>}
      {m.showPassages && m.sources?.length ? (
        <details className="passages">
          <summary>Show the closest passages ({m.sources.length})</summary>
          {m.sources.slice(0, 3).map((s) => (
            <blockquote key={s.n}>
              <p>{s.snippet}</p>
              <footer>{s.file}{s.location ? `, ${s.location}` : ""}{s.week ? ` · Week ${s.week}` : ""}</footer>
            </blockquote>
          ))}
        </details>
      ) : null}
      {cited.length > 0 && (
        <footer className="cited">
          <span className="cited-label">Sources</span>
          {cited.map((s) => (
            <button key={s.n} className="cited-item" onClick={() => onCite(s.n)}>
              <span className={`cite static ${activeCite === s.n ? "on" : ""}`}>S{s.n}</span>
              {s.file}{s.location ? `, ${s.location}` : ""}
            </button>
          ))}
          {(m.sources?.length ?? 0) > cited.length && (
            <button className="linklike small" onClick={onShowSources}>all retrieved passages</button>
          )}
        </footer>
      )}
    </article>
  );
}

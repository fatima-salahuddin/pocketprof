import { useEffect, useRef, useState, type FormEvent } from "react";
import { Icon } from "../components/icons";
import { Empty, ErrorNote, Spinner, useLoad } from "../components/ui";
import { ApiError, del, downloadGet, get, patch, post, put } from "../lib/api";
import { shortDate } from "../lib/format";
import type { AssessmentSummary, CLO, CQIReport } from "../lib/types";

/** M6 (FR-12, FR-13, FR-20; UC-11, UC-12): CLOs, assessment upload, and the CQI report of each assessment.
 * Every figure comes from the server's statistics layer; the narrative is checked against those figures;
 * the corrective action is the teacher's own words (AI-G8). */
export default function TeacherCQI({ courseId, courseCode }: { courseId: number; courseCode: string }) {
  const clos = useLoad(() => get<CLO[]>(`/courses/${courseId}/clos`), [courseId]);
  const list = useLoad(() => get<AssessmentSummary[]>(`/courses/${courseId}/assessments`), [courseId]);
  const [open, setOpen] = useState<number | null>(null);

  useEffect(() => {
    if (open === null && list.data?.length) setOpen(list.data[0].id);
  }, [list.data, open]);

  return (
    <section className="cqi">
      <div className="card privacy-note">
        <strong>Every number in a CQI report is computed from your sheet.</strong> The model only describes the
        figures, and its text is checked number by number before it is shown. Student IDs are replaced by
        pseudonyms on upload, and you write the corrective action yourself.
      </div>

      <CLOEditor clos={clos.data} error={clos.error} onSaved={clos.reload} courseId={courseId} />
      <Upload courseId={courseId} courseCode={courseCode} hasClos={!!clos.data?.length}
              onDone={(id) => { list.reload(); setOpen(id); }} />

      <h2 className="section-title">Reports</h2>
      <ErrorNote error={list.error} />
      {!list.data ? <Spinner /> : list.data.length === 0 ? (
        <Empty title="No assessments yet">Upload a quiz or exam sheet above to build its CQI report.</Empty>
      ) : (
        <div className="table-wrap">
          <table className="table">
            <thead><tr><th>Assessment</th><th>Date</th><th>Students</th><th>Mean</th><th>CLOs met</th>
              <th>Corrective action</th><th /></tr></thead>
            <tbody>{list.data.map((a) => (
              <tr key={a.id} className={open === a.id ? "selected" : ""}>
                <td>{a.title}<div className="muted small">{a.source_filename}</div></td>
                <td>{a.held_on ? shortDate(a.held_on) : "–"}</td>
                <td>{a.students}</td>
                <td>{a.mean_pct != null ? `${a.mean_pct}%` : "–"}</td>
                <td>{a.clos_total ? `${a.clos_met} of ${a.clos_total}` : "–"}</td>
                <td>{a.has_corrective_action ? <span className="pill pill-done">Written</span>
                  : <span className="pill pill-new">To write</span>}</td>
                <td><button className="btn small" onClick={() => setOpen(a.id)} aria-pressed={open === a.id}>
                  {open === a.id ? "Open" : "View report"}</button></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      )}
      {open !== null && <Report key={open} id={open} onChanged={list.reload}
                                onDeleted={() => { setOpen(null); list.reload(); }} />}
    </section>
  );
}

function CLOEditor({ courseId, clos, error, onSaved }: { courseId: number; clos: CLO[] | null; error: unknown; onSaved: () => void }) {
  const [rows, setRows] = useState<{ code: string; description: string }[] | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);
  const [saved, setSaved] = useState(false);
  useEffect(() => {
    if (clos) setRows(clos.length ? clos.map(({ code, description }) => ({ code, description })) : [{ code: "CLO-1", description: "" }]);
  }, [clos]);

  async function save(e: FormEvent) {
    e.preventDefault();
    if (!rows) return;
    setBusy(true); setErr(null); setSaved(false);
    try {
      await put(`/courses/${courseId}/clos`, { clos: rows.filter((r) => r.code.trim() || r.description.trim()) });
      setSaved(true);
      onSaved();
    } catch (x) {
      setErr(x);
    } finally {
      setBusy(false);
    }
  }
  const set = (i: number, k: "code" | "description", v: string) => {
    setSaved(false);
    setRows((rs) => rs!.map((r, j) => (j === i ? { ...r, [k]: v } : r)));
  };

  return (
    <form className="card clo-card" onSubmit={save}>
      <h2>Course learning outcomes</h2>
      <p className="sub">Every question in an uploaded sheet maps to one of these. A CLO used by an assessment cannot be removed.</p>
      <ErrorNote error={error ?? err} />
      {!rows ? <Spinner /> : (
        <div className="clo-rows">
          {rows.map((r, i) => (
            <div className="clo-row" key={i}>
              <input aria-label={`CLO ${i + 1} code`} value={r.code} onChange={(e) => set(i, "code", e.target.value)}
                     placeholder="CLO-1" maxLength={16} />
              <input aria-label={`CLO ${i + 1} description`} value={r.description} className="grow"
                     onChange={(e) => set(i, "description", e.target.value)} placeholder="What students should be able to do" />
              <button type="button" className="icon-btn" aria-label={`Remove CLO ${i + 1}`}
                      onClick={() => setRows((rs) => rs!.filter((_, j) => j !== i))}><Icon name="close" size={16} /></button>
            </div>
          ))}
        </div>
      )}
      <div className="row">
        <button type="button" className="btn ghost small" disabled={!rows || rows.length >= 30}
                onClick={() => setRows((rs) => [...(rs ?? []), { code: `CLO-${(rs?.length ?? 0) + 1}`, description: "" }])}>
          <Icon name="plus" size={16} />Add a CLO</button>
        <button className="btn primary small" disabled={busy || !rows}>{busy ? "Saving..." : saved ? "Saved" : "Save CLOs"}</button>
      </div>
    </form>
  );
}

function Upload({ courseId, courseCode, hasClos, onDone }: { courseId: number; courseCode: string; hasClos: boolean; onDone: (id: number) => void }) {
  const results = useRef<HTMLInputElement>(null);
  const qmap = useRef<HTMLInputElement>(null);
  const [title, setTitle] = useState("");
  const [heldOn, setHeldOn] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<unknown>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const f = results.current?.files?.[0];
    if (!f) return;
    const fd = new FormData();
    fd.append("title", title);
    if (heldOn) fd.append("held_on", heldOn);
    fd.append("results", f);
    const m = qmap.current?.files?.[0];
    if (m) fd.append("question_map", m);
    setBusy(true); setErr(null);
    try {
      const r = await post<AssessmentSummary>(`/courses/${courseId}/assessments`, fd);
      if (results.current) results.current.value = "";
      if (qmap.current) qmap.current.value = "";
      setTitle(""); setHeldOn("");
      onDone(r.id);
    } catch (x) {
      setErr(x);
    } finally {
      setBusy(false);
    }
  }
  const rowErrors = err instanceof ApiError ? err.problem.errors ?? [] : [];

  return (
    <form className="card form cqi-upload" onSubmit={submit}>
      <h2>Upload assessment results</h2>
      <p className="sub">One row per student per question (student_id, question_no, obtained) or one column per question
        (student_id, Q1, Q2, ...). The question map gives each question's max_marks, topic and clo_code: put it on a second
        sheet named "map" or upload it separately.</p>
      <div className="two-col">
        <label>Assessment<input value={title} onChange={(e) => setTitle(e.target.value)} required minLength={2}
                                maxLength={200} placeholder="e.g. Quiz 2" /></label>
        <label>Held on<input type="date" value={heldOn} onChange={(e) => setHeldOn(e.target.value)} /></label>
        <label>Results (CSV or XLSX)<input ref={results} type="file" accept=".csv,.xlsx" required /></label>
        <label>Question map (optional if the workbook has a "map" sheet)<input ref={qmap} type="file" accept=".csv,.xlsx" /></label>
      </div>
      {err != null && (
        <div className="note error" role="alert">
          <p><strong>{err instanceof ApiError ? err.problem.detail : "Upload failed."}</strong></p>
          {rowErrors.length > 0 && (
            <ul className="row-errors">{rowErrors.map((x, i) => (
              <li key={i}>{x.row ? `Row ${x.row}${x.sheet ? ` (${x.sheet})` : ""}: ` : ""}{x.message}</li>
            ))}</ul>
          )}
        </div>
      )}
      <div className="row">
        <button className="btn primary" disabled={busy || !hasClos}>
          <Icon name="upload" size={16} />{busy ? "Computing and writing the report..." : "Upload and build report"}</button>
        <button type="button" className="btn ghost small"
                onClick={() => downloadGet(`/courses/${courseId}/assessments/template`, `${courseCode}-results-template.csv`)}>
          <Icon name="download" size={16} />Results template</button>
        <button type="button" className="btn ghost small"
                onClick={() => downloadGet(`/courses/${courseId}/assessments/template?part=map`, `${courseCode}-question-map-template.csv`)}>
          <Icon name="download" size={16} />Question map template</button>
      </div>
      {!hasClos && <p className="fine">Save the course's CLOs first.</p>}
    </form>
  );
}

function Report({ id, onChanged, onDeleted }: { id: number; onChanged: () => void; onDeleted: () => void }) {
  const rep = useLoad(() => get<CQIReport>(`/assessments/${id}/report`), [id]);
  const [action, setAction] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<unknown>(null);
  const [saved, setSaved] = useState(false);
  useEffect(() => { if (rep.data) setAction(rep.data.corrective_action ?? ""); }, [rep.data]);

  async function run(what: string, fn: () => Promise<unknown>) {
    setBusy(what); setErr(null);
    try { await fn(); } catch (x) { setErr(x); } finally { setBusy(null); }
  }
  if (rep.error) return <ErrorNote error={rep.error} />;
  const r = rep.data;
  if (!r) return <Spinner />;
  const f = r.figures;
  const sig = f.cohort_signal;

  return (
    <article className="card cqi-report" aria-label={`CQI report: ${r.assessment.title}`}>
      <div className="cqi-head">
        <div>
          <h2>CQI report: {r.assessment.title}</h2>
          <p className="sub">{r.assessment.held_on ? `${shortDate(r.assessment.held_on)}, ` : ""}{f.students} students,
            {" "}{f.questions} questions, {f.max_total} marks</p>
        </div>
        <div className="row">
          <button className="btn small" disabled={!!busy}
                  onClick={() => run("pdf", () => downloadGet(`/assessments/${id}/report?format=pdf`, "CQI-report.pdf"))}>
            <Icon name="download" size={16} />Download PDF</button>
          <button className="btn ghost small danger-text" disabled={!!busy}
                  onClick={() => confirm(`Delete "${r.assessment.title}" and its report?`) &&
                    run("delete", async () => { await del(`/assessments/${id}`); onDeleted(); })}>Delete</button>
        </div>
      </div>
      <ErrorNote error={err} />

      <div className="stat-row">
        <div className="stat"><span className="stat-val">{f.mean_pct}%</span><span className="stat-label">mean score</span></div>
        <div className="stat"><span className="stat-val">{f.median_pct}%</span><span className="stat-label">median</span></div>
        <div className="stat"><span className="stat-val">{f.min_pct}% to {f.max_pct}%</span><span className="stat-label">range</span></div>
        <div className="stat"><span className="stat-val">{f.clos_met} of {f.clos_total}</span><span className="stat-label">CLOs met the target</span></div>
      </div>

      <h3>CLO attainment</h3>
      <p className="fine">A student attains a CLO with at least {f.thresholds.student_pct}% of its marks. Target: {f.thresholds.cohort_target_pct}% of students.</p>
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>CLO</th><th>Questions</th><th>Mean score</th><th>Students attaining</th><th>Result</th></tr></thead>
          <tbody>{f.clos.map((c) => (
            <tr key={c.clo}>
              <td><strong>{c.clo}</strong><div className="muted small">{c.description}</div></td>
              <td>{c.questions.map((q) => `Q${q}`).join(", ")}</td>
              <td>{c.mean_pct}%</td>
              <td>
                <div className="attain" role="img" aria-label={`${c.attained_pct} percent attained, target ${c.target_pct} percent`}>
                  <i style={{ width: `${Math.min(100, c.attained_pct)}%` }} className={c.met ? "met" : "unmet"} />
                  <b style={{ left: `${c.target_pct}%` }} />
                </div>
                <span className="small">{c.attained_pct}% ({c.students_attained} of {f.students})</span>
              </td>
              <td>{c.met ? <span className="pill pill-proof">Met</span> : <span className="pill pill-error">Not met</span>}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>

      <h3>Topics, weakest first</h3>
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>Topic</th><th>Questions</th><th>Mean score</th><th>At or above {f.thresholds.student_pct}%</th></tr></thead>
          <tbody>{f.topics.map((t) => (
            <tr key={t.topic}><td>{t.topic}</td><td>{t.questions.map((q) => `Q${q}`).join(", ")}</td>
              <td>{t.mean_pct}%</td><td>{t.attained_pct}%</td></tr>
          ))}</tbody>
        </table>
      </div>

      <h3>Question analysis</h3>
      <p className="fine">Difficulty is the mean share of marks obtained, so lower is harder. Discrimination compares the top
        and bottom 27% of students ({f.group_size_27} each); below 0.2 means the question did not separate them well.</p>
      <div className="table-wrap">
        <table className="table">
          <thead><tr><th>Q</th><th>Topic</th><th>CLO</th><th>Mean / max</th><th>Difficulty</th><th>Discrimination</th></tr></thead>
          <tbody>{f.per_question.map((q) => (
            <tr key={q.question}>
              <td>{q.question}</td><td>{q.topic}</td><td>{q.clo}</td><td>{q.mean_marks} / {q.max_marks}</td>
              <td>{q.difficulty.toFixed(2)} <span className={`pill ${q.difficulty_label === "moderate" ? "" : "pill-new"}`}>{q.difficulty_label}</span></td>
              <td>{q.discrimination.toFixed(2)} <span className={`pill ${q.discrimination_label === "poor" ? "pill-error" : ""}`}>{q.discrimination_label}</span></td>
            </tr>
          ))}</tbody>
        </table>
      </div>

      <h3>Formative evidence during the course</h3>
      {sig.asked.length === 0 && sig.practised.length === 0 ? (
        <p className="fine">Not enough students have used PocketProf yet: each topic needs at least {sig.min_cohort} students
          before it is shown.</p>
      ) : (
        <div className="two-col">
          {sig.asked.length > 0 && (
            <div className="table-wrap"><table className="table">
              <thead><tr><th>Asked about</th><th>Questions</th><th>Not in material</th></tr></thead>
              <tbody>{sig.asked.map((x) => <tr key={x.topic}><td>{x.topic}</td><td>{x.questions}</td><td>{x.not_in_material_pct}%</td></tr>)}</tbody>
            </table></div>
          )}
          {sig.practised.length > 0 && (
            <div className="table-wrap"><table className="table">
              <thead><tr><th>Practised</th><th>Attempts</th><th>Accuracy</th></tr></thead>
              <tbody>{sig.practised.map((x) => <tr key={x.topic}><td>{x.topic}</td><td>{x.attempts}</td><td>{x.accuracy_pct}%</td></tr>)}</tbody>
            </table></div>
          )}
        </div>
      )}

      <h3>Narrative</h3>
      {r.narrative ? (
        <div className="cqi-narrative">
          {r.narrative.split("\n").filter((p) => p.trim()).map((p, i) => <p key={i}>{p}</p>)}
          <p className="fine">Written by the model from the figures above; every number in it was checked against them.</p>
        </div>
      ) : (
        <p className="note">{r.guard_detail ?? "No narrative yet."}</p>
      )}
      <button className="btn ghost small" disabled={!!busy}
              onClick={() => run("narrate", async () => { await post(`/assessments/${id}/report/narrate`); rep.reload(); onChanged(); })}>
        {busy === "narrate" ? "Writing..." : r.narrative ? "Write the narrative again" : "Try writing the narrative"}</button>

      <h3>Corrective action</h3>
      <p className="fine">Your plan for the next offering or the rest of this one. PocketProf never writes this part.</p>
      <textarea value={action} rows={5} maxLength={6000} aria-label="Corrective action"
                onChange={(e) => { setAction(e.target.value); setSaved(false); }}
                placeholder="e.g. Add a tutorial on hashing before Quiz 3 and rewrite Q4, which did not discriminate." />
      <div className="row">
        <button className="btn primary small" disabled={!!busy}
                onClick={() => run("save", async () => {
                  await patch(`/assessments/${id}/report`, { corrective_action: action });
                  setSaved(true); onChanged();
                })}>{busy === "save" ? "Saving..." : saved ? "Saved" : "Save corrective action"}</button>
      </div>
    </article>
  );
}

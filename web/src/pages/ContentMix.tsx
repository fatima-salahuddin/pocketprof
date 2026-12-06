import { useParams } from "react-router-dom";
import { CourseHead, Empty, ErrorNote, Spinner, TopBar, Workspace, useLoad } from "../components/ui";
import { get } from "../lib/api";
import { plural } from "../lib/format";
import type { ContentMix as Mix, Course } from "../lib/types";

function Split({ theory, code, label }: { theory: number; code: number; label: string }) {
  return (
    <div className="mix-bar" role="img" aria-label={`${label}: ${theory} percent theory, ${code} percent code`}>
      <i className="mix-theory" style={{ width: `${theory}%` }} />
      <i className="mix-code" style={{ width: `${code}%` }} />
    </div>
  );
}

/** How much of the class's material is theory and how much is code, overall, per week and per file.
 * Computed by the server from the indexed material, line by line; no model is involved. */
export default function ContentMix() {
  const courseId = Number(useParams().courseId);
  const { data: course, error: courseError } = useLoad(() => get<Course>(`/courses/${courseId}`), [courseId]);
  const mix = useLoad(() => get<Mix>(`/courses/${courseId}/content-mix`), [courseId]);
  if (courseError) return <><TopBar /><main className="page"><ErrorNote error={courseError} /></main></>;
  if (!course) return <><TopBar /><main className="page"><Spinner /></main></>;
  const m = mix.data;

  return (
    <Workspace>
      <div className="chat-shell no-threads">
        <section className="conversation" aria-label="Content mix">
          <CourseHead course={course} active="mix" sub="How much of this class's material is theory and how much is code." />
          <div className="messages mix-body">
            <ErrorNote error={mix.error} />
            {!m ? <Spinner /> : m.words === 0 ? (
              <Empty title="Nothing to measure yet">This class's material is still being read, or none has been posted.</Empty>
            ) : (
              <>
                <div className="card mix-summary">
                  <div className="mix-figures">
                    <div><span className="stat-val">{m.theory_pct}%</span><span className="stat-label"><i className="key mix-theory" />theory</span></div>
                    <div><span className="stat-val">{m.code_pct}%</span><span className="stat-label"><i className="key mix-code" />code</span></div>
                  </div>
                  <Split theory={m.theory_pct} code={m.code_pct} label={course.code} />
                  <p>Overall, {course.code} is <strong>{m.label}</strong>: {m.theory_words.toLocaleString()} words of explanation
                    and {m.code_words.toLocaleString()} words of code across {plural(m.files.length, "file")}.</p>
                  <p className="fine">How this is worked out: every line of the material is checked. Lines that read like a program
                    or a query (SQL, Python, Java, C and similar) count as code; definitions, explanations, examples in words and
                    maths notation count as theory. Announcements are not included.</p>
                </div>

                <h2 className="section-title">By week</h2>
                <div className="table-wrap">
                  <table className="table mix-table">
                    <thead><tr><th>Week</th><th>Theory</th><th>Code</th><th className="mix-col">Split</th></tr></thead>
                    <tbody>{m.weeks.map((w) => (
                      <tr key={w.week ?? "none"}>
                        <td>{w.week ? `Week ${w.week}` : "No week"}</td><td>{w.theory_pct}%</td><td>{w.code_pct}%</td>
                        <td className="mix-col"><Split theory={w.theory_pct} code={w.code_pct} label={w.week ? `Week ${w.week}` : "No week"} /></td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>

                <h2 className="section-title">By file</h2>
                <div className="table-wrap">
                  <table className="table mix-table">
                    <thead><tr><th>File</th><th>Week</th><th>Theory</th><th>Code</th><th className="mix-col">Split</th></tr></thead>
                    <tbody>{m.files.map((f, i) => (
                      <tr key={i}>
                        <td>{f.title}</td><td>{f.week ?? "–"}</td><td>{f.theory_pct}%</td><td>{f.code_pct}%</td>
                        <td className="mix-col"><Split theory={f.theory_pct} code={f.code_pct} label={f.title} /></td>
                      </tr>
                    ))}</tbody>
                  </table>
                </div>

                {m.code_examples.length > 0 && (
                  <>
                    <h2 className="section-title">Examples of lines counted as code</h2>
                    <pre className="mix-examples">{m.code_examples.join("\n")}</pre>
                  </>
                )}
              </>
            )}
          </div>
        </section>
      </div>
    </Workspace>
  );
}

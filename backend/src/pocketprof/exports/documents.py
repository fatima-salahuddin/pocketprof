"""Export builders (M3, FR-9): each turns one stored object into a pdf.Document.

    thread  a conversation: one block per message, every assistant message's citations merged into one
            numbered Sources list for the whole document (markers rewritten to match)
    notes   a saved set of notes: title, scope line, sections, Sources
    paper   a practice paper (M4): released items, then an answer key with sources

A new kind is one more builder registered in KINDS; the route does not change.
"""
from __future__ import annotations

import html
import re
from collections.abc import Callable
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import Conversation, Course, Note
from .pdf import Document, markdown_to_html

_TAG = re.compile(r"\[S(\d+)\]")


def _date(d: datetime | None) -> str:
    return d.strftime("%d %b %Y").lstrip("0") if d else ""


def slug(*parts: str) -> str:
    text = "-".join(p for p in parts if p)
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-")[:80] or "pocketprof"


class SourceBook:
    """One numbered Sources list shared by several blocks of text. Each block's local [Sk] markers are
    rewritten to the global number of the chunk they cite, so the same chunk always has the same number."""

    def __init__(self) -> None:
        self.sources: list[dict] = []
        self._by_key: dict[str, int] = {}

    def add(self, record: dict) -> int:
        key = record.get("chunk_id") or f"{record.get('file')}|{record.get('location')}"
        if key not in self._by_key:
            n = len(self.sources) + 1
            self._by_key[key] = n
            self.sources.append({**record, "n": n})
        return self._by_key[key]

    def rewrite(self, text: str, local: list[dict]) -> str:
        mapping = {int(c["n"]): self.add(c) for c in local}
        return _TAG.sub(lambda m: f"[S{mapping[int(m.group(1))]}]" if int(m.group(1)) in mapping else "", text)


def thread_document(db: Session, conv: Conversation) -> Document:
    course = db.get(Course, conv.course_id)
    book = SourceBook()
    blocks = []
    for m in conv.messages:
        if m.role == "user":
            blocks.append(f"<p class='who'>You</p><p>{html.escape(m.content)}</p>")
            continue
        blocks.append("<p class='who'>PocketProf</p>")
        if m.outcome == "answered":
            blocks.append(markdown_to_html(book.rewrite(m.content, m.citations or [])))
        elif m.outcome == "refused":
            blocks.append(f"<p class='notice'>Not in the class material. {html.escape(m.content)}</p>")
        elif m.outcome == "fallback":  # the passages shown on screen are not exported; the notice is
            blocks.append(f"<p class='notice'>{html.escape(m.content)}</p>")
        else:
            blocks.append(markdown_to_html(_TAG.sub("", m.content)))
    code = course.code if course else ""
    return Document(title=conv.title, subtitle=f"{code} · conversation · exported {_date(datetime.now())}",
                    body_html="".join(blocks), sources=book.sources, filename=f"{slug(code, 'conversation')}.pdf")


def notes_document(db: Session, note: Note) -> Document:
    course = db.get(Course, note.course_id)
    code = course.code if course else ""
    files = len({s.get("file") for s in note.sources})
    sub = f"{code} · {note.scope_label} · generated {_date(note.created_at)}"
    if note.outcome == "generated":
        sub += f" from {files} file{'s' if files != 1 else ''}"
        body = "".join((f"<h2>{html.escape(s['heading'])}</h2>" if s.get("heading") else "")
                       + markdown_to_html(s["body"]) for s in note.sections)
        if note.truncated:
            body += ("<p class='notice'>This selection holds more material than one set of notes can cover; "
                     "every file is represented, but some later passages were left out.</p>")
        sources = note.sources
    else:
        body = f"<p class='notice'>{html.escape(note.notice or '')}</p>"
        if note.outcome == "fallback" and note.sources:
            body += "<h2>Material for this selection</h2><ul>" + "".join(
                f"<li>{html.escape(s.get('file') or '')}{', ' + html.escape(s['location']) if s.get('location') else ''}"
                f"</li>" for s in note.sources) + "</ul>"
        sources = []
    return Document(title=note.title, subtitle=sub, body_html=body, sources=sources,
                    filename=f"{slug(code, note.scope_label, 'notes')}.pdf")


def paper_document(db: Session, course: Course, principal, *, topic: str | None = None) -> Document:
    """A practice paper (FR-9, FR-10): released items for students; staff also get approved items not yet
    released. Questions first, then an answer key whose [n] markers point at the Sources list."""
    from ..core.errors import bad_request
    from ..db.models import PracticeItem
    from ..practice.lifecycle import refresh
    refresh(db, course)
    states = ("released",) if principal.role == "student" else ("validated", "released")
    q = select(PracticeItem).where(PracticeItem.course_id == course.id, PracticeItem.status.in_(states))
    if topic:
        q = q.where(PracticeItem.topic == topic)
    items = list(db.scalars(q.order_by(PracticeItem.week, PracticeItem.topic, PracticeItem.id)))
    if not items:
        raise bad_request("There are no approved practice questions" + (f" for {topic}" if topic else "") + " yet.")
    book = SourceBook()
    questions, key = [], []
    for i, it in enumerate(items, start=1):
        n = book.add(it.source or {})
        block = f"<p><b>{i}.</b> {html.escape(it.question)}</p>"
        if it.kind == "mcq" and it.options:
            block += "<ol type='A'>" + "".join(f"<li>{html.escape(o)}</li>" for o in it.options) + "</ol>"
        elif it.kind == "tf":
            block += "<p class='sub'>True or false?</p>"
        else:
            block += "<p class='sub'>Answer in one to three sentences.</p><p>&nbsp;</p>"
        questions.append(block)
        answer = (f"{it.answer}. {html.escape(it.options['ABCD'.index(it.answer)])}" if it.kind == "mcq" and it.options
                  else html.escape(it.answer.capitalize() if it.kind == "tf" else it.answer))
        why = f" {html.escape(it.explanation)}" if it.explanation else ""
        key.append(f"<li><b>{answer}</b>{why} <sup>[{n}]</sup></li>")
    body = ("<h2>Questions</h2>" + "".join(questions) + "<h2>Answer key</h2><ol>" + "".join(key) + "</ol>")
    scope = topic or "all delivered topics"
    return Document(title=f"{course.code} practice paper", subtitle=f"{course.title} · {scope} · {len(items)} questions",
                    body_html=body, sources=book.sources, filename=f"{slug(course.code, topic or '', 'practice-paper')}.pdf")


def cqi_document(db: Session, assessment, report) -> Document:
    """A CQI report (FR-13): computed figures first, then the guarded narrative, then the teacher's
    corrective action. Every number in the tables comes from report.figures."""
    course = db.get(Course, assessment.course_id)
    f = report.figures
    e = html.escape

    def table(head: list[str], rows: list[list]) -> str:
        th = "".join(f"<th>{e(h)}</th>" for h in head)
        tr = "".join("<tr>" + "".join(f"<td>{e(str(c))}</td>" for c in r) + "</tr>" for r in rows)
        return f"<table><tr>{th}</tr>{tr}</table>"

    held = assessment.held_on.strftime("%d %b %Y").lstrip("0") if assessment.held_on else "date not given"
    t = f["thresholds"]
    body = [f"<p class='sub'>{e(assessment.title)}, {held}. {f['students']} students, {f['questions']} questions, "
            f"{f['max_total']:g} marks in total.</p>",
            "<h2>1. Overall performance</h2>",
            f"<p>Mean score {f['mean_total']:g} of {f['max_total']:g} ({f['mean_pct']}%), median {f['median_pct']}%, "
            f"lowest {f['min_pct']}%, highest {f['max_pct']}%.</p>",
            table(["Score band", "Students"], [[d["band"] + "%", d["students"]] for d in f["distribution"]]),
            "<h2>2. CLO attainment</h2>",
            f"<p>A student attains a CLO with at least {t['student_pct']}% of its marks; the cohort target is "
            f"{t['cohort_target_pct']}% of students. {f['clos_met']} of {f['clos_total']} CLOs met the target.</p>",
            table(["CLO", "Description", "Questions", "Mean score", "Students attaining", "Target", "Result"],
                  [[c["clo"], c["description"], ", ".join(f"Q{q}" for q in c["questions"]), f"{c['mean_pct']}%",
                    f"{c['attained_pct']}% ({c['students_attained']})", f"{c['target_pct']}%",
                    "Met" if c["met"] else "Not met"] for c in f["clos"]]),
            "<h2>3. Topics</h2>",
            table(["Topic", "Questions", "Mean score", "Students at or above threshold"],
                  [[x["topic"], ", ".join(f"Q{q}" for q in x["questions"]), f"{x['mean_pct']}%",
                    f"{x['attained_pct']}%"] for x in f["topics"]]),
            "<h2>4. Question analysis</h2>",
            f"<p class='sub'>Difficulty is the mean share of marks obtained (lower is harder). Discrimination compares "
            f"the top and bottom 27% of students ({f['group_size_27']} each); below 0.2 is poor.</p>",
            table(["Q", "Topic", "CLO", "Max", "Mean", "Difficulty", "Discrimination"],
                  [[q["question"], q["topic"], q["clo"], f"{q['max_marks']:g}", f"{q['mean_marks']:g}",
                    f"{q['difficulty']:.2f} ({q['difficulty_label']})", f"{q['discrimination']:.2f} ({q['discrimination_label']})"]
                   for q in f["per_question"]])]
    sig = f.get("cohort_signal") or {}
    if sig.get("asked") or sig.get("practised"):
        body.append("<h2>5. Formative evidence during the course</h2>")
        body.append(f"<p class='sub'>From PocketProf usage, anonymous; topics with fewer than {sig['min_cohort']} "
                    f"students are left out.</p>")
        if sig.get("asked"):
            body.append(table(["Topic asked about", "Questions", "Students", "Not in material"],
                              [[x["topic"], x["questions"], x["students"], f"{x['not_in_material_pct']}%"] for x in sig["asked"]]))
        if sig.get("practised"):
            body.append(table(["Topic practised", "Attempts", "Students", "Accuracy"],
                              [[x["topic"], x["attempts"], x["students"], f"{x['accuracy_pct']}%"] for x in sig["practised"]]))
    body.append("<h2>Narrative</h2>")
    if report.narrative:
        body.append("".join(f"<p>{e(par)}</p>" for par in report.narrative.split("\n") if par.strip()))
        body.append("<p class='label'>Written by a language model from the figures above; every number in it was "
                    "checked against them.</p>")
    else:
        body.append(f"<p class='notice'>{e(report.guard_detail or 'No narrative.')}</p>")
    body.append("<h2>Corrective action</h2>")
    body.append("".join(f"<p>{e(par)}</p>" for par in (report.corrective_action or "").split("\n") if par.strip())
                or "<p class='notice'>Not written yet. The course teacher writes this section.</p>")
    return Document(title=f"{course.code} CQI report", subtitle=f"{course.title} · {assessment.title}",
                    body_html="".join(body), sources=[],
                    filename=f"{slug(course.code, assessment.title, 'CQI-report')}.pdf",
                    label=("Every figure was computed by PocketProf from the uploaded results. Only the narrative is "
                           "written by a language model, and its numbers were checked against the figures. The "
                           "corrective action is the teacher's own."))


Builder = Callable[..., Document]
KINDS: dict[str, Builder] = {"thread": thread_document, "notes": notes_document, "paper": paper_document}

"""CQI report: compute, then narrate, then check (FR-13, FR-20, SDS 4.6 and 8.3).

1. Every figure comes from stats.compute() and the cohort signal query below; it is stored as `figures`.
2. The model is given the figures as data and asked to describe them. It is never asked to calculate.
3. The numeric guard extracts every number from the narrative and checks it against the figure set. On a
   mismatch the narration is retried once with the offending numbers named; a second failure stores the
   report with figures only and a visible flag (UC-11 alternative flow 6a).
The corrective action is written by the teacher (AI-G8); nothing here generates it.
"""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime

import pandas as pd
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from ..arms import RunConfig, load_arm
from ..config import get_settings
from ..db.models import (
    CLO,
    Assessment,
    AssessmentQuestion,
    AssessmentResponse,
    Course,
    CQIReport,
    PracticeAttempt,
    QueryLog,
)
from ..generation.llm import ChatTurn, GenerationRefused, describe, get_client
from . import stats

PROMPT_VERSION = "cqi-v2"
NARRATIVE_MAX_TOKENS = 5000   # free reasoning models spend most of the budget thinking before they write

SYSTEM = """You write the narrative part of a Continuous Quality Improvement (CQI) report for a university course.
You are given FIGURES: statistics that were already computed from the assessment results. Describe them for an
accreditation reviewer in three short paragraphs of plain prose:
1. Overall performance on the assessment.
2. Course Learning Outcome (CLO) attainment against the target: which CLOs met it and which did not.
3. The weakest topics and the questions that were hardest or discriminated poorly; if FIGURES has a cohort
   signal, mention it briefly as formative evidence gathered during the course.
Rules:
- Use ONLY numbers that appear in FIGURES, written exactly as they appear there. Never calculate anything new:
  no differences, sums, averages, ratios or rounded values.
- Write every count as digits (32 students, not thirty-two) and every percentage with a % sign, e.g. 54.3%.
- Do not recommend a corrective action; the teacher writes that part.
- No headings, no bullet points, no markdown. Do not mention individual students."""

# numbers that are part of a name, not a measurement: CLO-2, Quiz 2, Question 3, Q4, week 5, S1
_IDENT = re.compile(r"\b(?:CLO|PLO|Q|Quiz|Question|Questions|Week|Weeks|Lecture|Assignment|Mid|Midterm|Section|S)"
                    r"\s*[-#]?\s*\d+(?:\s*(?:,|and|to|-)\s*\d+)*", re.I)
_NUM = re.compile(r"(?<![\w.])(\d+(?:,\d{3})*(?:\.\d+)?)\s*(%|percent)?")


def _walk_numbers(obj, out: set[float]) -> None:
    if isinstance(obj, bool):
        return
    if isinstance(obj, (int, float)):
        x = float(obj)
        out.update({stats.r1(x), stats.r1(round(x))})
        if 0 <= x <= 1:
            out.add(stats.r1(x * 100))
        return
    if isinstance(obj, dict):
        for v in obj.values():
            _walk_numbers(v, out)
    elif isinstance(obj, (list, tuple)):
        out.add(float(len(obj)))
        for v in obj:
            _walk_numbers(v, out)
    elif isinstance(obj, str):
        for m in re.finditer(r"\d+(?:\.\d+)?", obj):
            out.add(stats.r1(float(m.group(0))))


def allowed_numbers(figures: dict) -> set[float]:
    out: set[float] = {27.0, 100.0}          # the 27% groups behind discrimination; 100% as a scale word
    _walk_numbers(figures, out)
    return out


def unknown_numbers(text: str, figures: dict) -> list[str]:
    """Numbers in the narrative that are not in the figure set, after normalising to one decimal."""
    allowed = allowed_numbers(figures)
    cleaned = _IDENT.sub(" ", text)
    bad = []
    for m in _NUM.finditer(cleaned):
        raw = m.group(1)
        val = stats.r1(float(raw.replace(",", "")))
        if val not in allowed and raw not in bad:
            bad.append(raw + (m.group(2) or ""))
    return bad


def cohort_signal(db: Session, course: Course, min_cohort: int, until: datetime | None = None) -> dict:
    """FR-19, FR-20: what students asked and how they practised, per topic, as formative evidence. Topics
    with fewer distinct students than the minimum cohort are left out in the query itself (C-8)."""
    students = func.count(func.distinct(QueryLog.student_ref))
    q = (select(QueryLog.topic, func.count().label("questions"), students.label("students"),
                func.sum(case((QueryLog.outcome == "refused", 1), else_=0)).label("refused"))
         .where(QueryLog.course_id == course.id, QueryLog.outcome != "smalltalk")
         .group_by(QueryLog.topic).having(students >= min_cohort).order_by(func.count().desc()).limit(8))
    pstudents = func.count(func.distinct(PracticeAttempt.student_ref))
    pq = (select(PracticeAttempt.topic, func.count().label("attempts"), pstudents.label("students"),
                 func.sum(case((PracticeAttempt.correct.is_(True), 1), else_=0)).label("correct"))
          .where(PracticeAttempt.course_id == course.id)
          .group_by(PracticeAttempt.topic).having(pstudents >= min_cohort).order_by(func.count().desc()).limit(8))
    if until is not None:
        q, pq = q.where(QueryLog.ts <= until), pq.where(PracticeAttempt.ts <= until)
    asked = [{"topic": r.topic or "General", "questions": int(r.questions), "students": int(r.students),
              "not_in_material_pct": stats.r1(r.refused / r.questions * 100) if r.questions else 0.0}
             for r in db.execute(q).all()]
    practised = [{"topic": r.topic or "General", "attempts": int(r.attempts), "students": int(r.students),
                  "accuracy_pct": stats.r1(r.correct / r.attempts * 100) if r.attempts else 0.0}
                 for r in db.execute(pq).all()]
    return {"min_cohort": min_cohort, "asked": asked, "practised": practised}


def build_figures(db: Session, course: Course, assessment: Assessment, arm: RunConfig) -> dict:
    rows = db.execute(select(AssessmentResponse.student_ref, AssessmentResponse.question_no, AssessmentResponse.obtained)
                      .where(AssessmentResponse.assessment_id == assessment.id)).all()
    qrows = db.execute(select(AssessmentQuestion.question_no, AssessmentQuestion.max_marks, AssessmentQuestion.topic,
                              CLO.code).join(CLO, CLO.id == AssessmentQuestion.clo_id)
                       .where(AssessmentQuestion.assessment_id == assessment.id)).all()
    responses = pd.DataFrame(rows, columns=["student_ref", "question_no", "obtained"])
    questions = pd.DataFrame(qrows, columns=["question_no", "max_marks", "topic", "clo_code"])
    clos = dict(db.execute(select(CLO.code, CLO.description).where(CLO.course_id == course.id)).all())
    a = arm.analytics
    figures = stats.compute(responses, questions, clos, student_threshold=a.clo_student_threshold,
                            cohort_target=a.clo_cohort_target)
    until = datetime.combine(assessment.held_on, datetime.max.time()) if assessment.held_on else None
    figures["cohort_signal"] = cohort_signal(db, course, a.min_cohort, until)
    figures["assessment"] = {"title": assessment.title,
                             "held_on": assessment.held_on.isoformat() if assessment.held_on else None}
    return figures


def _prompt_figures(figures: dict) -> str:
    """The figures as the model sees them: everything except the bulky per-question list is kept, and
    questions are kept only where they need comment (hard, easy or poorly discriminating)."""
    slim = {k: v for k, v in figures.items() if k not in ("per_question",)}
    slim["questions_needing_attention"] = [q for q in figures["per_question"]
                                           if q["difficulty_label"] != "moderate" or q["discrimination_label"] == "poor"]
    return json.dumps(slim, ensure_ascii=False, indent=1)


def _generations(arm: RunConfig) -> list:
    """The arm's model first, then the configured fallbacks: a free model that answers with nothing (it spent
    its whole budget reasoning) is a reason to ask the next model, not to give up."""
    gens = [arm.generation]
    for m in (x.strip() for x in get_settings().gen_fallback_models.split(",")):
        if m:
            gens.append(arm.generation.model_copy(update={"model": m}))
    return gens


def narrate(report: CQIReport, arm: RunConfig) -> None:
    """Fill report.narrative, guarded. Never raises: a failed narration leaves the figures standing.
    At most two drafts are judged by the guard; an empty answer moves on to the next model instead."""
    report.config_hash, report.prompt_version = arm.config_hash, PROMPT_VERSION
    gens = [g for g in _generations(arm) if get_client(g) is not None]
    report.model = describe(arm.generation)
    if not gens:
        report.narrative, report.narrative_status = None, "no_model"
        report.guard_detail = "No language model is configured, so the report shows the figures only."
        return
    user = "FIGURES:\n" + _prompt_figures(report.figures)
    bad: list[str] = []
    drafts, g, error = 0, 0, None
    while drafts < 2 and g < len(gens):
        gen = gens[g]
        msg = user if not bad else (user + "\n\nYour previous draft used numbers that are not in FIGURES: "
                                    + ", ".join(bad) + ". Rewrite it using only numbers from FIGURES.")
        try:
            text = "".join(get_client(gen).stream(SYSTEM, [ChatTurn("user", msg)],
                                                  max_tokens=max(NARRATIVE_MAX_TOKENS, gen.max_tokens),
                                                  stop=threading.Event())).strip()
        except GenerationRefused:
            text = ""
        except Exception as exc:  # provider down or rate limited: try the next model
            text, error = "", type(exc).__name__
        text = re.sub(r"[*#`]+", "", text).strip()
        if not text:
            g += 1
            continue
        drafts += 1
        bad = unknown_numbers(text, report.figures)
        if not bad:
            report.narrative, report.narrative_status, report.guard_detail = text, "ok", None
            report.model = describe(gen)
            return
    report.narrative = None
    if drafts == 0:
        report.narrative_status = "no_model"
        report.guard_detail = ("No model returned any text" + (f" ({error})" if error else "") +
                               ". The report shows the figures only; try writing the narrative again later.")
        return
    report.narrative_status = "guard_failed"
    report.guard_detail = ("The narrative was rejected twice because it contained numbers that are not in the "
                           "computed figures (" + ", ".join(bad[:8]) + "). The report shows the figures only.")


def create_report(db: Session, course: Course, assessment: Assessment) -> CQIReport:
    arm = load_arm(course.active_arm)
    figures = build_figures(db, course, assessment, arm)
    report = db.scalar(select(CQIReport).where(CQIReport.assessment_id == assessment.id))
    if report is None:
        report = CQIReport(assessment_id=assessment.id, figures=figures)
        db.add(report)
    else:
        report.figures = figures
    narrate(report, arm)
    db.flush()
    return report

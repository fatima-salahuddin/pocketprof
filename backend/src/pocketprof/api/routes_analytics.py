"""M6 assessment analytics and CQI (FR-12, FR-13, FR-20, UC-11, UC-12), and the students' content mix.

    GET  /courses/{cid}/clos                     CLOs of a course (any member)
    PUT  /courses/{cid}/clos                     replace the CLO list (owner teacher or admin)
    GET  /courses/{cid}/assessments              assessments with their headline figures
    POST /courses/{cid}/assessments              upload results + question map; 422 with row errors
    GET  /courses/{cid}/assessments/template     the upload template (Appendix A) as CSV
    GET  /assessments/{aid}/report               the CQI report (JSON; ?format=pdf for the PDF)
    PATCH /assessments/{aid}/report              the teacher's corrective action (AI-G8)
    POST /assessments/{aid}/report/narrate       write the narrative again
    DELETE /assessments/{aid}                    remove an assessment and its report
    GET  /courses/{cid}/content-mix              how much of the material is theory and how much is code
Staff routes check ownership (course.teacher_id) before anything is read; students never reach them.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from datetime import date

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..access import audit
from ..access.guard import Principal, course_for, current_principal, require_role
from ..analytics import content_mix, sheets
from ..analytics import report as cqi
from ..config import get_settings
from ..core.errors import bad_request, not_found
from ..db import get_db
from ..db.models import CLO, Assessment, AssessmentQuestion, AssessmentResponse, Course, CQIReport
from ..exports import documents, pdf

router = APIRouter(tags=["analytics"])
staff = require_role("teacher", "admin")
MAX_UPLOAD = 10 * 1024 * 1024


def roll_ref(student_id: str, course_id: int) -> str:
    """Pseudonym of a sheet's student identifier (Appendix A): HMAC under the same key as student_ref, so
    the identifier itself is never stored and cannot be read back without the key."""
    msg = f"roll:{student_id.strip().upper()}:{course_id}".encode()
    return hmac.new(get_settings().pseudonym_key.encode(), msg, hashlib.sha256).hexdigest()[:16]


class CLOIn(BaseModel):
    code: str = Field(min_length=1, max_length=16)
    description: str = Field(min_length=3, max_length=1000)


class CLOsIn(BaseModel):
    clos: list[CLOIn] = Field(max_length=30)


class CorrectiveIn(BaseModel):
    corrective_action: str = Field(max_length=6000)


def _clo_code(s: str) -> str:
    return re.sub(r"\s+", "", s).upper()


@router.get("/courses/{course_id}/clos")
def get_clos(course_id: int, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    c = course_for(db, p, course_id)
    return [{"id": x.id, "code": x.code, "description": x.description}
            for x in db.scalars(select(CLO).where(CLO.course_id == c.id).order_by(CLO.code))]


@router.put("/courses/{course_id}/clos")
def put_clos(course_id: int, body: CLOsIn, p: Principal = Depends(staff), db: Session = Depends(get_db)):
    c = course_for(db, p, course_id, write=True)
    wanted = {}
    for x in body.clos:
        code = _clo_code(x.code)
        if code in wanted:
            raise bad_request(f"{code} is listed twice.")
        wanted[code] = x.description.strip()
    existing = {x.code: x for x in db.scalars(select(CLO).where(CLO.course_id == c.id))}
    used = set(db.scalars(select(CLO.code).join(AssessmentQuestion, AssessmentQuestion.clo_id == CLO.id)
                          .where(CLO.course_id == c.id)))
    for code, row in existing.items():
        if code not in wanted:
            if code in used:
                raise bad_request(f"{code} is used by an uploaded assessment, so it cannot be removed.")
            db.delete(row)
    for code, desc in wanted.items():
        if code in existing:
            existing[code].description = desc
        else:
            db.add(CLO(course_id=c.id, code=code, description=desc))
    audit.record(db, p.id, "clos.update", f"course:{c.id}", codes=sorted(wanted))
    db.flush()
    return get_clos(course_id, p, db)


def _summary(a: Assessment, r: CQIReport | None) -> dict:
    f = r.figures if r else {}
    return {"id": a.id, "title": a.title, "held_on": a.held_on, "created_at": a.created_at,
            "students": a.n_students, "questions": a.n_questions, "source_filename": a.source_filename,
            "mean_pct": f.get("mean_pct"), "clos_met": f.get("clos_met"), "clos_total": f.get("clos_total"),
            "narrative_status": r.narrative_status if r else "pending",
            "has_corrective_action": bool(r and r.corrective_action)}


@router.get("/courses/{course_id}/assessments")
def list_assessments(course_id: int, p: Principal = Depends(staff), db: Session = Depends(get_db)):
    c = course_for(db, p, course_id, write=True)
    rows = db.execute(select(Assessment, CQIReport).outerjoin(CQIReport, CQIReport.assessment_id == Assessment.id)
                      .where(Assessment.course_id == c.id).order_by(Assessment.id.desc())).all()
    return [_summary(a, r) for a, r in rows]


@router.get("/courses/{course_id}/assessments/template")
def template(course_id: int, part: str = "results", p: Principal = Depends(staff), db: Session = Depends(get_db)):
    c = course_for(db, p, course_id, write=True)
    clos = list(db.scalars(select(CLO.code).where(CLO.course_id == c.id).order_by(CLO.code)))
    body = sheets.TEMPLATE_MAP if part == "map" else sheets.TEMPLATE_RESULTS
    if part == "map" and clos:
        body = "question_no,max_marks,topic,clo_code\n" + "".join(
            f"{i},5,Topic of question {i},{code}\n" for i, code in enumerate(clos[:4], start=1))
    name = f"{c.code}-{'question-map' if part == 'map' else 'results'}-template.csv"
    return Response(content=body, media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


async def _read(f: UploadFile) -> bytes:
    data = await f.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise bad_request("The file is larger than 10 MB.")
    if not data:
        raise bad_request(f"{f.filename} is empty.")
    return data


@router.post("/courses/{course_id}/assessments", status_code=201)
async def upload_assessment(course_id: int, title: str = Form(..., min_length=2, max_length=200),
                            held_on: date | None = Form(None), results: UploadFile = File(...),
                            question_map: UploadFile | None = File(None),
                            p: Principal = Depends(staff), db: Session = Depends(get_db)):
    """UC-11: validate the sheet, store responses under pseudonyms, compute, narrate, guard, store."""
    c = course_for(db, p, course_id, write=True)
    clos = {x.code: x for x in db.scalars(select(CLO).where(CLO.course_id == c.id))}
    if not clos:
        raise bad_request("Add the course's CLOs first: every question has to map to one of them.")
    data = await _read(results)
    map_data = await _read(question_map) if question_map is not None and question_map.filename else None
    try:
        parsed = sheets.parse(results.filename or "results.csv", data,
                              question_map.filename if map_data else None, map_data)
    except sheets.SheetError as e:
        raise bad_request(str(e), e.errors) from e
    unknown = sorted({q["clo_code"] for q in parsed.questions.values() if q["clo_code"] not in clos})
    if unknown:
        raise bad_request("The question map uses CLOs this course does not have.",
                          [{"row": None, "message": f"{code} is not a CLO of {c.code}. Add it under CLOs, or fix the map."}
                           for code in unknown])
    students = {sid for sid, _, _ in parsed.responses}
    a = Assessment(course_id=c.id, title=title.strip(), held_on=held_on, created_by=p.id,
                   source_filename=(results.filename or "results")[:255], file_hash=hashlib.sha256(data).hexdigest(),
                   n_students=len(students), n_questions=len(parsed.questions))
    db.add(a)
    db.flush()
    for qn, q in sorted(parsed.questions.items()):
        db.add(AssessmentQuestion(assessment_id=a.id, question_no=qn, max_marks=q["max_marks"], topic=q["topic"],
                                  clo_id=clos[q["clo_code"]].id))
    refs = {sid: roll_ref(sid, c.id) for sid in students}
    db.add_all(AssessmentResponse(assessment_id=a.id, student_ref=refs[sid], question_no=qn, obtained=ob)
               for sid, qn, ob in parsed.responses)
    db.flush()
    r = cqi.create_report(db, c, a)
    audit.record(db, p.id, "assessment.upload", f"assessment:{a.id}", course=c.id, students=a.n_students,
                 questions=a.n_questions, narrative=r.narrative_status)
    return {**_summary(a, r), "report": report_out(db, a, r)}


def _own_assessment(db: Session, p: Principal, aid: int) -> tuple[Assessment, Course]:
    a = db.get(Assessment, aid)
    if a is None:
        raise not_found("Assessment")
    c = course_for(db, p, a.course_id, write=True)
    return a, c


def report_out(db: Session, a: Assessment, r: CQIReport) -> dict:
    c = db.get(Course, a.course_id)
    return {"assessment": {"id": a.id, "title": a.title, "held_on": a.held_on, "students": a.n_students,
                           "questions": a.n_questions, "source_filename": a.source_filename},
            "course": {"id": c.id, "code": c.code, "title": c.title},
            "figures": r.figures, "narrative": r.narrative, "narrative_status": r.narrative_status,
            "guard_detail": r.guard_detail, "corrective_action": r.corrective_action, "model": r.model,
            "config_hash": r.config_hash, "prompt_version": r.prompt_version, "updated_at": r.updated_at}


def _report(db: Session, a: Assessment, c: Course) -> CQIReport:
    r = db.scalar(select(CQIReport).where(CQIReport.assessment_id == a.id))
    return r or cqi.create_report(db, c, a)


@router.get("/assessments/{aid}/report")
def get_report(aid: int, format: str = "json", p: Principal = Depends(staff), db: Session = Depends(get_db)):
    a, c = _own_assessment(db, p, aid)
    r = _report(db, a, c)
    if format == "pdf":
        doc = documents.cqi_document(db, a, r)
        return Response(content=pdf.render(doc), media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{doc.filename}"', "Cache-Control": "no-store"})
    return report_out(db, a, r)


@router.patch("/assessments/{aid}/report")
def set_corrective_action(aid: int, body: CorrectiveIn, p: Principal = Depends(staff), db: Session = Depends(get_db)):
    a, c = _own_assessment(db, p, aid)
    r = _report(db, a, c)
    r.corrective_action = body.corrective_action.strip() or None
    audit.record(db, p.id, "cqi.corrective_action", f"assessment:{a.id}", length=len(body.corrective_action))
    db.flush()
    return report_out(db, a, r)


@router.post("/assessments/{aid}/report/narrate")
def renarrate(aid: int, p: Principal = Depends(staff), db: Session = Depends(get_db)):
    a, c = _own_assessment(db, p, aid)
    r = cqi.create_report(db, c, a)       # figures recomputed from the stored rows, then narrated again
    return report_out(db, a, r)


@router.delete("/assessments/{aid}", status_code=204)
def delete_assessment(aid: int, p: Principal = Depends(staff), db: Session = Depends(get_db)):
    a, c = _own_assessment(db, p, aid)
    audit.record(db, p.id, "assessment.delete", f"assessment:{a.id}", course=c.id, title=a.title)
    from sqlalchemy import delete
    db.execute(delete(CQIReport).where(CQIReport.assessment_id == a.id))
    db.execute(delete(AssessmentResponse).where(AssessmentResponse.assessment_id == a.id))
    db.delete(a)


@router.get("/courses/{course_id}/content-mix")
def get_content_mix(course_id: int, p: Principal = Depends(current_principal), db: Session = Depends(get_db)):
    c = course_for(db, p, course_id)
    return {"course": {"id": c.id, "code": c.code, "title": c.title}, **content_mix.course_mix(db, c)}

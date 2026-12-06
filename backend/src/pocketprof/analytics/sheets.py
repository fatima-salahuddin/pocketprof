"""Reading and validating an assessment upload (FR-12, SRS Appendix A).

Results come one row per student per question (student_id, question_no, obtained), or, as most mark sheets
are kept, one row per student with a column per question (student_id, Q1, Q2, ...). The question map
(question_no, max_marks, topic, clo_code) is a second sheet of the same workbook or a separate file.

Validation reports every problem with its row, so the teacher can fix the sheet in one go; nothing is
stored or narrated unless the whole upload is valid (UC-11 alternative flow 2a).
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field

import pandas as pd

MAX_ERRORS = 50
_Q_COL = re.compile(r"^\s*(?:q(?:uestion)?\s*[-_ ]?)?(\d{1,3})\s*$", re.I)
_MAP_SHEET = re.compile(r"map|question", re.I)


@dataclass
class ParsedUpload:
    responses: list[tuple[str, int, float]]            # (student_id, question_no, obtained)
    questions: dict[int, dict]                         # question_no -> {max_marks, topic, clo_code}
    warnings: list[str] = field(default_factory=list)


class SheetError(Exception):
    def __init__(self, message: str, errors: list[dict]):
        super().__init__(message)
        self.errors = errors[:MAX_ERRORS]


def _norm(c: object) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(c).strip().lower()).strip("_")


def _frames(filename: str, data: bytes) -> list[tuple[str, pd.DataFrame]]:
    name = filename.lower()
    try:
        if name.endswith((".xlsx", ".xlsm")):
            sheets = pd.read_excel(io.BytesIO(data), sheet_name=None, dtype=str, engine="openpyxl")
            return [(k, v) for k, v in sheets.items()]
        if name.endswith(".csv") or name.endswith(".txt"):
            return [("results", pd.read_csv(io.BytesIO(data), dtype=str, encoding="utf-8-sig"))]
    except Exception as exc:  # the file is not a readable sheet
        raise SheetError("The file could not be read as a spreadsheet.",
                         [{"row": None, "message": str(exc)[:200]}]) from exc
    raise SheetError("Upload a CSV or XLSX file.", [{"row": None, "message": f"Unsupported file type: {filename}"}])


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={c: _norm(c) for c in df.columns}).dropna(how="all")
    return df.fillna("").map(lambda v: str(v).strip())


def _number(v: str) -> float | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f else None   # NaN is not a number here


def _is_map(df: pd.DataFrame) -> bool:
    return {"question_no", "max_marks"} <= set(df.columns)


def parse(results_name: str, results_data: bytes, map_name: str | None = None, map_data: bytes | None = None) -> ParsedUpload:
    frames = [(n, _clean(f)) for n, f in _frames(results_name, results_data)]
    map_df = None
    if map_data is not None and map_name:
        mapped = [_clean(f) for _, f in _frames(map_name, map_data)]
        map_df = next((f for f in mapped if _is_map(f)), None)
        if map_df is None:
            raise SheetError("The question map file needs the columns question_no, max_marks, topic and clo_code.",
                             [{"row": None, "message": "Missing columns in the question map."}])
    else:
        map_df = next((f for n, f in frames if _is_map(f) and (_MAP_SHEET.search(n) or len(frames) > 1)), None)
    results_df = next((f for n, f in frames if "student_id" in f.columns), None)
    errors: list[dict] = []
    if results_df is None:
        raise SheetError("The results sheet needs a student_id column.",
                         [{"row": None, "message": "No sheet has a student_id column."}])
    if map_df is None:
        raise SheetError("Add the question map: a second sheet (or file) with question_no, max_marks, topic and clo_code.",
                         [{"row": None, "message": "No question map found."}])

    # ----- question map -----
    for col in ("question_no", "max_marks", "topic", "clo_code"):
        if col not in map_df.columns:
            errors.append({"row": None, "message": f"The question map is missing the column {col}."})
    if errors:
        raise SheetError("The question map is incomplete.", errors)
    questions: dict[int, dict] = {}
    for i, r in enumerate(map_df.to_dict("records"), start=2):
        qn, mx = _number(r["question_no"]), _number(r["max_marks"])
        if qn is None or qn != int(qn) or qn < 1:
            errors.append({"row": i, "sheet": "map", "message": f"question_no '{r['question_no']}' is not a whole number."})
            continue
        qn = int(qn)
        if qn in questions:
            errors.append({"row": i, "sheet": "map", "message": f"Question {qn} appears twice in the map."})
        if mx is None or mx <= 0:
            errors.append({"row": i, "sheet": "map", "message": f"max_marks of question {qn} must be greater than 0."})
        if not r["topic"]:
            errors.append({"row": i, "sheet": "map", "message": f"Question {qn} has no topic."})
        if not r["clo_code"]:
            errors.append({"row": i, "sheet": "map", "message": f"Question {qn} has no clo_code."})
        questions[qn] = {"max_marks": mx or 0.0, "topic": r["topic"], "clo_code": r["clo_code"].upper().replace(" ", "")}

    # ----- results: long (question_no, obtained) or wide (one column per question) -----
    responses: list[tuple[str, int, float]] = []
    seen: set[tuple[str, int]] = set()
    long_form = {"question_no", "obtained"} <= set(results_df.columns)
    rows = results_df.to_dict("records")
    if not rows:
        errors.append({"row": None, "message": "The results sheet has no rows."})
    if long_form:
        for i, r in enumerate(rows, start=2):
            sid, qn, ob = r["student_id"], _number(r["question_no"]), _number(r["obtained"])
            if not sid:
                errors.append({"row": i, "message": "student_id is empty."})
                continue
            if qn is None or qn != int(qn):
                errors.append({"row": i, "message": f"question_no '{r['question_no']}' is not a whole number."})
                continue
            responses.append((sid, int(qn), ob if ob is not None else -1.0))
    else:
        qcols = {c: int(m.group(1)) for c in results_df.columns if (m := _Q_COL.match(c.replace("_", " ")))}
        if not qcols:
            errors.append({"row": None, "message": "No question columns found. Use question_no and obtained, or columns Q1, Q2, ..."})
        for i, r in enumerate(rows, start=2):
            sid = r["student_id"]
            if not sid:
                errors.append({"row": i, "message": "student_id is empty."})
                continue
            for col, qn in qcols.items():
                if r[col] == "":
                    errors.append({"row": i, "message": f"No marks for question {qn} (student {sid})."})
                    continue
                ob = _number(r[col])
                responses.append((sid, qn, ob if ob is not None else -1.0))

    for sid, qn, ob in responses:
        if qn not in questions:
            errors.append({"row": None, "message": f"Question {qn} is not in the question map."})
        elif ob < 0 or ob > questions[qn]["max_marks"] + 1e-9:
            errors.append({"row": None, "message": f"Student {sid}, question {qn}: marks must be between 0 and "
                                                  f"{questions[qn]['max_marks']:g}."})
        if (sid, qn) in seen:
            errors.append({"row": None, "message": f"Student {sid} has two rows for question {qn}."})
        seen.add((sid, qn))
    students = {s for s, _, _ in responses}
    for sid in students:
        missing = [q for q in questions if (sid, q) not in seen]
        if missing:
            errors.append({"row": None, "message": f"Student {sid} has no marks for question(s) {', '.join(map(str, missing))}."})
    if not errors and len(students) < 2:
        errors.append({"row": None, "message": "At least two students are needed to compute the statistics."})
    if errors:
        # de-duplicate repeated messages (one missing question would otherwise appear once per student)
        uniq, out = set(), []
        for e in errors:
            if e["message"] not in uniq:
                uniq.add(e["message"])
                out.append(e)
        raise SheetError(f"The sheet has {len(out)} problem{'s' if len(out) != 1 else ''}. Nothing was saved.", out)
    return ParsedUpload(responses=responses, questions=questions)


TEMPLATE_RESULTS = "student_id,question_no,obtained\n23K-0001,1,4\n23K-0001,2,3.5\n23K-0002,1,2\n23K-0002,2,5\n"
TEMPLATE_MAP = "question_no,max_marks,topic,clo_code\n1,5,Normalisation,CLO-1\n2,5,SQL,CLO-2\n"

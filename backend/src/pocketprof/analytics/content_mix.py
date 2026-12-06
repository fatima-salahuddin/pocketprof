"""How much of a class's material is theory and how much is code (students' "content mix").

Deterministic and explainable, like the rest of the analytics: every line of every indexed passage is
classified as code or prose by its form, and the words on each side are counted. A line is code when it
looks like a program statement (SQL, Python, Java, C/C++, JavaScript and similar): a statement keyword at
the start, code punctuation at the end, an operator or call that prose does not use. Everything else,
including definitions, explanations and maths notation, counts as theory. Announcements are left out; they
are about the course, not its content.
"""
from __future__ import annotations

import re
from collections import defaultdict

from qdrant_client import models
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.models import Course, Material
from ..retrieval.vector_index import collection_name, get_index

_SQL = re.compile(r"^\s*(SELECT\s|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM|CREATE\s+(TABLE|VIEW|INDEX|UNIQUE|DATABASE|PROCEDURE|TRIGGER)"
                  r"|ALTER\s+TABLE|DROP\s+(TABLE|VIEW|INDEX)|EXPLAIN\s|BEGIN\s+TRANSACTION|COMMIT;|ROLLBACK;|"
                  r"GRANT\s|REVOKE\s|PRIMARY\s+KEY\s*\(|FOREIGN\s+KEY\s*\(|REFERENCES\s+\w+\s*\()")
# a clause on its own line continues a query, unless it reads as a sentence ("GROUP BY and HAVING")
_SQL_CLAUSE = re.compile(r"^\s*(FROM\s+\w|WHERE\s+\w|GROUP\s+BY|ORDER\s+BY|HAVING\s|(INNER|LEFT|RIGHT|FULL)\s+JOIN|"
                         r"JOIN\s+\w+\s+ON|VALUES\s*\(|SET\s+\w+\s*=)")
_PROSE_WORD = re.compile(r"\b(and|or|the|is|are|of|with|for|to|a|an|in)\b")
_MATH = re.compile("[→⋈σπ∪∩×⊆∈≤≥ρ∧∨]")   # arrows, joins, sigma, pi, set symbols
_KEYWORD = re.compile(r"^\s*(def\s+\w+\s*\(|class\s+\w+[\s:({]|import\s+[\w.]+|from\s+[\w.]+\s+import\s|return\b|"
                      r"#include\s*[<\"]|public\s+|private\s+|protected\s+|static\s+|void\s+\w+\s*\(|"
                      r"(int|float|double|char|bool|boolean|long|string|String|auto)\s+\**\w+\s*(=|;|\[|\()|"
                      r"for\s*\(|while\s*\(|if\s*\(|else\s*(if\b|\{|:)|elif\s|switch\s*\(|case\s+.+:|try\s*[:{]|"
                      r"except\b|catch\s*\(|function\s+\w+\s*\(|(var|let|const)\s+\w+\s*=|console\.\w+\(|"
                      r"System\.out\.|printf\s*\(|print\s*\(|cout\s*<<|cin\s*>>|lambda\b|async\s+def|await\s)")
_ENDS = re.compile(r"(;|\{|\}|\)\s*:|\):|=>)\s*$")
_OPS = re.compile(r"(==|!=|<=|>=|\+\+|--(?!\s)|\+=|-=|&&|\|\||->|::|\w\[\w*\]|\w\.\w+\(|\w+\([^()]*\)\s*;)")
_COMMENT = re.compile(r"^\s*(//|/\*|\*/|--\s|#\s*\w)")


def is_code_line(line: str) -> bool:
    s = line.strip()
    if not s or len(s) < 3:
        return False
    if _MATH.search(s):                 # relational algebra and dependency notation is theory
        return False
    if _SQL.match(s) or _KEYWORD.match(s):
        return True
    if _SQL_CLAUSE.match(s):
        return not _PROSE_WORD.search(s)
    words = re.findall(r"[A-Za-z]{2,}", s)
    prose_like = len(words) >= 8 and s.endswith((".", "?", "!")) and not _ENDS.search(s)
    if prose_like:
        return False
    score = 0
    if _ENDS.search(s):
        score += 2
    if _OPS.search(s):
        score += 1
    if _COMMENT.match(s) and len(words) < 12:
        score += 1
    if re.match(r"^\s*[\w.\[\]]+\s*=\s*[^=\s]", s) and len(words) <= 6:   # assignment: x = 5, total = a + b
        score += 1
    return score >= 2


def classify(text: str) -> tuple[int, int]:
    """(theory words, code words) in a passage."""
    theory = code = 0
    for line in text.splitlines():
        n = len(re.findall(r"\S+", line))
        if not n:
            continue
        if is_code_line(line):
            code += n
        else:
            theory += n
    return theory, code


def _pct(code: int, total: int) -> float:
    return round(code / total * 100, 1) if total else 0.0


def course_mix(db: Session, course: Course) -> dict:
    kinds = {m.id: m for m in db.scalars(select(Material).where(Material.course_id == course.id,
                                                                Material.status == "indexed"))}
    payloads = get_index().scroll_payloads(collection_name(course.id),
                                           models.Filter(must=[models.FieldCondition(
                                               key="course_id", match=models.MatchValue(value=course.id))]))
    per_file: dict[str, dict] = defaultdict(lambda: {"theory": 0, "code": 0, "week": None, "title": ""})
    per_week: dict[int | None, dict] = defaultdict(lambda: {"theory": 0, "code": 0})
    examples: list[str] = []
    for p in payloads:
        mat = kinds.get(p.get("material_id"))
        if mat is not None and mat.kind == "Announcement":
            continue
        t, c = classify(p.get("text") or "")
        key = str(p.get("material_id") or p.get("file"))
        f = per_file[key]
        f["theory"] += t
        f["code"] += c
        f["week"] = p.get("week") if p.get("week") is not None else (mat.week if mat else None)
        f["title"] = (mat.title if mat else None) or p.get("file") or "Untitled"
        w = per_week[f["week"]]
        w["theory"] += t
        w["code"] += c
        if c and len(examples) < 6:
            line = next((ln.strip() for ln in (p.get("text") or "").splitlines() if is_code_line(ln)), "")
            if line and line not in examples:
                examples.append(line[:120])
    theory = sum(f["theory"] for f in per_file.values())
    code = sum(f["code"] for f in per_file.values())
    total = theory + code
    files = sorted(({"title": f["title"], "week": f["week"], "words": f["theory"] + f["code"],
                     "code_pct": _pct(f["code"], f["theory"] + f["code"]),
                     "theory_pct": round(100 - _pct(f["code"], f["theory"] + f["code"]), 1) if f["theory"] + f["code"] else 0.0}
                    for f in per_file.values() if f["theory"] + f["code"]),
                   key=lambda x: (x["week"] is None, x["week"] or 0, x["title"]))
    weeks = [{"week": wk, "words": v["theory"] + v["code"], "code_pct": _pct(v["code"], v["theory"] + v["code"]),
              "theory_pct": round(100 - _pct(v["code"], v["theory"] + v["code"]), 1)}
             for wk, v in sorted(per_week.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)) if v["theory"] + v["code"]]
    code_pct = _pct(code, total)
    return {"words": total, "theory_words": theory, "code_words": code, "code_pct": code_pct,
            "theory_pct": round(100 - code_pct, 1) if total else 0.0,
            "label": ("mostly code" if code_pct >= 60 else "a mix of theory and code" if code_pct >= 25
                      else "mostly theory with some code" if code_pct >= 5 else "theory"),
            "weeks": weeks, "files": files, "code_examples": examples}

"""Deterministic assessment statistics (FR-12, SDS 4.6). No number in a CQI report comes from a model (C-3):
every figure is computed here, in pandas, and is recomputable from the stored responses.

    difficulty p_j        mean over students of obtained / max_marks for question j
    discrimination D_j    p_j among the top 27% of students by total score minus p_j among the bottom 27%
    topic attainment      mean score share on the topic's questions, and the share of students at or
                          above the student threshold
    CLO attainment        a student attains CLO c when their marks on c's questions reach a share
                          theta_s of the available marks (default 50%); cohort attainment is the share of
                          students who attain c, compared with the target theta_c (default 60%)
"""
from __future__ import annotations

import math

import pandas as pd

TOP_BOTTOM = 0.27


def r1(x: float) -> float:
    """Round half up to one decimal: the precision every percentage in a report is shown at."""
    return math.floor(x * 10 + 0.5) / 10


def r2(x: float) -> float:
    return math.floor(x * 100 + 0.5) / 100


def difficulty_label(p: float) -> str:
    return "hard" if p < 0.3 else "easy" if p > 0.85 else "moderate"


def discrimination_label(d: float) -> str:
    return "poor" if d < 0.2 else "acceptable" if d < 0.3 else "good"


def compute(responses: pd.DataFrame, questions: pd.DataFrame, clos: dict[str, str], *,
            student_threshold: float = 0.5, cohort_target: float = 0.6) -> dict:
    """responses: student_ref, question_no, obtained.  questions: question_no, max_marks, topic, clo_code.
    clos: clo_code -> description.  Returns the figure set of a report (plain JSON types only)."""
    q = questions.set_index("question_no")
    df = responses.merge(questions, on="question_no", how="inner")
    df["share"] = df["obtained"] / df["max_marks"]
    totals = df.groupby("student_ref")["obtained"].sum()
    max_total = float(questions["max_marks"].sum())
    n = int(totals.size)
    k = max(1, int(math.floor(n * TOP_BOTTOM + 0.5)))
    ranked = totals.sort_values(kind="mergesort")
    bottom, top = set(ranked.index[:k]), set(ranked.index[-k:])

    per_q = []
    for qn, g in df.groupby("question_no"):
        p = float(g["share"].mean())
        p_top = float(g[g["student_ref"].isin(top)]["share"].mean())
        p_bot = float(g[g["student_ref"].isin(bottom)]["share"].mean())
        d = p_top - p_bot
        per_q.append({"question": int(qn), "topic": q.loc[qn, "topic"], "clo": q.loc[qn, "clo_code"],
                      "max_marks": float(q.loc[qn, "max_marks"]), "mean_marks": r2(float(g["obtained"].mean())),
                      "difficulty": r2(p), "discrimination": r2(d),
                      "difficulty_label": difficulty_label(r2(p)), "discrimination_label": discrimination_label(r2(d))})

    def attainment(group_col: str) -> list[dict]:
        out = []
        for key, g in df.groupby(group_col):
            per_student = g.groupby("student_ref").agg(got=("obtained", "sum"), avail=("max_marks", "sum"))
            share = per_student["got"] / per_student["avail"]
            attained = int((share >= student_threshold - 1e-12).sum())
            out.append({"key": str(key), "questions": sorted(int(x) for x in g["question_no"].unique()),
                        "mean_pct": r1(float(share.mean()) * 100), "students_attained": attained,
                        "attained_pct": r1(attained / n * 100)})
        return out

    topics = sorted(attainment("topic"), key=lambda t: t["mean_pct"])
    clo_rows = []
    for row in sorted(attainment("clo_code"), key=lambda t: t["key"]):
        met = row["attained_pct"] >= cohort_target * 100 - 1e-9
        clo_rows.append({"clo": row["key"], "description": clos.get(row["key"], ""), "questions": row["questions"],
                         "mean_pct": row["mean_pct"], "students_attained": row["students_attained"],
                         "attained_pct": row["attained_pct"], "target_pct": r1(cohort_target * 100), "met": bool(met)})
    pct = totals / max_total * 100
    bands = [("80 to 100", 80, 101), ("60 to 79", 60, 80), ("40 to 59", 40, 60), ("below 40", -1, 40)]
    return {
        "students": n, "questions": int(len(questions)), "max_total": r2(max_total),
        "mean_total": r2(float(totals.mean())), "mean_pct": r1(float(pct.mean())),
        "median_pct": r1(float(pct.median())), "min_pct": r1(float(pct.min())), "max_pct": r1(float(pct.max())),
        "group_size_27": k,
        "distribution": [{"band": b, "students": int(((pct >= lo) & (pct < hi)).sum())} for b, lo, hi in bands],
        "thresholds": {"student_pct": r1(student_threshold * 100), "cohort_target_pct": r1(cohort_target * 100)},
        "clos": clo_rows, "topics": [{"topic": t["key"], **{x: t[x] for x in t if x != "key"}} for t in topics],
        "per_question": sorted(per_q, key=lambda x: x["question"]),
        "clos_met": sum(1 for c in clo_rows if c["met"]), "clos_total": len(clo_rows),
    }

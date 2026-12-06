"""M6: assessment statistics against hand-computed figures (NFR-24), the numeric guard (FR-13), sheet
validation (FR-12), the CQI routes and their access rules, and the content-mix classifier."""
from __future__ import annotations

import pandas as pd
import pytest

from pocketprof.analytics import content_mix, report, sheets, stats

# Four students, three questions. Q1 and Q2 map to CLO-1, Q3 to CLO-2.
#            Q1 (/4)  Q2 (/6)  Q3 (/10)  total /20
#   s1        4        6        9          19
#   s2        3        3        6          12
#   s3        2        3        2           7
#   s4        0        1        1           2
RESP = [("s1", 1, 4), ("s1", 2, 6), ("s1", 3, 9), ("s2", 1, 3), ("s2", 2, 3), ("s2", 3, 6),
        ("s3", 1, 2), ("s3", 2, 3), ("s3", 3, 2), ("s4", 1, 0), ("s4", 2, 1), ("s4", 3, 1)]
QMAP = [(1, 4.0, "Heaps", "CLO-1"), (2, 6.0, "Heaps", "CLO-1"), (3, 10.0, "Hashing", "CLO-2")]


def figures():
    return stats.compute(pd.DataFrame(RESP, columns=["student_ref", "question_no", "obtained"]),
                         pd.DataFrame(QMAP, columns=["question_no", "max_marks", "topic", "clo_code"]),
                         {"CLO-1": "Heaps", "CLO-2": "Hashing"})


def test_statistics_match_hand_computation():
    f = figures()
    assert f["students"] == 4 and f["max_total"] == 20
    assert f["mean_total"] == 10.0 and f["mean_pct"] == 50.0 and f["median_pct"] == 47.5
    q = {x["question"]: x for x in f["per_question"]}
    # difficulty: Q1 (1 + .75 + .5 + 0)/4 = .5625 -> .56; Q3 (.9 + .6 + .2 + .1)/4 = .45
    assert q[1]["difficulty"] == 0.56 and q[3]["difficulty"] == 0.45
    # 27% of 4 students rounds to 1: top s1, bottom s4. Q1: 1 - 0 = 1.0; Q2: 1 - 1/6 = .83; Q3: .9 - .1 = .8
    assert f["group_size_27"] == 1
    assert (q[1]["discrimination"], q[2]["discrimination"], q[3]["discrimination"]) == (1.0, 0.83, 0.8)
    clo = {c["clo"]: c for c in f["clos"]}
    # CLO-1 marks /10: s1 10, s2 6, s3 5, s4 1 -> three of four reach 50%: 75% >= 60% target -> met
    assert clo["CLO-1"]["students_attained"] == 3 and clo["CLO-1"]["attained_pct"] == 75.0 and clo["CLO-1"]["met"]
    # CLO-2 marks /10: 9, 6, 2, 1 -> two of four: 50% < 60% -> not met
    assert clo["CLO-2"]["attained_pct"] == 50.0 and not clo["CLO-2"]["met"]
    assert f["clos_met"] == 1 and f["clos_total"] == 2
    assert {t["topic"]: t["mean_pct"] for t in f["topics"]} == {"Hashing": 45.0, "Heaps": 55.0}


def test_numeric_guard():
    f = figures()
    ok = "The mean score was 50.0% and CLO-1 was met by 75.0% of students; Q3 had a difficulty of 0.45."
    assert report.unknown_numbers(ok, f) == []
    assert report.unknown_numbers("Average score rose to 63% across 4 students.", f) == ["63%"]
    # identifiers are names, not measurements
    assert report.unknown_numbers("Question 17 and Week 12 relate to CLO-9.", f) == []


def test_sheet_validation_lists_every_problem():
    res = b"student_id,question_no,obtained\nA1,1,5\nA1,2,9\nA2,1,3\n"
    qmap = b"question_no,max_marks,topic,clo_code\n1,4,Heaps,CLO-1\n2,6,Heaps,CLO-1\n"
    with pytest.raises(sheets.SheetError) as e:
        sheets.parse("r.csv", res, "m.csv", qmap)
    msgs = " ".join(x["message"] for x in e.value.errors)
    assert "between 0 and 4" in msgs and "between 0 and 6" in msgs and "no marks for question(s) 2" in msgs


def test_wide_sheet_is_accepted():
    res = b"student_id,Q1,Q2\nA1,4,6\nA2,2,3\n"
    qmap = b"question_no,max_marks,topic,clo_code\n1,4,Heaps,clo 1\n2,6,Heaps,CLO-1\n"
    parsed = sheets.parse("r.csv", res, "m.csv", qmap)
    assert len(parsed.responses) == 4 and parsed.questions[1]["clo_code"] == "CLO1"


def test_code_lines_are_told_apart_from_prose():
    assert content_mix.is_code_line("SELECT name FROM Student WHERE cgpa > 3.5;")
    assert content_mix.is_code_line("def insert(self, key):")
    assert content_mix.is_code_line("for (int i = 0; i < n; i++) {")
    assert content_mix.is_code_line("CREATE TABLE Student (id INT PRIMARY KEY, name VARCHAR(50));")
    assert not content_mix.is_code_line("A B+ tree is a balanced tree in which every leaf is at the same depth.")
    assert not content_mix.is_code_line("Normalisation removes redundancy from a relation.")
    assert not content_mix.is_code_line("GROUP BY and HAVING")
    assert not content_mix.is_code_line("Dependencies: StudentID → Name, CourseCode → CourseTitle, and {StudentID, CourseCode}")
    assert content_mix.is_code_line("GROUP BY dept HAVING COUNT(*) > 3;")
    assert content_mix.is_code_line("WHERE s.id = e.student_id")
    theory, code = content_mix.classify("A join combines two relations.\nSELECT * FROM a JOIN b ON a.id = b.id;")
    assert theory == 5 and code == 10


# ----- API -----

RESULTS = b"student_id,Q1,Q2,Q3\n23K-1,4,6,9\n23K-2,3,3,6\n23K-3,2,3,2\n23K-4,0,1,1\n"
QMAP_CSV = b"question_no,max_marks,topic,clo_code\n1,4,Heaps,CLO-1\n2,6,Heaps,CLO-1\n3,10,Hashing,CLO-2\n"


def _course(client, teacher):
    return client.get("/api/v1/courses", headers=teacher).json()[0]["id"]


def test_cqi_flow(client, teacher, student):
    cid = _course(client, teacher)
    r = client.post(f"/api/v1/courses/{cid}/assessments", headers=teacher, data={"title": "Quiz 1"},
                    files={"results": ("q1.csv", RESULTS, "text/csv"), "question_map": ("map.csv", QMAP_CSV, "text/csv")})
    assert r.status_code == 422 and "CLOs first" in r.json()["detail"]
    r = client.put(f"/api/v1/courses/{cid}/clos", headers=teacher,
                   json={"clos": [{"code": "CLO-1", "description": "Explain heaps"}, {"code": "clo-2", "description": "Use hashing"}]})
    assert r.status_code == 200 and [c["code"] for c in r.json()] == ["CLO-1", "CLO-2"]
    bad = b"student_id,Q1,Q2,Q3\n23K-1,5,6,9\n"
    r = client.post(f"/api/v1/courses/{cid}/assessments", headers=teacher, data={"title": "Quiz 1"},
                    files={"results": ("q1.csv", bad, "text/csv"), "question_map": ("map.csv", QMAP_CSV, "text/csv")})
    assert r.status_code == 422 and r.json()["errors"]
    r = client.post(f"/api/v1/courses/{cid}/assessments", headers=teacher, data={"title": "Quiz 1", "held_on": "2026-11-23"},
                    files={"results": ("q1.csv", RESULTS, "text/csv"), "question_map": ("map.csv", QMAP_CSV, "text/csv")})
    assert r.status_code == 201, r.text
    body = r.json()
    aid, rep = body["id"], body["report"]
    assert rep["figures"]["mean_pct"] == 50.0 and rep["figures"]["clos_met"] == 1
    assert rep["narrative_status"] == "no_model" and rep["narrative"] is None      # tests run with no model
    # the sheet's student IDs are never stored or returned
    assert "23K-1" not in r.text
    # students cannot reach staff analytics
    assert client.get(f"/api/v1/assessments/{aid}/report", headers=student).status_code == 403
    assert client.get(f"/api/v1/courses/{cid}/assessments", headers=student).status_code == 403
    r = client.patch(f"/api/v1/assessments/{aid}/report", headers=teacher,
                     json={"corrective_action": "Add two hashing tutorials before Quiz 2."})
    assert r.json()["corrective_action"].startswith("Add two hashing")
    pdf = client.get(f"/api/v1/assessments/{aid}/report?format=pdf", headers=teacher)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    listing = client.get(f"/api/v1/courses/{cid}/assessments", headers=teacher).json()
    assert listing[0]["id"] == aid and listing[0]["has_corrective_action"]
    # a CLO in use cannot be removed
    r = client.put(f"/api/v1/courses/{cid}/clos", headers=teacher, json={"clos": [{"code": "CLO-1", "description": "Explain heaps"}]})
    assert r.status_code == 422
    assert client.delete(f"/api/v1/assessments/{aid}", headers=teacher).status_code == 204
    assert client.get(f"/api/v1/assessments/{aid}/report", headers=teacher).status_code == 404


def test_content_mix_for_students(client, student):
    cid = client.get("/api/v1/courses", headers=student).json()[0]["id"]
    r = client.get(f"/api/v1/courses/{cid}/content-mix", headers=student)
    assert r.status_code == 200, r.text
    m = r.json()
    assert m["words"] > 0 and abs(m["theory_pct"] + m["code_pct"] - 100) < 0.2
    assert m["weeks"] and m["files"]


def test_narration_falls_back_and_is_guarded(monkeypatch):
    """An empty answer moves on to the next model; a draft with an invented number is rejected and retried."""
    from pocketprof.arms import load_arm
    from pocketprof.db.models import CQIReport

    class Scripted:
        name = "scripted"

        def __init__(self, answers):
            self.answers = answers

        def stream(self, system, messages, *, max_tokens, stop):
            yield self.answers.pop(0)

    clients = {"": Scripted([""]), "fb": Scripted(["The mean was 71% overall.", "The mean score was 50.0%."])}
    monkeypatch.setattr(report, "get_client", lambda gen: clients.get(gen.model))
    monkeypatch.setattr(report, "describe", lambda gen: gen.model or "primary")

    class S:
        gen_fallback_models = "fb"
    monkeypatch.setattr(report, "get_settings", lambda: S())
    arm = load_arm("shipped-v1")
    r = CQIReport(assessment_id=1, figures=figures())
    report.narrate(r, arm)
    assert r.narrative_status == "ok" and r.narrative == "The mean score was 50.0%." and r.model == "fb"

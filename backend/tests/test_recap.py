"""Rekap nilai (recap) tests: sheet data, Excel export layout, access control, admin access, regression of input."""
import io
import sys
import os

import openpyxl
import pytest
import requests

sys.path.insert(0, os.path.dirname(__file__))
import recap_seed as rs  # noqa: E402

API = rs.API


@pytest.fixture(scope="module")
def ctx():
    rs.cleanup()
    admin, tid = rs.setup()
    teacher = rs.teacher_headers(tid)
    yield {"admin": admin, "teacher": teacher}
    rs.cleanup()


def create(h, kind, desc, sem="ganjil"):
    r = requests.post(f"{API}/grades/assessments", headers=h, json={"semester": sem, "subject": rs.SUBJECT, "class_name": rs.CLASS, "type": kind, "description": desc})
    assert r.status_code == 200, r.text
    return r.json()


def sheet(h, sem="ganjil", subject=rs.SUBJECT, cls=rs.CLASS):
    return requests.get(f"{API}/grades/sheet", headers=h, params={"semester": sem, "subject": subject, "class_name": cls})


def export(h, sem="ganjil", subject=rs.SUBJECT, cls=rs.CLASS):
    return requests.get(f"{API}/grades/recap/export", headers=h, params={"semester": sem, "subject": subject, "class_name": cls})


class TestRecap:
    def test_input_and_sheet(self, ctx):
        h = ctx["teacher"]
        st = sheet(h).json()["students"]
        assert [s["name"] for s in st] == ["TEST_Ani", "TEST_Bima", "TEST_Citra"]
        ids = [s["id"] for s in st]
        f1, f2, s1 = create(h, "formatif", "TEST_F1 desc"), create(h, "formatif", "TEST_F2 desc"), create(h, "sumatif", "TEST_S1 desc")
        assert (f1["label"], f2["label"], s1["label"]) == ("F1", "F2", "S1")
        assert f1["also_in"] == []
        for a, vals in ((f1, ["80", "75,5", ""]), (f2, ["90", "-", "60"]), (s1, ["85", "70", "100"])):
            r = requests.put(f"{API}/grades/assessments/{a['id']}", headers=h, json={"scores": dict(zip(ids, vals))})
            assert r.status_code == 200, r.text
        data = sheet(h).json()
        by = {a["label"]: a["scores"] for a in data["assessments"]}
        assert by["F1"] == {ids[0]: "80", ids[1]: "75,5"}
        assert by["F2"][ids[1]] == "-" and by["S1"][ids[2]] == "100"
        ctx["ids"] = ids

    def test_export_layout(self, ctx):
        r = export(ctx["teacher"])
        assert r.status_code == 200
        assert "spreadsheetml" in r.headers["content-type"]
        assert 'filename="Rekap_Prakarya_TEST9Z_ganjil.xlsx"' in r.headers["content-disposition"]
        ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
        rows = [list(x) for x in ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True)]
        print(rows)
        assert "Prakarya" in rows[0][0] and "TEST9Z" in rows[0][0]
        assert rows[2][:4] == ["No", "Nama Murid", "Formatif", None] and rows[2][4] == "Sumatif"
        assert rows[3][2:5] == ["F1", "F2", "S1"]
        merged = {str(m) for m in ws.merged_cells.ranges}
        assert {"A3:A4", "B3:B4", "C3:D3"} <= merged
        assert rows[4] == [1, "TEST_Ani", 80, 90, 85]
        assert rows[5] == [2, "TEST_Bima", 75.5, "-", 70]
        assert rows[6][:2] == [3, "TEST_Citra"] and rows[6][2] in (None, "") and rows[6][3:] == [60, 100]

    def test_export_empty_semester(self, ctx):
        """genap: no assessments -> Formatif/Sumatif with '-' sub column"""
        ws = openpyxl.load_workbook(io.BytesIO(export(ctx["teacher"], "genap").content)).active
        assert [c.value for c in ws[3]][:4] == ["No", "Nama Murid", "Formatif", "Sumatif"]
        assert [c.value for c in ws[4]][2:4] == ["-", "-"]
        assert ws.max_row == 7

    def test_export_only_sumatif(self, ctx):
        create(ctx["teacher"], "sumatif", "TEST_genap S1", sem="genap")
        ws = openpyxl.load_workbook(io.BytesIO(export(ctx["teacher"], "genap").content)).active
        assert [c.value for c in ws[3]][2:4] == ["Formatif", "Sumatif"]
        assert [c.value for c in ws[4]][2:4] == ["-", "S1"]

    def test_teacher_forbidden(self, ctx):
        for subj, cls in (("Matematika", "7A"), (rs.SUBJECT, "7A"), ("Informatika", rs.CLASS)):
            assert export(ctx["teacher"], subject=subj, cls=cls).status_code == 403
            assert sheet(ctx["teacher"], subject=subj, cls=cls).status_code == 403

    def test_admin_any(self, ctx):
        r = export(ctx["admin"])
        assert r.status_code == 200
        ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
        assert ws["C5"].value == 80
        # admin read-only on a real class
        r2 = export(ctx["admin"], subject="Informatika", cls="7A")
        assert r2.status_code == 200
        assert sheet(ctx["admin"], subject="Informatika", cls="7A").status_code == 200

    def test_invalid_semester_and_unauth(self, ctx):
        assert export(ctx["admin"], sem="x").status_code == 422
        assert requests.get(f"{API}/grades/recap/export", params={"semester": "ganjil", "subject": rs.SUBJECT, "class_name": rs.CLASS}).status_code == 401

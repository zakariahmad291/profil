"""Raport template (contoh raport.xlsx) tests: PDF sections, all master subjects, F/S columns, KKTP, attendance/notes API.
Uses report_seed (TEST9Z). Run: python -m pytest tests/test_report_template.py -n 0"""
import os
import sys

import pymupdf
import pytest
import requests

sys.path.insert(0, os.path.dirname(__file__))
import report_seed as rs  # noqa: E402

API = rs.API
C = rs.CLASS
P = {"semester": "ganjil", "class_name": C}


def mdb():
    from pymongo import MongoClient
    return MongoClient("mongodb://localhost:27017")["test_database"]


@pytest.fixture(scope="module")
def ctx():
    mdb().report_settings.delete_many({})
    rs.cleanup()
    ids = rs.setup()
    d = {"admin": rs.admin_headers(), "wali": rs.teacher_headers(ids["wali"]), "other": rs.teacher_headers(ids["other"]), "ids": ids}
    cfg = requests.get(f"{API}/report/config", headers=d["wali"], params=P).json()
    d["students"] = cfg["students"]
    d["subjects"] = [s["name"] for s in requests.get(f"{API}/master", headers=d["admin"]).json()["subjects"]]
    yield d
    rs.cleanup()
    mdb().report_settings.delete_many({})


def pdf(h, **extra):
    r = requests.get(f"{API}/report/pdf", headers=h, params={**P, **extra})
    assert r.status_code == 200, r.text
    return pymupdf.open(stream=r.content, filetype="pdf")


def row_words(page, label):
    """Words on the same line as the first word block that starts `label`."""
    words = page.get_text("words")
    first = label.split()[0]
    hit = next(w for w in words if w[4] == first)
    yc = (hit[1] + hit[3]) / 2
    return [w for w in words if abs((w[1] + w[3]) / 2 - yc) < 3]


def header_x(page, label):
    w = next(w for w in page.get_text("words") if w[4] == label)
    return (w[0] + w[2]) / 2


# --- PDF layout matches template ---
class TestTemplateLayout:
    def test_sections_and_one_page_per_student(self, ctx):
        doc = pdf(ctx["wali"])
        assert doc.page_count == len(ctx["students"]) == 3
        t = doc[0].get_text()
        for s in ["PEMERINTAH PROVINSI DAERAH KHUSUS IBUKOTA JAKARTA", "DINAS PENDIDIKAN", "SMP NEGERI 37 JAKARTA",
                  "LAPORAN HASIL BELAJAR TENGAH SEMESTER", "TAHUN AJARAN 2026/2027", "NILAI AKADEMIK", "KKTP", "FORMATIF",
                  "SUMATIF", "KETIDAKHADIRAN", "CATATAN WALI KELAS", "Orangtua/Wali Murid", "Mengetahui,",
                  "Kepala SMP Negeri 37 Jakarta", "Triyasih, S.Pd.", "196805221994122001", "Sakit", "Izin", "Alfa",
                  "NISN", "Semester", "Ganjil", rs.WALI[0], rs.WALI[1], "MATA PELAJARAN"]:
            assert s in t, s
        for lbl in ["F1", "F2", "F3", "S1", "S2", "S3"]:
            assert f"\n{lbl}\n" in t, lbl
        assert "F4" not in t and "S4" not in t

    def test_all_master_subjects_listed(self, ctx):
        t = " ".join(pdf(ctx["wali"])[0].get_text().split())
        for s in ctx["subjects"]:
            assert s in t, s

    def test_values_in_label_column(self, ctx):
        page = pdf(ctx["wali"], student_id=ctx["students"][0]["id"])[0]
        mat = {w[4]: (w[0] + w[2]) / 2 for w in row_words(page, "Matematika")}
        assert abs(mat["80"] - header_x(page, "F1")) < 8
        assert abs(mat["90"] - header_x(page, "F2")) < 8
        assert abs(mat["85"] - header_x(page, "S1")) < 8

    def test_extend_f4_and_selection(self, ctx):
        th = ctx["wali"]
        ids = []
        for desc in ("TEST_MF3", "TEST_MF4"):
            a = requests.post(f"{API}/grades/assessments", headers=th, json={**P, "subject": "Matematika", "type": "formatif", "description": desc})
            assert a.status_code == 200
            ids.append(a.json()["id"])
        requests.put(f"{API}/grades/assessments/{ids[1]}", headers=th, json={"scores": {ctx["students"][0]["id"]: "93"}})
        page = pdf(th, student_id=ctx["students"][0]["id"])[0]
        t = page.get_text()
        assert "\nF4\n" in t and "S4" not in t
        mat = {w[4]: (w[0] + w[2]) / 2 for w in row_words(page, "Matematika")}
        assert abs(mat["93"] - header_x(page, "F4")) < 8
        # select only S1 + F4 -> F1 value gone, F4 + S1 stay in own columns
        cfg = requests.get(f"{API}/report/config", headers=th, params=P).json()
        mcols = next(s for s in cfg["subjects"] if s["subject"] == "Matematika")["columns"]
        keep = [c["id"] for c in mcols if c["label"] in ("S1", "F4")]
        assert requests.put(f"{API}/report/config", headers=th, json={**P, "subject": "Matematika", "assessment_ids": keep}).status_code == 200
        page = pdf(th, student_id=ctx["students"][0]["id"])[0]
        mat = {w[4]: (w[0] + w[2]) / 2 for w in row_words(page, "Matematika")}
        assert "80" not in mat and "90" not in mat
        assert abs(mat["93"] - header_x(page, "F4")) < 8 and abs(mat["85"] - header_x(page, "S1")) < 8
        # deselect F4 -> header shrinks back to F3 (F4 no longer selected)
        keep2 = [c["id"] for c in mcols if c["label"] == "S1"]
        requests.put(f"{API}/report/config", headers=th, json={**P, "subject": "Matematika", "assessment_ids": keep2})
        t = pdf(th)[0].get_text()
        assert "F4" not in t and "\nF3\n" in t


# --- Attendance / notes API ---
class TestNotes:
    def test_save_and_config_and_pdf(self, ctx):
        sid = ctx["students"][0]["id"]
        body = {**P, "student_id": sid, "sick": "2", "permit": "1", "absent": "0", "note": "TEST_Catatan rajin belajar"}
        r = requests.put(f"{API}/report/notes", headers=ctx["wali"], json=body)
        assert r.status_code == 200 and r.json()["ok"] is True
        n = requests.get(f"{API}/report/config", headers=ctx["admin"], params=P).json()["notes"]
        assert n[sid] == {"sick": "2", "permit": "1", "absent": "0", "note": "TEST_Catatan rajin belajar"}
        page = pdf(ctx["wali"], student_id=sid)[0]
        t = page.get_text()
        assert "TEST_Catatan rajin belajar" in t
        sakit = [w[4] for w in row_words(page, "Sakit")]
        assert "2" in sakit and "hari" in sakit
        assert "1" in [w[4] for w in row_words(page, "Izin")]
        # other students have blank attendance
        assert "TEST_Catatan" not in pdf(ctx["wali"], student_id=ctx["students"][1]["id"])[0].get_text()

    def test_update_overwrites(self, ctx):
        sid = ctx["students"][0]["id"]
        r = requests.put(f"{API}/report/notes", headers=ctx["admin"], json={**P, "student_id": sid, "sick": "", "permit": "", "absent": "3", "note": ""})
        assert r.status_code == 200
        assert requests.get(f"{API}/report/config", headers=ctx["wali"], params=P).json()["notes"][sid] == {"sick": "", "permit": "", "absent": "3", "note": ""}
        assert mdb().report_notes.count_documents({"class_name": C, "student_id": sid}) == 1

    @pytest.mark.parametrize("val", ["abc", "1.5", "-1", "2a", "1,0"])
    def test_non_numeric_400(self, ctx, val):
        r = requests.put(f"{API}/report/notes", headers=ctx["wali"], json={**P, "student_id": ctx["students"][0]["id"], "sick": val})
        assert r.status_code == 400

    def test_non_homeroom_403(self, ctx):
        r = requests.put(f"{API}/report/notes", headers=ctx["other"], json={**P, "student_id": ctx["students"][0]["id"], "sick": "1"})
        assert r.status_code == 403
        r = requests.put(f"{API}/report/notes", headers=ctx["wali"], json={"semester": "ganjil", "class_name": "9A", "student_id": ctx["students"][0]["id"], "sick": "1"})
        assert r.status_code == 403

    def test_student_not_in_class_404(self, ctx):
        for sid in ("000000000000000000000000", "not-an-id"):
            r = requests.put(f"{API}/report/notes", headers=ctx["admin"], json={**P, "student_id": sid, "sick": "1"})
            assert r.status_code == 404, sid
        real = mdb().students.find_one({"class_name": {"$ne": C}})
        r = requests.put(f"{API}/report/notes", headers=ctx["admin"], json={**P, "student_id": str(real["_id"]), "sick": "1"})
        assert r.status_code == 404
        assert mdb().report_notes.count_documents({"student_id": str(real["_id"])}) == 0

    def test_invalid_semester_422(self, ctx):
        r = requests.put(f"{API}/report/notes", headers=ctx["wali"], json={"semester": "x", "class_name": C, "student_id": ctx["students"][0]["id"]})
        assert r.status_code == 422

    def test_long_note_still_one_page(self, ctx):
        sid = ctx["students"][2]["id"]
        note = "TEST_" + ("Ananda sangat aktif dan rajin mengikuti kegiatan belajar. " * 8)
        assert requests.put(f"{API}/report/notes", headers=ctx["wali"], json={**P, "student_id": sid, "note": note}).status_code == 200
        doc = pdf(ctx["wali"], student_id=sid)
        assert doc.page_count == 1, f"long note produced {doc.page_count} pages"


# --- KKTP settings ---
class TestKKTP:
    def test_default_kktp_column(self, ctx):
        page = pdf(ctx["wali"], student_id=ctx["students"][1]["id"])[0]
        assert "75" in [w[4] for w in row_words(page, "Informatika")]

    def test_override(self, ctx):
        s = requests.get(f"{API}/report/settings", headers=ctx["admin"]).json()
        s.pop("logo", None)
        s["default_kktp"] = "70"
        s["kktp"] = {"Matematika": "78", "Informatika": " "}
        r = requests.put(f"{API}/admin/report/settings", headers=ctx["admin"], json=s)
        assert r.status_code == 200
        g = requests.get(f"{API}/report/settings", headers=ctx["wali"]).json()
        assert g["default_kktp"] == "70" and g["kktp"] == {"Matematika": "78"}
        assert g["principal_name"] == "Triyasih, S.Pd."
        page = pdf(ctx["wali"], student_id=ctx["students"][1]["id"])[0]
        kx = header_x(page, "KKTP")
        mat = [w for w in row_words(page, "Matematika") if abs((w[0] + w[2]) / 2 - kx) < 8]
        inf = [w for w in row_words(page, "Informatika") if abs((w[0] + w[2]) / 2 - kx) < 8]
        assert [w[4] for w in mat] == ["78"] and [w[4] for w in inf] == ["70"]

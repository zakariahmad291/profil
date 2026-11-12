"""Raport & Leger feature tests (settings, logo, config selection, PDF, leger JSON/xlsx, homeroom access control).
Uses report_seed (TEST9Z). Run: python -m pytest tests/test_report.py -n 0"""
import io
import os
import sys

import openpyxl
import pymupdf
import pytest
import requests

sys.path.insert(0, os.path.dirname(__file__))
import report_seed as rs  # noqa: E402

API = rs.API
C = rs.CLASS


@pytest.fixture(scope="module")
def ctx():
    from pymongo import MongoClient
    MongoClient("mongodb://localhost:27017")["test_database"].report_settings.delete_many({})
    rs.cleanup()
    ids = rs.setup()
    data = {"admin": rs.admin_headers(), "wali": rs.teacher_headers(ids["wali"]), "other": rs.teacher_headers(ids["other"]), "ids": ids}
    yield data
    rs.cleanup()
    from pymongo import MongoClient
    MongoClient("mongodb://localhost:27017")["test_database"].report_settings.delete_many({})


def pdf_text(content):
    doc = pymupdf.open(stream=content, filetype="pdf")
    return doc.page_count, [p.get_text() for p in doc]


def png_bytes():
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (60, 40), (200, 30, 30)).save(b, "PNG")
    return b.getvalue()


# --- Settings & logo (admin) ---
class TestSettings:
    def test_defaults(self, ctx):
        r = requests.get(f"{API}/report/settings", headers=ctx["wali"])
        assert r.status_code == 200
        assert r.json()["school_name"] == "SMP Negeri 37 Jakarta"
        assert r.json()["principal_name"] == "Triyasih, S.Pd." and r.json()["principal_nip"] == "196805221994122001"
        assert r.json()["default_kktp"] == "75"
        assert "_id" not in r.json()

    def test_save_and_persist(self, ctx):
        body = {"province": "DKI Jakarta", "agency": "Dinas Pendidikan", "school_name": "TEST_SMPN 37", "address": "Jl. TEST 1",
                "title": "TEST_LAPORAN", "year_label": "2026/2027", "place": "Jakarta", "issue_date": "2026-12-19",
                "principal_name": "TEST_Kepsek, M.Pd.", "principal_nip": "TESTNIP_KS1", "other_info": "Telp 021\nNPSN 123"}
        r = requests.put(f"{API}/admin/report/settings", headers=ctx["admin"], json=body)
        assert r.status_code == 200
        g = requests.get(f"{API}/report/settings", headers=ctx["admin"]).json()
        for k, v in body.items():
            assert g[k] == v

    def test_teacher_cannot_save(self, ctx):
        r = requests.put(f"{API}/admin/report/settings", headers=ctx["wali"], json={"school_name": "x"})
        assert r.status_code == 403

    def test_logo_upload_valid_invalid_delete(self, ctx):
        r = requests.post(f"{API}/admin/report/logo", headers=ctx["admin"], files={"file": ("l.png", png_bytes(), "image/png")})
        assert r.status_code == 200 and r.json()["logo"].startswith("data:image/png;base64,")
        assert requests.get(f"{API}/report/settings", headers=ctx["admin"]).json()["logo"].startswith("data:image/png")
        bad = requests.post(f"{API}/admin/report/logo", headers=ctx["admin"], files={"file": ("a.gif", b"GIF89a", "image/gif")})
        assert bad.status_code == 400
        fake = requests.post(f"{API}/admin/report/logo", headers=ctx["admin"], files={"file": ("a.png", b"notanimage", "image/png")})
        assert fake.status_code == 400
        big = requests.post(f"{API}/admin/report/logo", headers=ctx["admin"], files={"file": ("b.png", b"0" * 1_100_000, "image/png")})
        assert big.status_code == 400
        # PDF with logo still renders
        p = requests.get(f"{API}/report/pdf", headers=ctx["admin"], params={"semester": "ganjil", "class_name": C})
        assert p.status_code == 200
        d = requests.delete(f"{API}/admin/report/logo", headers=ctx["admin"])
        assert d.status_code == 200
        assert requests.get(f"{API}/report/settings", headers=ctx["admin"]).json()["logo"] is None


# --- Raport config / PDF ---
class TestReport:
    def test_config(self, ctx):
        r = requests.get(f"{API}/report/config", headers=ctx["wali"], params={"semester": "ganjil", "class_name": C})
        assert r.status_code == 200
        d = r.json()
        subj = [s["subject"] for s in d["subjects"]]
        assert subj == ["Matematika", "Prakarya"]
        assert [c["label"] for c in d["subjects"][0]["columns"]] == ["F1", "F2", "S1"]
        assert len(d["subjects"][0]["selected"]) == 3
        assert len(d["students"]) == 3
        assert d["homeroom"]["name"] == rs.WALI[0]

    def test_access_control(self, ctx):
        for path in ("/report/config", "/report/pdf", "/leger", "/leger/export"):
            r = requests.get(f"{API}{path}", headers=ctx["other"], params={"semester": "ganjil", "class_name": C})
            assert r.status_code == 403, path
            r = requests.get(f"{API}{path}", headers=ctx["wali"], params={"semester": "ganjil", "class_name": "9A"})
            assert r.status_code == 403, path
        r = requests.put(f"{API}/report/config", headers=ctx["other"], json={"semester": "ganjil", "class_name": C, "subject": "Matematika", "assessment_ids": []})
        assert r.status_code == 403

    def test_selection_and_pdf_class(self, ctx):
        cfg = requests.get(f"{API}/report/config", headers=ctx["wali"], params={"semester": "ganjil", "class_name": C}).json()
        mat = cfg["subjects"][0]
        s1 = [c["id"] for c in mat["columns"] if c["label"] == "S1"]
        r = requests.put(f"{API}/report/config", headers=ctx["wali"], json={"semester": "ganjil", "class_name": C, "subject": "Matematika", "assessment_ids": s1})
        assert r.status_code == 200
        cfg2 = requests.get(f"{API}/report/config", headers=ctx["wali"], params={"semester": "ganjil", "class_name": C}).json()
        assert cfg2["subjects"][0]["selected"] == s1
        p = requests.get(f"{API}/report/pdf", headers=ctx["wali"], params={"semester": "ganjil", "class_name": C})
        assert p.status_code == 200 and p.headers["content-type"] == "application/pdf"
        n, pages = pdf_text(p.content)
        assert n == 3
        t = pages[0]
        assert "TEST_SMPN 37" in t.upper() and "TEST_LAPORAN" in t
        assert "19 Desember 2026" in t
        assert "TEST_Kepsek, M.Pd." in t and "TESTNIP_KS1" in t
        assert rs.WALI[0] in t and rs.WALI[1] in t
        assert "TEST_Ani" in t and "TEST880001" in t
        assert "F1" in t and "S1" in t  # Prakarya F1 + Matematika S1
        assert "\n85\n" in t and "\n80\n" not in t  # Mat S1 shown, Mat F1 hidden
        # new template: disable all prakarya -> subject still listed (all master subjects), values blank
        r = requests.put(f"{API}/report/config", headers=ctx["wali"], json={"semester": "ganjil", "class_name": C, "subject": "Prakarya", "assessment_ids": []})
        p = requests.get(f"{API}/report/pdf", headers=ctx["wali"], params={"semester": "ganjil", "class_name": C})
        t2 = pdf_text(p.content)[1][0]
        assert "Prakarya" in t2 and "\n77\n" not in t2

    def test_pdf_single_student(self, ctx):
        cfg = requests.get(f"{API}/report/config", headers=ctx["admin"], params={"semester": "ganjil", "class_name": C}).json()
        sid = cfg["students"][1]["id"]
        p = requests.get(f"{API}/report/pdf", headers=ctx["admin"], params={"semester": "ganjil", "class_name": C, "student_id": sid})
        assert p.status_code == 200
        n, pages = pdf_text(p.content)
        assert n == 1 and cfg["students"][1]["name"] in pages[0]
        assert "filename=" in p.headers["content-disposition"]
        bad = requests.get(f"{API}/report/pdf", headers=ctx["admin"], params={"semester": "ganjil", "class_name": C, "student_id": "000000000000000000000000"})
        assert bad.status_code == 404

    def test_pdf_genap_no_grades(self, ctx):
        p = requests.get(f"{API}/report/pdf", headers=ctx["wali"], params={"semester": "genap", "class_name": C})
        assert p.status_code == 200
        t = pdf_text(p.content)[1][0]
        assert "NILAI AKADEMIK" in t and "Matematika" in t  # template lists subjects even without grades

    def test_invalid_semester(self, ctx):
        r = requests.get(f"{API}/report/pdf", headers=ctx["wali"], params={"semester": "x", "class_name": C})
        assert r.status_code == 422


# --- Leger ---
class TestLeger:
    def test_leger_json(self, ctx):
        r = requests.get(f"{API}/leger", headers=ctx["wali"], params={"semester": "ganjil", "class_name": C})
        assert r.status_code == 200
        d = r.json()
        assert [s["subject"] for s in d["subjects"]] == ["Matematika", "Prakarya"]
        assert [c["label"] for c in d["subjects"][0]["columns"]] == ["F1", "F2", "S1"]
        assert len(d["students"]) == 3

    def test_leger_xlsx(self, ctx):
        r = requests.get(f"{API}/leger/export", headers=ctx["admin"], params={"semester": "ganjil", "class_name": C})
        assert r.status_code == 200
        assert "spreadsheetml" in r.headers["content-type"]
        ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
        assert [ws.cell(3, c).value for c in (1, 2, 3, 4, 7)] == ["No", "NISN", "Nama Murid", "Matematika", "Prakarya"]
        assert [ws.cell(4, c).value for c in range(4, 9)] == ["F1", "F2", "S1", "F1", "S1"]
        merged = {str(m) for m in ws.merged_cells.ranges}
        assert "D3:F3" in merged and "G3:H3" in merged
        assert ws.cell(5, 3).value == "TEST_Ani" and ws.cell(5, 2).value == "TEST880001"
        assert ws.cell(5, 4).value == 80 and isinstance(ws.cell(5, 4).value, (int, float))
        assert ws.cell(6, 4).value == 75.5
        assert ws.cell(6, 5).value == "-"

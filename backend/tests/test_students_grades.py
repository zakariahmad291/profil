"""Iteration 3: Students (admin) and Grades (teacher) API tests."""
import io
import os
import pytest
import requests
import openpyxl
from pymongo import MongoClient

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE}/api"
USERNAME, PASSWORD, ADMIN_PIN, YEAR = "guru37JUARA", "@123Smp37", "012569", "2026-2027"
HEADERS = ["No", "Nama Lengkap", "Jenis Kelamin", "Agama", "NISN", "Kelas"]
_db = MongoClient("mongodb://localhost:27017")["test_database"]


def _cleanup():
    _db.login_attempts.delete_many({})
    _db.students.delete_many({"name": {"$regex": "^TEST_"}})
    _db.assessments.delete_many({"description": {"$regex": "^TEST_"}})
    for t in list(_db.teachers.find({"name": {"$regex": "^TEST_"}})):
        _db.assignments.delete_many({"teacher_id": str(t["_id"])})
        _db.teachers.delete_one({"_id": t["_id"]})


@pytest.fixture(scope="module", autouse=True)
def _cleanup_mod():
    _cleanup()
    yield
    _cleanup()


@pytest.fixture(scope="module")
def sess():
    r = requests.post(f"{API}/auth/login", json={"username": USERNAME, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return {"X-Session-Token": r.json()["session_token"]}


def _verify(sess, pid, pin, year=YEAR):
    r = requests.post(f"{API}/profiles/{pid}/verify", json={"pin": pin, "year": year}, headers=sess)
    assert r.status_code == 200, r.text
    return {**sess, "X-Profile-Token": r.json()["profile_token"]}


@pytest.fixture(scope="module")
def admin(sess):
    return _verify(sess, "admin", ADMIN_PIN)


@pytest.fixture(scope="module")
def teacher(sess):
    r = requests.post(f"{API}/profiles", headers=sess, json={
        "name": "TEST_GradeTeacher", "nip": "TESTNIP_GR1", "pin": "246810", "year": YEAR,
        "teaching": [{"subject": "Matematika", "classes": ["7A", "7B"]}], "is_homeroom": False})
    assert r.status_code == 200, r.text
    return _verify(sess, r.json()["id"], "246810")


def _xlsx(rows, headers=HEADERS):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(headers)
    for r in rows:
        ws.append(r)
    b = io.BytesIO()
    wb.save(b)
    b.seek(0)
    return b


def _upload(admin, buf, name="d.xlsx"):
    return requests.post(f"{API}/admin/students/upload", headers=admin,
                         files={"file": (name, buf, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})


# --- Students: template/upload ---
class TestStudents:
    def test_template(self, admin):
        r = requests.get(f"{API}/admin/students/template", headers=admin)
        assert r.status_code == 200
        ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
        assert [c.value for c in ws[1]] == HEADERS
        assert ws.max_row == 1

    def test_upload_and_reupload(self, admin):
        rows = [[1, "TEST_Andi", "L", "Islam", "9900001", "7a"],
                [2, "TEST_Budi", "Perempuan", "Kristen", "9900002", "7A"],
                [3, "TEST_Bad", "X", "Islam", "9900003", "7A"],
                [4, "TEST_BadCls", "L", "Islam", "9900004", "99Z"]]
        r = _upload(admin, _xlsx(rows))
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["inserted"] == 2 and d["updated"] == 0 and len(d["errors"]) == 2
        lst = requests.get(f"{API}/admin/students", params={"class_name": "7A"}, headers=admin).json()
        names = {s["name"]: s for s in lst}
        assert "TEST_Andi" in names and names["TEST_Andi"]["class_name"] == "7A"
        assert names["TEST_Budi"]["gender"] == "P"
        # re-upload same NISN -> update
        r = _upload(admin, _xlsx([[1, "TEST_Andi Updated", "L", "Islam", "9900001", "7A"]]))
        assert r.json()["inserted"] == 0 and r.json()["updated"] == 1
        assert _db.students.count_documents({"nisn": "9900001", "year": YEAR}) == 1
        assert _db.students.find_one({"nisn": "9900001"})["name"] == "TEST_Andi Updated"

    def test_upload_wrong_header(self, admin):
        r = _upload(admin, _xlsx([[1, "TEST_X", "L", "Islam", "1", "7A"]], headers=["A", "B", "C", "D", "E", "F"]))
        assert r.status_code == 400

    def test_upload_non_xlsx(self, admin):
        r = requests.post(f"{API}/admin/students/upload", headers=admin, files={"file": ("a.csv", b"x", "text/csv")})
        assert r.status_code == 400

    def test_crud_and_dup(self, admin):
        r = requests.post(f"{API}/admin/students", headers=admin, json={
            "name": "TEST_Manual", "gender": "L", "religion": "Islam", "nisn": "9900010", "class_name": "7b"})
        assert r.status_code == 200, r.text
        s = r.json()
        assert s["class_name"] == "7B" and s["no"] >= 1
        dup = requests.post(f"{API}/admin/students", headers=admin, json={
            "name": "TEST_Dup", "gender": "L", "religion": "Islam", "nisn": "9900010", "class_name": "7B"})
        assert dup.status_code == 400
        bad = requests.post(f"{API}/admin/students", headers=admin, json={
            "name": "TEST_Bad", "gender": "Z", "religion": "Islam", "nisn": "9900011", "class_name": "7B"})
        assert bad.status_code == 400
        e = requests.put(f"{API}/admin/students/{s['id']}", headers=admin, json={
            "name": "TEST_Manual2", "gender": "P", "religion": "Hindu", "nisn": "9900010", "class_name": "8A"})
        assert e.status_code == 200, e.text
        assert e.json()["class_name"] == "8A" and e.json()["name"] == "TEST_Manual2"
        lst = requests.get(f"{API}/admin/students", params={"class_name": "8A"}, headers=admin).json()
        assert any(x["id"] == s["id"] for x in lst)
        summ = requests.get(f"{API}/admin/students/summary", headers=admin).json()
        assert summ.get("8A", 0) >= 1
        dl = requests.delete(f"{API}/admin/students/{s['id']}", headers=admin)
        assert dl.status_code == 200
        assert requests.put(f"{API}/admin/students/{s['id']}", headers=admin, json={
            "name": "TEST_x", "gender": "P", "religion": "Hindu", "nisn": "9900010", "class_name": "8A"}).status_code == 404

    def test_year_scope(self, sess, admin):
        years = requests.get(f"{API}/academic-years", headers=sess).json()
        other = [y["id"] for y in years if y["id"] != YEAR]
        if not other:
            pytest.skip("only one year")
        adm2 = _verify(sess, "admin", ADMIN_PIN, other[0])
        lst = requests.get(f"{API}/admin/students", params={"class_name": "7A"}, headers=adm2).json()
        assert not any(x["nisn"] == "9900001" for x in lst)

    def test_teacher_forbidden_admin(self, teacher):
        assert requests.get(f"{API}/admin/students", headers=teacher).status_code == 403


# --- Grades ---
class TestGrades:
    def test_no_students_400(self, teacher):
        _db.students.delete_many({"year": YEAR, "class_name": "7B", "name": {"$regex": "^TEST_"}})
        if _db.students.find_one({"year": YEAR, "class_name": "7B"}):
            pytest.skip("7B has real students")
        r = requests.post(f"{API}/grades/assessments", headers=teacher, json={
            "semester": "ganjil", "subject": "Matematika", "class_name": "7B", "type": "formatif", "description": "TEST_x"})
        assert r.status_code == 400
        sh = requests.get(f"{API}/grades/sheet", headers=teacher,
                          params={"semester": "ganjil", "subject": "Matematika", "class_name": "7B"})
        assert sh.status_code == 200 and sh.json()["students"] == []

    def test_forbidden_other_combo(self, teacher):
        r = requests.get(f"{API}/grades/sheet", headers=teacher,
                         params={"semester": "ganjil", "subject": "Matematika", "class_name": "8A"})
        assert r.status_code == 403
        r = requests.post(f"{API}/grades/assessments", headers=teacher, json={
            "semester": "ganjil", "subject": "Informatika", "class_name": "7A", "type": "formatif", "description": "TEST_x"})
        assert r.status_code == 403

    def test_labels_scores_renumber(self, teacher):
        def mk(t, sem="ganjil", d="TEST_a"):
            r = requests.post(f"{API}/grades/assessments", headers=teacher, json={
                "semester": sem, "subject": "Matematika", "class_name": "7A", "type": t, "description": d})
            assert r.status_code == 200, r.text
            return r.json()
        f1, f2, s1 = mk("formatif", d="TEST_Bab1"), mk("formatif", d="TEST_Bab2"), mk("sumatif")
        g1 = mk("formatif", sem="genap")
        assert (f1["label"], f2["label"], s1["label"], g1["label"]) == ("F1", "F2", "S1", "F1")
        sh = requests.get(f"{API}/grades/sheet", headers=teacher,
                          params={"semester": "ganjil", "subject": "Matematika", "class_name": "7A"}).json()
        st = sh["students"]
        assert len(st) >= 2
        ids = [s["id"] for s in st]
        # scores
        bad = requests.put(f"{API}/grades/assessments/{f2['id']}", headers=teacher, json={"scores": {ids[0]: "150"}})
        assert bad.status_code == 400
        bad2 = requests.put(f"{API}/grades/assessments/{f2['id']}", headers=teacher, json={"scores": {ids[0]: "1a"}})
        assert bad2.status_code == 400
        ok = requests.put(f"{API}/grades/assessments/{f2['id']}", headers=teacher,
                          json={"scores": {ids[0]: "85", ids[1]: "-"}, "description": "TEST_Bab2 edit"})
        assert ok.status_code == 200, ok.text
        assert ok.json()["scores"] == {ids[0]: "85", ids[1]: "-"}
        assert ok.json()["description"] == "TEST_Bab2 edit"
        # delete F1 -> F2 becomes F1
        assert requests.delete(f"{API}/grades/assessments/{f1['id']}", headers=teacher).status_code == 200
        sh = requests.get(f"{API}/grades/sheet", headers=teacher,
                          params={"semester": "ganjil", "subject": "Matematika", "class_name": "7A"}).json()
        a = {x["id"]: x for x in sh["assessments"]}
        assert a[f2["id"]]["label"] == "F1" and a[f2["id"]]["scores"][ids[0]] == "85"
        nxt = mk("formatif", d="TEST_Bab3")
        assert nxt["label"] == "F2"

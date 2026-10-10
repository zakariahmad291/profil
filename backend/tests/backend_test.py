"""Backend API tests for SMPN 37 Jakarta profile app."""
import os
import time
import pytest
import requests
from pymongo import MongoClient

BASE = os.environ.get("REACT_APP_BACKEND_URL", "https://smpn37-profil.preview.emergentagent.com").rstrip("/")
API = f"{BASE}/api"
USERNAME = "guru37JUARA"
PASSWORD = "@123Smp37"
ADMIN_PIN = "012569"
YEAR = "2026-2027"

# --- Mongo cleanup (local - acceptable because test_database is local)
_mongo = MongoClient("mongodb://localhost:27017")
_db = _mongo["test_database"]


def _clear_lockouts():
    _db.login_attempts.delete_many({})


def _cleanup_test_teachers():
    for t in list(_db.teachers.find({"name": {"$regex": "^TEST_"}})):
        _db.assignments.delete_many({"teacher_id": str(t["_id"])})
        _db.teachers.delete_one({"_id": t["_id"]})
    _db.master.delete_many({"name": {"$regex": "^TEST_"}})


@pytest.fixture(scope="session", autouse=True)
def _global_cleanup():
    _clear_lockouts()
    _cleanup_test_teachers()
    yield
    _clear_lockouts()
    _cleanup_test_teachers()


@pytest.fixture
def session_token():
    _clear_lockouts()
    r = requests.post(f"{API}/auth/login", json={"username": USERNAME, "password": PASSWORD})
    assert r.status_code == 200, r.text
    return r.json()["session_token"]


@pytest.fixture
def sess_headers(session_token):
    return {"X-Session-Token": session_token}


@pytest.fixture
def admin_headers(sess_headers):
    r = requests.post(f"{API}/profiles/admin/verify",
                      json={"pin": ADMIN_PIN, "year": YEAR}, headers=sess_headers)
    assert r.status_code == 200, r.text
    return {**sess_headers, "X-Profile-Token": r.json()["profile_token"]}


# ===== Auth =====
class TestAuth:
    def test_login_success(self):
        _clear_lockouts()
        r = requests.post(f"{API}/auth/login", json={"username": USERNAME, "password": PASSWORD})
        assert r.status_code == 200
        d = r.json()
        assert d["username"] == USERNAME
        assert isinstance(d["session_token"], str) and len(d["session_token"]) > 20

    def test_login_wrong_password_401(self):
        _clear_lockouts()
        r = requests.post(f"{API}/auth/login", json={"username": USERNAME, "password": "wrong"})
        assert r.status_code == 401
        assert "salah" in r.json()["detail"].lower()
        _clear_lockouts()

    def test_me_requires_session(self):
        r = requests.get(f"{API}/auth/me")
        assert r.status_code == 401

    def test_me_with_token(self, sess_headers):
        r = requests.get(f"{API}/auth/me", headers=sess_headers)
        assert r.status_code == 200
        assert r.json()["username"] == USERNAME


# ===== Academic years =====
class TestYears:
    def test_years_requires_auth(self):
        assert requests.get(f"{API}/academic-years").status_code == 401

    def test_years_contains_2026_2027(self, sess_headers):
        r = requests.get(f"{API}/academic-years", headers=sess_headers)
        assert r.status_code == 200
        years = r.json()
        ids = [y["id"] for y in years]
        assert "2026-2027" in ids
        active = [y for y in years if y["active"]]
        assert len(active) == 1 and active[0]["id"] == "2026-2027"


# ===== Master =====
class TestMaster:
    def test_master_seeded(self, sess_headers):
        r = requests.get(f"{API}/master", headers=sess_headers)
        assert r.status_code == 200
        d = r.json()
        names = [c["name"] for c in d["classes"]]
        subs = [s["name"] for s in d["subjects"]]
        # Seeded 7A-9H (24) and 10 default subjects (plus any extras from previous runs)
        assert "7A" in names and "9H" in names
        assert "Matematika" in subs
        assert len([n for n in names if n[0] in "789"]) >= 24
        assert len(subs) >= 10


# ===== Profiles / Admin =====
class TestProfileAndAdmin:
    def _create(self, sess_headers, suffix="A", nip=None, is_homeroom=False, homeroom_class="7A"):
        payload = {
            "name": f"TEST_Teacher_{suffix}",
            "nip": nip or f"9999{suffix}00001",
            "pin": "123456",
            "year": YEAR,
            "subjects": ["Matematika"],
            "classes": ["7A", "7B"],
            "is_homeroom": is_homeroom,
            "homeroom_class": homeroom_class if is_homeroom else None,
        }
        return requests.post(f"{API}/profiles", json=payload, headers=sess_headers)

    def test_admin_pin_verify(self, sess_headers):
        _clear_lockouts()
        r = requests.post(f"{API}/profiles/admin/verify",
                          json={"pin": ADMIN_PIN, "year": YEAR}, headers=sess_headers)
        assert r.status_code == 200
        assert r.json()["role"] == "admin"

    def test_admin_wrong_pin_401(self, sess_headers):
        _clear_lockouts()
        r = requests.post(f"{API}/profiles/admin/verify",
                          json={"pin": "000000", "year": YEAR}, headers=sess_headers)
        assert r.status_code == 401
        assert "PIN salah" in r.json()["detail"]
        _clear_lockouts()

    def test_create_profile_validations(self, sess_headers):
        # bad pin
        payload = {"name": "TEST_X", "nip": "1111", "pin": "12", "year": YEAR,
                   "subjects": ["Matematika"], "classes": ["7A"], "is_homeroom": False}
        r = requests.post(f"{API}/profiles", json=payload, headers=sess_headers)
        assert r.status_code == 400 and "6 digit" in r.json()["detail"]

        # no subjects
        payload2 = {**payload, "pin": "123456", "subjects": []}
        r = requests.post(f"{API}/profiles", json=payload2, headers=sess_headers)
        assert r.status_code == 400 and "mata pelajaran" in r.json()["detail"].lower()

        # no classes
        payload3 = {**payload, "pin": "123456", "classes": []}
        r = requests.post(f"{API}/profiles", json=payload3, headers=sess_headers)
        assert r.status_code == 400 and "kelas" in r.json()["detail"].lower()

        # homeroom without class
        payload4 = {**payload, "pin": "123456", "is_homeroom": True, "homeroom_class": None}
        r = requests.post(f"{API}/profiles", json=payload4, headers=sess_headers)
        assert r.status_code == 400

    def test_create_duplicate_nip(self, sess_headers):
        r1 = self._create(sess_headers, suffix="DUP1", nip="TESTNIP_DUP")
        assert r1.status_code == 200, r1.text
        r2 = self._create(sess_headers, suffix="DUP2", nip="TESTNIP_DUP")
        assert r2.status_code == 400 and "NIP" in r2.json()["detail"]

    def test_create_and_verify_pin_and_me(self, sess_headers):
        r = self._create(sess_headers, suffix="VER", nip="TESTNIP_VER")
        assert r.status_code == 200, r.text
        tid = r.json()["id"]
        assert r.json()["assignment"]["subjects"] == ["Matematika"]

        _clear_lockouts()
        # wrong pin
        r_bad = requests.post(f"{API}/profiles/{tid}/verify",
                              json={"pin": "000000", "year": YEAR}, headers=sess_headers)
        assert r_bad.status_code == 401

        # correct
        r_ok = requests.post(f"{API}/profiles/{tid}/verify",
                             json={"pin": "123456", "year": YEAR}, headers=sess_headers)
        assert r_ok.status_code == 200
        pt = r_ok.json()["profile_token"]

        # profile/me
        r_me = requests.get(f"{API}/profile/me",
                            headers={**sess_headers, "X-Profile-Token": pt})
        assert r_me.status_code == 200
        d = r_me.json()
        assert d["role"] == "teacher" and d["name"].startswith("TEST_")

    def test_homeroom_conflict(self, sess_headers):
        r1 = self._create(sess_headers, suffix="HR1", nip="TESTNIP_HR1",
                          is_homeroom=True, homeroom_class="8A")
        assert r1.status_code == 200, r1.text
        r2 = self._create(sess_headers, suffix="HR2", nip="TESTNIP_HR2",
                          is_homeroom=True, homeroom_class="8A")
        assert r2.status_code == 400
        assert "wali" in r2.json()["detail"].lower() or "sudah" in r2.json()["detail"].lower()

    def test_teacher_cannot_access_admin(self, sess_headers):
        r = self._create(sess_headers, suffix="NOADM", nip="TESTNIP_NOADM")
        assert r.status_code == 200
        tid = r.json()["id"]
        rv = requests.post(f"{API}/profiles/{tid}/verify",
                           json={"pin": "123456", "year": YEAR}, headers=sess_headers)
        pt = rv.json()["profile_token"]
        headers = {**sess_headers, "X-Profile-Token": pt}
        r_adm = requests.get(f"{API}/admin/teachers?year={YEAR}", headers=headers)
        assert r_adm.status_code == 403

    def test_admin_list_teachers_shows_pin(self, admin_headers):
        r = requests.get(f"{API}/admin/teachers?year={YEAR}", headers=admin_headers)
        assert r.status_code == 200
        teachers = r.json()
        assert all("pin" in t for t in teachers)
        test_teachers = [t for t in teachers if t["name"].startswith("TEST_")]
        assert len(test_teachers) >= 1
        assert any(t["pin"] == "123456" for t in test_teachers)

    def test_admin_reset_pin(self, admin_headers, sess_headers):
        r_c = self._create(sess_headers, suffix="RST", nip="TESTNIP_RST")
        tid = r_c.json()["id"]
        # custom pin
        r = requests.post(f"{API}/admin/teachers/{tid}/reset-pin",
                          json={"new_pin": "654321"}, headers=admin_headers)
        assert r.status_code == 200 and r.json()["pin"] == "654321"
        # old fails, new works
        _clear_lockouts()
        r_old = requests.post(f"{API}/profiles/{tid}/verify",
                              json={"pin": "123456", "year": YEAR}, headers=sess_headers)
        assert r_old.status_code == 401
        r_new = requests.post(f"{API}/profiles/{tid}/verify",
                              json={"pin": "654321", "year": YEAR}, headers=sess_headers)
        assert r_new.status_code == 200
        # random
        r_rand = requests.post(f"{API}/admin/teachers/{tid}/reset-pin",
                               json={}, headers=admin_headers)
        assert r_rand.status_code == 200
        new_pin = r_rand.json()["pin"]
        assert len(new_pin) == 6 and new_pin.isdigit()

    def test_admin_edit_and_delete_teacher(self, admin_headers, sess_headers):
        r_c = self._create(sess_headers, suffix="EDL", nip="TESTNIP_EDL")
        tid = r_c.json()["id"]
        upd = {"name": "TEST_Teacher_EDL_renamed", "nip": "TESTNIP_EDL",
               "year": YEAR, "subjects": ["Matematika", "Bahasa Indonesia"],
               "classes": ["9A"], "is_homeroom": True, "homeroom_class": "9A"}
        r = requests.put(f"{API}/admin/teachers/{tid}", json=upd, headers=admin_headers)
        assert r.status_code == 200
        assert r.json()["name"].endswith("renamed")
        assert set(r.json()["assignment"]["subjects"]) == {"Matematika", "Bahasa Indonesia"}
        # delete
        r_del = requests.delete(f"{API}/admin/teachers/{tid}", headers=admin_headers)
        assert r_del.status_code == 200
        # verify gone
        r_list = requests.get(f"{API}/admin/teachers?year={YEAR}", headers=admin_headers)
        assert not any(t["id"] == tid for t in r_list.json())


# ===== Admin master (classes/subjects) =====
class TestAdminMaster:
    def test_add_edit_delete_class(self, admin_headers):
        # add
        r = requests.post(f"{API}/admin/classes", json={"name": "TEST_CLS_1"}, headers=admin_headers)
        assert r.status_code == 200
        cid = r.json()["id"]
        # duplicate
        r_dup = requests.post(f"{API}/admin/classes", json={"name": "TEST_CLS_1"}, headers=admin_headers)
        assert r_dup.status_code == 400
        # edit
        r_e = requests.put(f"{API}/admin/classes/{cid}", json={"name": "TEST_CLS_1R"}, headers=admin_headers)
        assert r_e.status_code == 200 and r_e.json()["name"] == "TEST_CLS_1R"
        # delete
        r_d = requests.delete(f"{API}/admin/classes/{cid}", headers=admin_headers)
        assert r_d.status_code == 200

    def test_delete_in_use_blocked_and_rename_propagates(self, admin_headers, sess_headers):
        # add a subject
        r = requests.post(f"{API}/admin/subjects", json={"name": "TEST_SUBJ_X"}, headers=admin_headers)
        sid = r.json()["id"]
        # create a teacher using it
        payload = {"name": "TEST_PropTeacher", "nip": "TESTNIP_PROP", "pin": "123456",
                   "year": YEAR, "subjects": ["TEST_SUBJ_X"], "classes": ["7A"],
                   "is_homeroom": False, "homeroom_class": None}
        rt = requests.post(f"{API}/profiles", json=payload, headers=sess_headers)
        assert rt.status_code == 200, rt.text
        tid = rt.json()["id"]
        # delete should be blocked
        r_del = requests.delete(f"{API}/admin/subjects/{sid}", headers=admin_headers)
        assert r_del.status_code == 400
        # rename propagates
        r_up = requests.put(f"{API}/admin/subjects/{sid}", json={"name": "TEST_SUBJ_Y"}, headers=admin_headers)
        assert r_up.status_code == 200
        # verify assignment reflects new name
        r_adm = requests.get(f"{API}/admin/teachers?year={YEAR}", headers=admin_headers)
        tt = next(t for t in r_adm.json() if t["id"] == tid)
        assert "TEST_SUBJ_Y" in tt["assignment"]["subjects"]
        # cleanup: delete teacher then subject
        requests.delete(f"{API}/admin/teachers/{tid}", headers=admin_headers)
        requests.delete(f"{API}/admin/subjects/{sid}", headers=admin_headers)

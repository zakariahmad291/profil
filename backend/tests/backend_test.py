"""Backend API tests for SMPN 37 Jakarta profile app (iteration 2: per-subject classes)."""
import os
import pytest
import requests
from pymongo import MongoClient

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
API = f"{BASE}/api"
USERNAME = "guru37JUARA"
PASSWORD = "@123Smp37"
ADMIN_PIN = "012569"
YEAR = "2026-2027"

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


def _payload(suffix="A", nip=None, teaching=None, is_homeroom=False, homeroom_class=None, pin="123456"):
    return {
        "name": f"TEST_Teacher_{suffix}",
        "nip": nip or f"TESTNIP_{suffix}",
        "pin": pin,
        "year": YEAR,
        "teaching": teaching if teaching is not None else [{"subject": "Matematika", "classes": ["7A", "7B"]}],
        "is_homeroom": is_homeroom,
        "homeroom_class": homeroom_class,
    }


# ===== Auth =====
class TestAuth:
    def test_login_success(self):
        _clear_lockouts()
        r = requests.post(f"{API}/auth/login", json={"username": USERNAME, "password": PASSWORD})
        assert r.status_code == 200
        assert r.json()["username"] == USERNAME

    def test_login_wrong_password_401(self):
        _clear_lockouts()
        r = requests.post(f"{API}/auth/login", json={"username": USERNAME, "password": "wrong"})
        assert r.status_code == 401
        _clear_lockouts()

    def test_me_requires_session(self):
        assert requests.get(f"{API}/auth/me").status_code == 401

    def test_me_with_token(self, sess_headers):
        r = requests.get(f"{API}/auth/me", headers=sess_headers)
        assert r.status_code == 200
        assert r.json()["username"] == USERNAME


# ===== Years / Master =====
class TestYearsMaster:
    def test_years(self, sess_headers):
        r = requests.get(f"{API}/academic-years", headers=sess_headers)
        assert r.status_code == 200
        ids = [y["id"] for y in r.json()]
        assert "2026-2027" in ids

    def test_master(self, sess_headers):
        r = requests.get(f"{API}/master", headers=sess_headers)
        assert r.status_code == 200
        d = r.json()
        assert any(c["name"] == "7A" for c in d["classes"])
        assert any(s["name"] == "Matematika" for s in d["subjects"])


# ===== Admin PIN =====
class TestAdminVerify:
    def test_admin_ok(self, sess_headers):
        _clear_lockouts()
        r = requests.post(f"{API}/profiles/admin/verify",
                          json={"pin": ADMIN_PIN, "year": YEAR}, headers=sess_headers)
        assert r.status_code == 200
        assert r.json()["role"] == "admin"

    def test_admin_wrong(self, sess_headers):
        _clear_lockouts()
        r = requests.post(f"{API}/profiles/admin/verify",
                          json={"pin": "000000", "year": YEAR}, headers=sess_headers)
        assert r.status_code == 401
        _clear_lockouts()


# ===== New teaching schema validations =====
class TestTeachingValidation:
    def test_empty_teaching_rejected(self, sess_headers):
        r = requests.post(f"{API}/profiles", json=_payload("EMP", teaching=[]), headers=sess_headers)
        assert r.status_code == 400
        assert "minimal 1" in r.json()["detail"].lower()

    def test_duplicate_subject_rejected(self, sess_headers):
        teaching = [
            {"subject": "Matematika", "classes": ["7A"]},
            {"subject": "Matematika", "classes": ["7B"]},
        ]
        r = requests.post(f"{API}/profiles", json=_payload("DUPSUB", teaching=teaching), headers=sess_headers)
        assert r.status_code == 400
        assert "lebih dari sekali" in r.json()["detail"]

    def test_empty_classes_rejected(self, sess_headers):
        teaching = [{"subject": "Matematika", "classes": []}]
        r = requests.post(f"{API}/profiles", json=_payload("NOCLS", teaching=teaching), headers=sess_headers)
        assert r.status_code == 400
        assert "minimal 1 kelas" in r.json()["detail"].lower()

    def test_invalid_subject_rejected(self, sess_headers):
        teaching = [{"subject": "NotARealSubject_XYZ", "classes": ["7A"]}]
        r = requests.post(f"{API}/profiles", json=_payload("BADSUB", teaching=teaching), headers=sess_headers)
        assert r.status_code == 400

    def test_invalid_class_rejected(self, sess_headers):
        teaching = [{"subject": "Matematika", "classes": ["ZZZ"]}]
        r = requests.post(f"{API}/profiles", json=_payload("BADCLS", teaching=teaching), headers=sess_headers)
        assert r.status_code == 400

    def test_bad_pin_rejected(self, sess_headers):
        r = requests.post(f"{API}/profiles", json=_payload("BADPIN", pin="12"), headers=sess_headers)
        assert r.status_code == 400

    def test_homeroom_without_class_rejected(self, sess_headers):
        r = requests.post(f"{API}/profiles",
                          json=_payload("HRNOCLS", is_homeroom=True, homeroom_class=None),
                          headers=sess_headers)
        assert r.status_code == 400


# ===== Create / assignment response shape =====
class TestCreateAssignment:
    def test_create_returns_teaching_and_derived(self, sess_headers):
        teaching = [
            {"subject": "Matematika", "classes": ["8H", "8G"]},  # unsorted on input
            {"subject": "Informatika", "classes": ["7A", "7B"]},
        ]
        r = requests.post(f"{API}/profiles",
                          json=_payload("CREA", nip="TESTNIP_CREA", teaching=teaching),
                          headers=sess_headers)
        assert r.status_code == 200, r.text
        a = r.json()["assignment"]
        # teaching is sorted per class order and includes both subjects
        subs = {t["subject"]: t["classes"] for t in a["teaching"]}
        assert set(subs) == {"Matematika", "Informatika"}
        assert subs["Matematika"] == ["8G", "8H"]  # sorted by master order
        assert subs["Informatika"] == ["7A", "7B"]
        # derived
        assert set(a["subjects"]) == {"Matematika", "Informatika"}
        assert set(a["classes"]) == {"8G", "8H", "7A", "7B"}
        # classes should be ordered by master
        assert a["classes"].index("7A") < a["classes"].index("8G")

    def test_create_and_pin_verify_profile_me(self, sess_headers):
        r = requests.post(f"{API}/profiles",
                          json=_payload("PV", nip="TESTNIP_PV"), headers=sess_headers)
        assert r.status_code == 200
        tid = r.json()["id"]
        _clear_lockouts()
        rv = requests.post(f"{API}/profiles/{tid}/verify",
                           json={"pin": "123456", "year": YEAR}, headers=sess_headers)
        assert rv.status_code == 200
        pt = rv.json()["profile_token"]
        rme = requests.get(f"{API}/profile/me", headers={**sess_headers, "X-Profile-Token": pt})
        assert rme.status_code == 200
        d = rme.json()
        assert d["role"] == "teacher"
        assert d["assignment"]["teaching"][0]["subject"] == "Matematika"


# ===== Edit via /profile/me =====
class TestEditProfileMe:
    def test_edit_updates_teaching(self, sess_headers):
        rc = requests.post(f"{API}/profiles",
                           json=_payload("EDM", nip="TESTNIP_EDM"), headers=sess_headers)
        tid = rc.json()["id"]
        _clear_lockouts()
        rv = requests.post(f"{API}/profiles/{tid}/verify",
                           json={"pin": "123456", "year": YEAR}, headers=sess_headers)
        pt = rv.json()["profile_token"]
        h = {**sess_headers, "X-Profile-Token": pt}
        new_teaching = [
            {"subject": "Bahasa Indonesia", "classes": ["9A", "9B"]},
            {"subject": "Matematika", "classes": ["7C"]},
        ]
        upd = {
            "name": "TEST_Teacher_EDM",
            "nip": "TESTNIP_EDM",
            "year": YEAR,
            "teaching": new_teaching,
            "is_homeroom": False,
            "homeroom_class": None,
        }
        r = requests.put(f"{API}/profile/me", json=upd, headers=h)
        assert r.status_code == 200, r.text
        a = r.json()["assignment"]
        assert set(a["subjects"]) == {"Bahasa Indonesia", "Matematika"}
        assert set(a["classes"]) == {"9A", "9B", "7C"}


# ===== Admin flows =====
class TestAdmin:
    def test_list_shows_teaching(self, admin_headers, sess_headers):
        rc = requests.post(f"{API}/profiles",
                           json=_payload("LST", nip="TESTNIP_LST",
                                         teaching=[{"subject": "Informatika", "classes": ["7A"]}]),
                           headers=sess_headers)
        tid = rc.json()["id"]
        r = requests.get(f"{API}/admin/teachers?year={YEAR}", headers=admin_headers)
        assert r.status_code == 200
        t = next(x for x in r.json() if x["id"] == tid)
        assert t["assignment"]["teaching"][0]["subject"] == "Informatika"
        assert t["pin"] == "123456"

    def test_admin_edit_with_new_teaching(self, admin_headers, sess_headers):
        rc = requests.post(f"{API}/profiles",
                           json=_payload("AED", nip="TESTNIP_AED"), headers=sess_headers)
        tid = rc.json()["id"]
        upd = {
            "name": "TEST_Teacher_AED_renamed",
            "nip": "TESTNIP_AED",
            "year": YEAR,
            "teaching": [
                {"subject": "Matematika", "classes": ["9A"]},
                {"subject": "Bahasa Indonesia", "classes": ["9A", "9B"]},
            ],
            "is_homeroom": True,
            "homeroom_class": "9A",
        }
        r = requests.put(f"{API}/admin/teachers/{tid}", json=upd, headers=admin_headers)
        assert r.status_code == 200, r.text
        a = r.json()["assignment"]
        assert a["is_homeroom"] is True
        assert a["homeroom_class"] == "9A"
        assert set(a["subjects"]) == {"Matematika", "Bahasa Indonesia"}

    def test_homeroom_conflict(self, admin_headers, sess_headers):
        r1 = requests.post(f"{API}/profiles",
                           json=_payload("HR1", nip="TESTNIP_HR1",
                                         is_homeroom=True, homeroom_class="8A"),
                           headers=sess_headers)
        assert r1.status_code == 200, r1.text
        r2 = requests.post(f"{API}/profiles",
                           json=_payload("HR2", nip="TESTNIP_HR2",
                                         is_homeroom=True, homeroom_class="8A"),
                           headers=sess_headers)
        assert r2.status_code == 400

    def test_duplicate_nip_rejected(self, sess_headers):
        r1 = requests.post(f"{API}/profiles", json=_payload("DN1", nip="TESTNIP_DN"), headers=sess_headers)
        assert r1.status_code == 200
        r2 = requests.post(f"{API}/profiles", json=_payload("DN2", nip="TESTNIP_DN"), headers=sess_headers)
        assert r2.status_code == 400

    def test_teacher_cannot_access_admin(self, sess_headers):
        rc = requests.post(f"{API}/profiles",
                           json=_payload("NOA", nip="TESTNIP_NOA"), headers=sess_headers)
        tid = rc.json()["id"]
        _clear_lockouts()
        rv = requests.post(f"{API}/profiles/{tid}/verify",
                           json={"pin": "123456", "year": YEAR}, headers=sess_headers)
        pt = rv.json()["profile_token"]
        r = requests.get(f"{API}/admin/teachers?year={YEAR}",
                         headers={**sess_headers, "X-Profile-Token": pt})
        assert r.status_code == 403

    def test_reset_pin(self, admin_headers, sess_headers):
        rc = requests.post(f"{API}/profiles",
                           json=_payload("RST", nip="TESTNIP_RST"), headers=sess_headers)
        tid = rc.json()["id"]
        r = requests.post(f"{API}/admin/teachers/{tid}/reset-pin",
                          json={"new_pin": "654321"}, headers=admin_headers)
        assert r.status_code == 200 and r.json()["pin"] == "654321"
        _clear_lockouts()
        rv = requests.post(f"{API}/profiles/{tid}/verify",
                           json={"pin": "654321", "year": YEAR}, headers=sess_headers)
        assert rv.status_code == 200


# ===== Rename propagation into teaching =====
class TestRenamePropagation:
    def test_rename_subject_propagates_into_teaching(self, admin_headers, sess_headers):
        # Add TEST_SUBJ_A
        r = requests.post(f"{API}/admin/subjects", json={"name": "TEST_SUBJ_A"}, headers=admin_headers)
        sid = r.json()["id"]
        rt = requests.post(f"{API}/profiles",
                           json=_payload("PRS", nip="TESTNIP_PRS",
                                         teaching=[{"subject": "TEST_SUBJ_A", "classes": ["7A"]}]),
                           headers=sess_headers)
        assert rt.status_code == 200, rt.text
        tid = rt.json()["id"]
        # rename
        ru = requests.put(f"{API}/admin/subjects/{sid}", json={"name": "TEST_SUBJ_B"}, headers=admin_headers)
        assert ru.status_code == 200
        # verify propagated
        rl = requests.get(f"{API}/admin/teachers?year={YEAR}", headers=admin_headers)
        t = next(x for x in rl.json() if x["id"] == tid)
        assert any(te["subject"] == "TEST_SUBJ_B" for te in t["assignment"]["teaching"])
        assert "TEST_SUBJ_B" in t["assignment"]["subjects"]
        # cleanup
        requests.delete(f"{API}/admin/teachers/{tid}", headers=admin_headers)
        requests.delete(f"{API}/admin/subjects/{sid}", headers=admin_headers)

    def test_rename_class_propagates_into_teaching(self, admin_headers, sess_headers):
        r = requests.post(f"{API}/admin/classes", json={"name": "TEST_CLS_A"}, headers=admin_headers)
        cid = r.json()["id"]
        rt = requests.post(f"{API}/profiles",
                           json=_payload("PRC", nip="TESTNIP_PRC",
                                         teaching=[{"subject": "Matematika", "classes": ["TEST_CLS_A"]}]),
                           headers=sess_headers)
        assert rt.status_code == 200, rt.text
        tid = rt.json()["id"]
        ru = requests.put(f"{API}/admin/classes/{cid}", json={"name": "TEST_CLS_B"}, headers=admin_headers)
        assert ru.status_code == 200
        rl = requests.get(f"{API}/admin/teachers?year={YEAR}", headers=admin_headers)
        t = next(x for x in rl.json() if x["id"] == tid)
        teach = next(te for te in t["assignment"]["teaching"] if te["subject"] == "Matematika")
        assert "TEST_CLS_B" in teach["classes"]
        assert "TEST_CLS_B" in t["assignment"]["classes"]
        # cleanup
        requests.delete(f"{API}/admin/teachers/{tid}", headers=admin_headers)
        requests.delete(f"{API}/admin/classes/{cid}", headers=admin_headers)

"""Seed/cleanup for Raport & Leger tests: TEST9Z class, TEST_ students, homeroom TEST_ teacher + non-homeroom TEST_ teacher,
assessments (Matematika F1,F2,S1 ; Prakarya F1,S1) with scores in semester ganjil.
Usage: python report_seed.py setup | cleanup"""
import os
import sys
import requests

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
YEAR = "2026-2027"
CLASS = "TEST9Z"
PIN = "135791"
WALI = ("TEST_WaliGuru", "TESTNIP_WALI5")
OTHER = ("TEST_OtherGuru", "TESTNIP_OTHER5")
STUDENTS = [("TEST_Ani", "P", "TEST880001"), ("TEST_Bima", "L", "TEST880002"), ("TEST_Citra", "P", "TEST880003")]


def session():
    r = requests.post(f"{API}/auth/login", json={"username": "guru37JUARA", "password": "@123Smp37"})
    r.raise_for_status()
    return r.json()["session_token"]


def admin_headers():
    s = session()
    p = requests.post(f"{API}/profiles/admin/verify", headers={"X-Session-Token": s}, json={"pin": "012569", "year": YEAR}).json()["profile_token"]
    return {"X-Session-Token": s, "X-Profile-Token": p}


def teacher_headers(tid):
    s = session()
    r = requests.post(f"{API}/profiles/{tid}/verify", headers={"X-Session-Token": s}, json={"pin": PIN, "year": YEAR})
    r.raise_for_status()
    return {"X-Session-Token": s, "X-Profile-Token": r.json()["profile_token"]}


def find_teacher(h, name):
    return next((t for t in requests.get(f"{API}/admin/teachers", params={"year": YEAR}, headers=h).json() if t["name"] == name), None)


def create_teacher(name, nip, homeroom):
    r = requests.post(f"{API}/profiles", headers={"X-Session-Token": session()}, json={
        "name": name, "nip": nip, "pin": PIN, "year": YEAR,
        "teaching": [{"subject": "Matematika", "classes": [CLASS]}, {"subject": "Prakarya", "classes": [CLASS]}],
        "is_homeroom": homeroom, "homeroom_class": CLASS if homeroom else None})
    assert r.status_code == 200, r.text
    return r.json()["id"]


def setup():
    h = admin_headers()
    m = requests.get(f"{API}/master", headers=h).json()
    if not any(c["name"] == CLASS for c in m["classes"]):
        assert requests.post(f"{API}/admin/classes", headers=h, json={"name": CLASS}).status_code == 200
    for name, g, nisn in STUDENTS:
        r = requests.post(f"{API}/admin/students", headers=h, json={"name": name, "gender": g, "religion": "Islam", "nisn": nisn, "class_name": CLASS})
        assert r.status_code == 200, r.text
    wali = create_teacher(*WALI, True)
    other = create_teacher(*OTHER, False)
    th = teacher_headers(wali)
    st = requests.get(f"{API}/grades/sheet", headers=th, params={"semester": "ganjil", "subject": "Matematika", "class_name": CLASS}).json()["students"]
    ids = [s["id"] for s in st]
    plan = [("Matematika", "formatif", "TEST_MF1", ["80", "75,5", ""]), ("Matematika", "formatif", "TEST_MF2", ["90", "-", "60"]),
            ("Matematika", "sumatif", "TEST_MS1", ["85", "70", "100"]),
            ("Prakarya", "formatif", "TEST_PF1", ["77", "88", "99"]), ("Prakarya", "sumatif", "TEST_PS1", ["66", "55", "44"])]
    for subj, kind, desc, vals in plan:
        a = requests.post(f"{API}/grades/assessments", headers=th, json={"semester": "ganjil", "subject": subj, "class_name": CLASS, "type": kind, "description": desc})
        assert a.status_code == 200, a.text
        r = requests.put(f"{API}/grades/assessments/{a.json()['id']}", headers=th, json={"scores": dict(zip(ids, vals))})
        assert r.status_code == 200, r.text
    return {"wali": wali, "other": other}


def cleanup():
    from pymongo import MongoClient
    db = MongoClient("mongodb://localhost:27017")["test_database"]
    n_a = db.assessments.delete_many({"class_name": CLASS}).deleted_count
    n_s = db.students.delete_many({"class_name": CLASS, "name": {"$regex": "^TEST_"}}).deleted_count
    n_r = db.report_selections.delete_many({"class_name": CLASS}).deleted_count
    db.report_notes.delete_many({"class_name": CLASS})
    h = admin_headers()
    for name, _ in (WALI, OTHER):
        t = find_teacher(h, name)
        if t:
            requests.delete(f"{API}/admin/teachers/{t['id']}", headers=h)
    cls = next((c for c in requests.get(f"{API}/master", headers=h).json()["classes"] if c["name"] == CLASS), None)
    if cls:
        print("del class", requests.delete(f"{API}/admin/classes/{cls['id']}", headers=h).status_code)
    print(f"cleanup: assessments={n_a} students={n_s} selections={n_r}")


if __name__ == "__main__":
    if sys.argv[1] == "setup":
        print(setup())
    else:
        cleanup()

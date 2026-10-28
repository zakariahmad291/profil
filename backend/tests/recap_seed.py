"""Seed/cleanup helpers for Rekap Nilai tests (TEST9Z class, TEST_ students, TEST_ teacher teaching Prakarya TEST9Z).
Usage: python recap_seed.py setup | cleanup"""
import os
import sys
import requests

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
YEAR = "2026-2027"
CLASS = "TEST9Z"
SUBJECT = "Prakarya"
PIN = "246802"
TEACHER = "TEST_RecapGuru"
NIP = "TESTNIP_RECAP4"
STUDENTS = [("TEST_Ani", "P", "TEST990001"), ("TEST_Bima", "L", "TEST990002"), ("TEST_Citra", "P", "TEST990003")]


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


def find_teacher(h):
    return next((t for t in requests.get(f"{API}/admin/teachers", params={"year": YEAR}, headers=h).json() if t["name"] == TEACHER), None)


def setup():
    h = admin_headers()
    m = requests.get(f"{API}/master", headers=h).json()
    if not any(c["name"] == CLASS for c in m["classes"]):
        assert requests.post(f"{API}/admin/classes", headers=h, json={"name": CLASS}).status_code == 200
    existing = {s["nisn"] for s in requests.get(f"{API}/admin/students", params={"class_name": CLASS}, headers=h).json()}
    for name, g, nisn in STUDENTS:
        if nisn not in existing:
            r = requests.post(f"{API}/admin/students", headers=h, json={"name": name, "gender": g, "religion": "Islam", "nisn": nisn, "class_name": CLASS})
            assert r.status_code == 200, r.text
    t = find_teacher(h)
    if not t:
        s = session()
        r = requests.post(f"{API}/profiles", headers={"X-Session-Token": s}, json={
            "name": TEACHER, "nip": NIP, "pin": PIN, "year": YEAR,
            "teaching": [{"subject": SUBJECT, "classes": [CLASS]}], "is_homeroom": False})
        assert r.status_code == 200, r.text
        t = r.json()
    return h, t["id"]


def cleanup():
    from pymongo import MongoClient
    db = MongoClient("mongodb://localhost:27017")["test_database"]
    n_a = db.assessments.delete_many({"class_name": CLASS}).deleted_count
    n_s = db.students.delete_many({"class_name": CLASS, "name": {"$regex": "^TEST_"}}).deleted_count
    h = admin_headers()
    t = find_teacher(h)
    if t:
        requests.delete(f"{API}/admin/teachers/{t['id']}", headers=h)
    cls = next((c for c in requests.get(f"{API}/master", headers=h).json()["classes"] if c["name"] == CLASS), None)
    if cls:
        print("del class", requests.delete(f"{API}/admin/classes/{cls['id']}", headers=h).status_code)
    print(f"cleanup: assessments={n_a} students={n_s} teacher={'yes' if t else 'no'}")


if __name__ == "__main__":
    if sys.argv[1] == "setup":
        print(setup()[1])
    else:
        cleanup()

"""UI seed for iteration 4: setup TEST9Z + teacher, F1,F2,S1 ganjil with scores."""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import requests
import recap_seed as rs

rs.cleanup()
admin, tid = rs.setup()
h = rs.teacher_headers(tid)
st = requests.get(f"{rs.API}/grades/sheet", headers=h, params={"semester": "ganjil", "subject": rs.SUBJECT, "class_name": rs.CLASS}).json()["students"]
ids = [s["id"] for s in st]
for kind, desc, vals in (("formatif", "TEST_F1", ["80", "75,5", ""]), ("formatif", "TEST_F2", ["90", "-", "60"]), ("sumatif", "TEST_S1", ["85", "70", "100"])):
    a = requests.post(f"{rs.API}/grades/assessments", headers=h, json={"semester": "ganjil", "subject": rs.SUBJECT, "class_name": rs.CLASS, "type": kind, "description": desc}).json()
    requests.put(f"{rs.API}/grades/assessments/{a['id']}", headers=h, json={"scores": dict(zip(ids, vals))})
print("teacher id", tid)

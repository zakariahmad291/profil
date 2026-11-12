"""Edge check: special chars (&, <) in settings break reportlab Paragraph? Run with report_seed data present."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import requests
import report_seed as rs
from pymongo import MongoClient

db = MongoClient("mongodb://localhost:27017")["test_database"]
db.report_settings.delete_many({})
rs.cleanup()
rs.setup()
h = rs.admin_headers()
for field, val in (("school_name", "SMP A & B"), ("address", "Jl. <Merdeka> 1"), ("principal_name", "Dr. X & Y")):
    requests.put(f"{rs.API}/admin/report/settings", headers=h, json={field: val})
    r = requests.get(f"{rs.API}/report/pdf", headers=h, params={"semester": "ganjil", "class_name": rs.CLASS})
    print(field, repr(val), r.status_code, r.text[:120] if r.status_code != 200 else "ok")
# date invalid
requests.put(f"{rs.API}/admin/report/settings", headers=h, json={"issue_date": "abc", "place": "Jakarta"})
r = requests.get(f"{rs.API}/report/pdf", headers=h, params={"semester": "ganjil", "class_name": rs.CLASS})
print("invalid date", r.status_code)
db.report_settings.delete_many({})
rs.cleanup()

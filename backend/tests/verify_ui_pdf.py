"""Post-UI check: verify UI-saved KKTP + notes appear in PDF, probe KKTP validation. Usage: python verify_ui_pdf.py"""
import pymupdf
import requests
import report_seed as rs

h = rs.admin_headers()
P = {"semester": "ganjil", "class_name": rs.CLASS}
cfg = requests.get(f"{rs.API}/report/config", headers=h, params=P).json()
print("notes:", cfg["notes"])
bima = next(s for s in cfg["students"] if s["name"] == "TEST_Bima")
r = requests.get(f"{rs.API}/report/pdf", headers=h, params={**P, "student_id": bima["id"]})
page = pymupdf.open(stream=r.content, filetype="pdf")[0]
t = page.get_text()
print("note in pdf:", "TEST_UI catatan Bima" in t)
words = page.get_text("words")
for subj in ("Matematika", "Inggris", "Informatika"):
    w = next(x for x in words if x[4] == subj)
    yc = (w[1] + w[3]) / 2
    print(subj, [x[4] for x in words if abs((x[1] + x[3]) / 2 - yc) < 3])
for lbl in ("Sakit", "Izin", "Alfa"):
    w = next(x for x in words if x[4] == lbl)
    yc = (w[1] + w[3]) / 2
    print(lbl, [x[4] for x in words if abs((x[1] + x[3]) / 2 - yc) < 3])
s = requests.get(f"{rs.API}/report/settings", headers=h).json()
s.pop("logo", None)
s["default_kktp"] = "abc"
print("non-numeric KKTP accepted?", requests.put(f"{rs.API}/admin/report/settings", headers=h, json=s).status_code)

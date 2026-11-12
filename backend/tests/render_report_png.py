"""Visual check helper: seed TEST9Z, add a note, render first raport page to PNG, cleanup. Usage: python render_report_png.py [setup-only]"""
import sys
import pymupdf
import requests
import report_seed as rs

rs.cleanup()
ids = rs.setup()
w = rs.teacher_headers(ids["wali"])
P = {"semester": "ganjil", "class_name": rs.CLASS}
st = requests.get(f"{rs.API}/report/config", headers=w, params=P).json()["students"]
requests.put(f"{rs.API}/report/notes", headers=w, json={**P, "student_id": st[0]["id"], "sick": "2", "permit": "1", "absent": "0",
                                                         "note": "TEST_" + "Ananda sangat aktif dan rajin mengikuti kegiatan belajar. " * 6})
r = requests.get(f"{rs.API}/report/pdf", headers=w, params={**P, "student_id": st[0]["id"]})
doc = pymupdf.open(stream=r.content, filetype="pdf")
doc[0].get_pixmap(dpi=80).save("/tmp/raport_p1.png")
print("pages", doc.page_count, ids)
if len(sys.argv) < 2:
    rs.cleanup()

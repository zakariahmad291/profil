"""Seed for UI test iteration 3: xlsx upload files + TEST teacher (Matematika 7A,7B)."""
import os
import openpyxl
import requests

API = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
from pymongo import MongoClient
db = MongoClient("mongodb://localhost:27017")["test_database"]
db.login_attempts.delete_many({})

wb = openpyxl.Workbook(); ws = wb.active
ws.append(["No", "Nama Lengkap", "Jenis Kelamin", "Agama", "NISN", "Kelas"])
for i, (n, g) in enumerate([("TEST_Ani", "P"), ("TEST_Bima", "L"), ("TEST_Citra", "P"), ("TEST_Dodi", "L")], 1):
    ws.append([i, n, g, "Islam", f"88000{i}", "7a"])
ws.append([5, "TEST_Bad", "X", "Islam", "880009", "7A"])
wb.save("/tmp/students_ui.xlsx")
wb2 = openpyxl.Workbook(); wb2.active.append(["Foo", "Bar"]); wb2.save("/tmp/bad_header.xlsx")

s = requests.post(f"{API}/auth/login", json={"username": "guru37JUARA", "password": "@123Smp37"}).json()["session_token"]
r = requests.post(f"{API}/profiles", headers={"X-Session-Token": s}, json={
    "name": "TEST_UI_Guru", "nip": "TESTNIP_UI3", "pin": "135790", "year": "2026-2027",
    "teaching": [{"subject": "Matematika", "classes": ["7A", "7B"]}], "is_homeroom": False})
print(r.status_code, r.json().get("id"))

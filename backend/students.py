import io
import re
from typing import Optional

import openpyxl
from bson import ObjectId
from fastapi import Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from openpyxl.styles import Font, PatternFill
from pydantic import BaseModel, field_validator

from server import api, db, BaseDocument, require_admin, master_names

HEADERS = ["No", "Nama Lengkap", "Jenis Kelamin", "Agama", "NISN", "Kelas"]
GENDERS = {"l": "L", "laki-laki": "L", "laki laki": "L", "lk": "L", "p": "P", "perempuan": "P", "pr": "P"}


class Student(BaseDocument):
    year: str
    no: int
    name: str
    gender: str
    religion: str
    nisn: str
    class_name: str


class StudentIn(BaseModel):
    name: str
    gender: str
    religion: str
    nisn: str
    class_name: str
    no: Optional[int] = None

    @field_validator("name", "religion", "nisn", "class_name")
    @classmethod
    def strip(cls, v):
        v = str(v).strip()
        if not v:
            raise ValueError("Wajib diisi")
        return v


def norm_class(v):
    return re.sub(r"\s+", "", str(v or "")).upper()


def norm_gender(v):
    return GENDERS.get(str(v or "").strip().lower())


def student_out(s: Student):
    return {"id": s.id, "no": s.no, "name": s.name, "gender": s.gender, "religion": s.religion,
            "nisn": s.nisn, "class_name": s.class_name}


async def class_students(year, class_name):
    docs = await db.students.find({"year": year, "class_name": class_name}).sort([("no", 1), ("name", 1)]).to_list(2000)
    return [Student.from_mongo(d) for d in docs]


async def next_no(year, class_name):
    last = await db.students.find_one({"year": year, "class_name": class_name}, sort=[("no", -1)])
    return (last["no"] + 1) if last else 1


async def validate_student(data: StudentIn, year, exclude_id=None):
    gender = norm_gender(data.gender)
    if not gender:
        raise HTTPException(400, "Jenis kelamin harus L atau P")
    cls = norm_class(data.class_name)
    if cls not in await master_names("class"):
        raise HTTPException(400, f"Kelas {data.class_name} tidak terdaftar")
    q = {"year": year, "nisn": data.nisn}
    if exclude_id:
        q["_id"] = {"$ne": ObjectId(exclude_id)}
    if await db.students.find_one(q):
        raise HTTPException(400, f"NISN {data.nisn} sudah terdaftar di tahun ajaran ini")
    return gender, cls


@api.get("/admin/students/template")
async def student_template(_=Depends(require_admin)):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Data Murid"
    ws.append(HEADERS)
    for i, w in enumerate([6, 34, 16, 16, 18, 10]):
        ws.column_dimensions["ABCDEF"[i]].width = w
        cell = ws.cell(row=1, column=i + 1)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="0F2C59")
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": 'attachment; filename="template_data_murid.xlsx"'})


@api.get("/admin/students")
async def list_students(class_name: Optional[str] = None, grade: Optional[str] = None, profile=Depends(require_admin)):
    q = {"year": profile["year"]}
    if class_name:
        q["class_name"] = class_name
    elif grade:
        q["class_name"] = {"$regex": f"^{re.escape(grade)}(?!\\d)"}
    docs = await db.students.find(q).sort([("class_name", 1), ("no", 1), ("name", 1)]).to_list(5000)
    return [student_out(Student.from_mongo(d)) for d in docs]


@api.get("/admin/students/summary")
async def students_summary(profile=Depends(require_admin)):
    rows = await db.students.aggregate([
        {"$match": {"year": profile["year"]}},
        {"$group": {"_id": "$class_name", "count": {"$sum": 1}}},
    ]).to_list(500)
    return {r["_id"]: r["count"] for r in rows}


@api.post("/admin/students")
async def add_student(body: StudentIn, profile=Depends(require_admin)):
    year = profile["year"]
    gender, cls = await validate_student(body, year)
    s = Student(year=year, no=body.no or await next_no(year, cls), name=body.name, gender=gender,
                religion=body.religion, nisn=body.nisn, class_name=cls)
    res = await db.students.insert_one(s.to_mongo())
    s.id = str(res.inserted_id)
    return student_out(s)


async def get_student(sid, year):
    doc = await db.students.find_one({"_id": ObjectId(sid), "year": year}) if ObjectId.is_valid(sid) else None
    if not doc:
        raise HTTPException(404, "Data murid tidak ditemukan")
    return Student.from_mongo(doc)


@api.put("/admin/students/{sid}")
async def edit_student(sid: str, body: StudentIn, profile=Depends(require_admin)):
    s = await get_student(sid, profile["year"])
    gender, cls = await validate_student(body, profile["year"], sid)
    no = body.no or (s.no if cls == s.class_name else await next_no(profile["year"], cls))
    await db.students.update_one({"_id": ObjectId(sid)}, {"$set": {
        "name": body.name, "gender": gender, "religion": body.religion, "nisn": body.nisn, "class_name": cls, "no": no}})
    return student_out(await get_student(sid, profile["year"]))


@api.delete("/admin/students/{sid}")
async def delete_student(sid: str, profile=Depends(require_admin)):
    s = await get_student(sid, profile["year"])
    await db.students.delete_one({"_id": ObjectId(s.id)})
    return {"ok": True}


def cell_str(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


@api.post("/admin/students/upload")
async def upload_students(file: UploadFile = File(...), profile=Depends(require_admin)):
    year = profile["year"]
    if not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(400, "File harus berformat .xlsx")
    try:
        wb = openpyxl.load_workbook(io.BytesIO(await file.read()), data_only=True)
    except Exception:
        raise HTTPException(400, "File Excel tidak dapat dibaca")
    rows = list(wb.active.iter_rows(values_only=True))
    header_idx = next((i for i, r in enumerate(rows[:10])
                       if [cell_str(c).lower() for c in r[:6]] == [h.lower() for h in HEADERS]), None)
    if header_idx is None:
        raise HTTPException(400, "Format template tidak sesuai. Kolom harus: " + ", ".join(HEADERS))
    classes = await master_names("class")
    inserted, updated, errors = 0, 0, []
    for i, r in enumerate(rows[header_idx + 1:], start=header_idx + 2):
        r = (list(r) + [None] * 6)[:6]
        no, name, gender, religion, nisn, cls = [cell_str(c) for c in r]
        if not any([name, gender, religion, nisn, cls]):
            continue
        g, c = norm_gender(gender), norm_class(cls)
        problem = ("Nama kosong" if not name else "NISN kosong" if not nisn else
                   "Jenis kelamin harus L/P" if not g else "Agama kosong" if not religion else
                   f"Kelas '{cls}' tidak terdaftar" if c not in classes else None)
        if problem:
            errors.append({"row": i, "message": problem})
            continue
        existing = await db.students.find_one({"year": year, "nisn": nisn})
        num = int(no) if no.isdigit() else (existing["no"] if existing and existing["class_name"] == c else await next_no(year, c))
        data = {"year": year, "no": num, "name": name, "gender": g, "religion": religion, "nisn": nisn, "class_name": c}
        if existing:
            await db.students.update_one({"_id": existing["_id"]}, {"$set": data})
            updated += 1
        else:
            await db.students.insert_one(Student(**data).to_mongo())
            inserted += 1
    return {"inserted": inserted, "updated": updated, "errors": errors}

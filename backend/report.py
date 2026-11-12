import base64
import io
from datetime import date
from typing import Dict, List, Optional

import openpyxl
from bson import ObjectId
from fastapi import Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from pydantic import BaseModel, field_validator
from reportlab.lib.utils import ImageReader

from server import api, db, require_profile, require_admin, master_names
from students import class_students, student_out
from grades import Assessment, Semester, NUM_RE, assessment_out
from rapor_pdf import label_cols, render

MONTHS = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
          "November", "Desember"]
DEFAULT_SETTINGS = {
    "province": "DAERAH KHUSUS IBUKOTA JAKARTA", "agency": "DINAS PENDIDIKAN", "school_name": "SMP Negeri 37 Jakarta",
    "address": "Jalan Taman Wijaya Kusuma Raya, Pondok Labu, Cilandak, Kode Pos 12450",
    "other_info": "Telepon: (021) 7695272  Website: www.smpn37jakarta.sch.id  Email: smpn37cilandak@gmail.com",
    "title": "LAPORAN HASIL BELAJAR TENGAH SEMESTER", "year_label": "",
    "place": "Jakarta", "issue_date": "", "principal_name": "Triyasih, S.Pd.", "principal_nip": "196805221994122001", "logo": None,
    "default_kktp": "75", "kktp": {},
}
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class SettingsIn(BaseModel):
    province: str = ""
    agency: str = ""
    school_name: str = ""
    address: str = ""
    other_info: str = ""
    title: str = ""
    year_label: str = ""
    place: str = ""
    issue_date: str = ""
    principal_name: str = ""
    principal_nip: str = ""
    default_kktp: str = "75"
    kktp: Dict[str, str] = {}

    @field_validator("default_kktp")
    @classmethod
    def check_kktp(cls, v):
        v = v.strip()
        if v and not (v.isdigit() and 0 <= int(v) <= 100):
            raise ValueError("KKTP harus angka 0-100")
        return v

    @field_validator("kktp")
    @classmethod
    def check_kktp_map(cls, v):
        for k, x in v.items():
            x = x.strip()
            if x and not (x.isdigit() and 0 <= int(x) <= 100):
                raise ValueError(f"KKTP {k} harus angka 0-100")
        return v

    @field_validator("issue_date")
    @classmethod
    def check_date(cls, v):
        v = v.strip()
        if v:
            try:
                date.fromisoformat(v)
            except ValueError:
                raise ValueError("Tanggal penerbitan tidak valid")
        return v


class NoteIn(BaseModel):
    semester: Semester
    class_name: str
    student_id: str
    sick: str = ""
    permit: str = ""
    absent: str = ""
    note: str = ""


class SelectionIn(BaseModel):
    semester: Semester
    class_name: str
    subject: str
    assessment_ids: List[str]


async def get_settings():
    doc = await db.report_settings.find_one({"key": "main"}, {"_id": 0, "key": 0}) or {}
    return {**DEFAULT_SETTINGS, **doc}


async def check_homeroom(profile, class_name):
    if profile["role"] == "admin":
        return
    a = await db.assignments.find_one({"teacher_id": profile["pid"], "year": profile["year"]})
    if not a or not a.get("is_homeroom") or a.get("homeroom_class") != class_name:
        raise HTTPException(403, "Hanya wali kelas dari kelas ini atau admin yang dapat mengakses")


async def homeroom_teacher(year, class_name):
    a = await db.assignments.find_one({"year": year, "is_homeroom": True, "homeroom_class": class_name})
    if not a:
        return None
    t = await db.teachers.find_one({"_id": ObjectId(a["teacher_id"])})
    return {"name": t["name"], "nip": t["nip"]} if t else None


async def subject_columns(year, semester, class_name):
    docs = await db.assessments.find({"year": year, "semester": semester, "class_name": class_name}).to_list(2000)
    items = [Assessment.from_mongo(d) for d in docs]
    order = await master_names("subject")
    subjects = sorted({a.subject for a in items}, key=lambda s: (order.index(s) if s in order else 999, s))
    out = []
    for s in subjects:
        cols = sorted([a for a in items if a.subject == s], key=lambda a: (a.type != "formatif", a.seq))
        out.append({"subject": s, "columns": cols})
    return out


async def selections(year, semester, class_name):
    docs = await db.report_selections.find({"year": year, "semester": semester, "class_name": class_name}).to_list(200)
    return {d["subject"]: d["assessment_ids"] for d in docs}


def fmt_date(iso):
    try:
        d = date.fromisoformat(iso)
        return f"{d.day} {MONTHS[d.month - 1]} {d.year}"
    except (ValueError, TypeError):
        return iso or ""


def to_num(v):
    return float(v.replace(",", ".")) if isinstance(v, str) and NUM_RE.match(v) else v


# ---------- Settings ----------
@api.get("/report/settings")
async def read_settings(_=Depends(require_profile)):
    return await get_settings()


@api.put("/admin/report/settings")
async def save_settings(body: SettingsIn, _=Depends(require_admin)):
    data = {k: (v.strip() if isinstance(v, str) else {sk: sv.strip() for sk, sv in v.items() if sv.strip()})
            for k, v in body.model_dump().items()}
    await db.report_settings.update_one({"key": "main"}, {"$set": data}, upsert=True)
    return await get_settings()


@api.post("/admin/report/logo")
async def upload_logo(file: UploadFile = File(...), _=Depends(require_admin)):
    if file.content_type not in ("image/png", "image/jpeg"):
        raise HTTPException(400, "Logo harus berformat PNG atau JPG")
    data = await file.read()
    if len(data) > 1_000_000:
        raise HTTPException(400, "Ukuran logo maksimal 1 MB")
    try:
        ImageReader(io.BytesIO(data)).getSize()
    except Exception:
        raise HTTPException(400, "File gambar tidak valid")
    url = f"data:{file.content_type};base64,{base64.b64encode(data).decode()}"
    await db.report_settings.update_one({"key": "main"}, {"$set": {"logo": url}}, upsert=True)
    return {"logo": url}


@api.delete("/admin/report/logo")
async def delete_logo(_=Depends(require_admin)):
    await db.report_settings.update_one({"key": "main"}, {"$set": {"logo": None}}, upsert=True)
    return {"ok": True}


# ---------- Raport config ----------
@api.get("/report/config")
async def report_config(semester: Semester, class_name: str, profile=Depends(require_profile)):
    await check_homeroom(profile, class_name)
    year = profile["year"]
    sel = await selections(year, semester, class_name)
    subjects = []
    for s in await subject_columns(year, semester, class_name):
        ids = [c.id for c in s["columns"]]
        chosen = [i for i in sel.get(s["subject"], ids) if i in ids]
        subjects.append({"subject": s["subject"], "selected": chosen,
                         "columns": [{"id": c.id, "label": c.label, "description": c.description, "type": c.type} for c in s["columns"]]})
    students = [student_out(s) for s in await class_students(year, class_name)]
    return {"subjects": subjects, "students": students, "homeroom": await homeroom_teacher(year, class_name),
            "notes": await notes_map(year, semester, class_name)}


async def notes_map(year, semester, class_name):
    docs = await db.report_notes.find({"year": year, "semester": semester, "class_name": class_name}, {"_id": 0}).to_list(2000)
    return {d["student_id"]: {k: d.get(k, "") for k in ("sick", "permit", "absent", "note")} for d in docs}


@api.put("/report/notes")
async def save_note(body: NoteIn, profile=Depends(require_profile)):
    await check_homeroom(profile, body.class_name)
    if not await db.students.find_one({"_id": ObjectId(body.student_id), "year": profile["year"], "class_name": body.class_name}) \
            if ObjectId.is_valid(body.student_id) else True:
        raise HTTPException(404, "Murid tidak ditemukan di kelas ini")
    for k in ("sick", "permit", "absent"):
        v = getattr(body, k).strip()
        if v and not v.isdigit():
            raise HTTPException(400, "Jumlah ketidakhadiran harus berupa angka")
    data = {k: getattr(body, k).strip() for k in ("sick", "permit", "absent", "note")}
    if len(data["note"]) > 300:
        raise HTTPException(400, "Catatan wali kelas maksimal 300 karakter")
    await db.report_notes.update_one({"year": profile["year"], "semester": body.semester, "class_name": body.class_name,
                                      "student_id": body.student_id}, {"$set": data}, upsert=True)
    return {"ok": True}


@api.put("/report/config")
async def save_selection(body: SelectionIn, profile=Depends(require_profile)):
    await check_homeroom(profile, body.class_name)
    await db.report_selections.update_one(
        {"year": profile["year"], "semester": body.semester, "class_name": body.class_name, "subject": body.subject},
        {"$set": {"assessment_ids": body.assessment_ids}}, upsert=True)
    return {"ok": True}


# ---------- Raport PDF ----------
@api.get("/report/pdf")
async def report_pdf(semester: Semester, class_name: str, student_id: Optional[str] = None, profile=Depends(require_profile)):
    await check_homeroom(profile, class_name)
    year = profile["year"]
    s = await get_settings()
    students = [student_out(x) for x in await class_students(year, class_name)]
    if student_id:
        students = [x for x in students if x["id"] == student_id]
        if not students:
            raise HTTPException(404, "Murid tidak ditemukan di kelas ini")
    if not students:
        raise HTTPException(400, "Belum ada murid di kelas ini")
    sel = await selections(year, semester, class_name)
    graded = {x["subject"]: x["columns"] for x in await subject_columns(year, semester, class_name)}
    names = await master_names("subject")
    rows = []
    for subj in names + [x for x in graded if x not in names]:
        chosen = sel.get(subj)
        cols = [c for c in graded.get(subj, []) if chosen is None or c.id in chosen]
        rows.append({"subject": subj, "cols": cols, "kktp": s["kktp"].get(subj) or s["default_kktp"]})
    ctx = {"class_name": class_name, "semester_label": "Ganjil" if semester == "ganjil" else "Genap",
           "year_label": s["year_label"] or year.replace("-", "/"), "rows": rows, "issue_date": fmt_date(s["issue_date"]),
           "f_cols": label_cols(rows, "formatif", "F"), "s_cols": label_cols(rows, "sumatif", "S"),
           "notes": await notes_map(year, semester, class_name), "homeroom": await homeroom_teacher(year, class_name)}
    buf = render(s, students, ctx, f"Raport {class_name}")
    name = f"Raport_{class_name}_{semester}" + (f"_{students[0]['name']}" if student_id else "")
    safe = "".join(ch if ch.isalnum() else "_" for ch in name)
    return StreamingResponse(buf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{safe}.pdf"'})


# ---------- Leger ----------
@api.get("/leger")
async def leger(semester: Semester, class_name: str, profile=Depends(require_profile)):
    await check_homeroom(profile, class_name)
    year = profile["year"]
    return {"students": [student_out(s) for s in await class_students(year, class_name)],
            "subjects": [{"subject": x["subject"], "columns": [assessment_out(c) for c in x["columns"]]}
                         for x in await subject_columns(year, semester, class_name)]}


@api.get("/leger/export")
async def leger_export(semester: Semester, class_name: str, profile=Depends(require_profile)):
    await check_homeroom(profile, class_name)
    year = profile["year"]
    students = await class_students(year, class_name)
    subjects = await subject_columns(year, semester, class_name)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Leger {class_name}"
    ws.append([f"Leger Nilai Kelas {class_name} — Semester {semester.capitalize()} — TA {year.replace('-', '/')}"])
    ws.cell(row=1, column=1).font = Font(bold=True, size=12)
    fill, bold, center = PatternFill("solid", fgColor="0F2C59"), Font(bold=True, color="FFFFFF"), Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Side(style="thin", color="94A3B8")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c, title in enumerate(["No", "NISN", "Nama Murid"], start=1):
        ws.cell(row=3, column=c, value=title)
        ws.merge_cells(start_row=3, start_column=c, end_row=4, end_column=c)
    col, cols = 4, []
    for x in subjects:
        ws.cell(row=3, column=col, value=x["subject"])
        if len(x["columns"]) > 1:
            ws.merge_cells(start_row=3, start_column=col, end_row=3, end_column=col + len(x["columns"]) - 1)
        for i, a in enumerate(x["columns"]):
            ws.cell(row=4, column=col + i, value=a.label)
            cols.append(a)
        col += len(x["columns"])
    for r in (3, 4):
        for c in range(1, col):
            cell = ws.cell(row=r, column=c)
            cell.fill, cell.font, cell.alignment, cell.border = fill, bold, center, border
    ws.row_dimensions[3].height = 32
    for i, s in enumerate(students, start=1):
        ws.append([i, s.nisn, s.name] + [to_num(a.scores.get(s.id, "")) for a in cols])
        for c in range(1, col):
            cell = ws.cell(row=4 + i, column=c)
            cell.border = border
            if c != 3:
                cell.alignment = Alignment(horizontal="center")
    ws.column_dimensions["A"].width = 5
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 34
    for c in range(4, col):
        ws.column_dimensions[get_column_letter(c)].width = 7
    ws.freeze_panes = "D5"
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return StreamingResponse(buf, media_type=XLSX, headers={"Content-Disposition": f'attachment; filename="Leger_{class_name}_{semester}.xlsx"'})

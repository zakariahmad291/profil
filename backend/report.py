import base64
import io
from datetime import date
from typing import List, Optional

import openpyxl
from bson import ObjectId
from fastapi import Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from xml.sax.saxutils import escape as esc

from pydantic import BaseModel, field_validator
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer, Image, PageBreak, HRFlowable,
                                KeepTogether)

from server import api, db, require_profile, require_admin, master_names
from students import class_students, student_out
from grades import Assessment, Semester, NUM_RE, assessment_out

MONTHS = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober",
          "November", "Desember"]
DEFAULT_SETTINGS = {
    "province": "DKI JAKARTA", "agency": "DINAS PENDIDIKAN", "school_name": "SMP NEGERI 37 JAKARTA",
    "address": "", "other_info": "", "title": "LAPORAN HASIL BELAJAR", "year_label": "",
    "place": "Jakarta", "issue_date": "", "principal_name": "", "principal_nip": "", "logo": None,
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
    await db.report_settings.update_one({"key": "main"}, {"$set": {k: v.strip() for k, v in body.model_dump().items()}}, upsert=True)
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
    return {"subjects": subjects, "students": students, "homeroom": await homeroom_teacher(year, class_name)}


@api.put("/report/config")
async def save_selection(body: SelectionIn, profile=Depends(require_profile)):
    await check_homeroom(profile, body.class_name)
    await db.report_selections.update_one(
        {"year": profile["year"], "semester": body.semester, "class_name": body.class_name, "subject": body.subject},
        {"$set": {"assessment_ids": body.assessment_ids}}, upsert=True)
    return {"ok": True}


# ---------- Raport PDF ----------
def styles():
    base = dict(fontName="Helvetica", fontSize=10, leading=13)
    return {
        "c": ParagraphStyle("c", alignment=TA_CENTER, **base),
        "cb": ParagraphStyle("cb", alignment=TA_CENTER, **{**base, "fontName": "Helvetica-Bold"}),
        "school": ParagraphStyle("school", alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=15, leading=19),
        "small": ParagraphStyle("small", alignment=TA_CENTER, fontName="Helvetica", fontSize=8.5, leading=11),
        "title": ParagraphStyle("title", alignment=TA_CENTER, fontName="Helvetica-Bold", fontSize=13, leading=17),
        "n": ParagraphStyle("n", **base),
        "cell": ParagraphStyle("cell", alignment=TA_CENTER, fontName="Helvetica", fontSize=10, leading=11),
    }


def kop(st, s):
    lines = [Paragraph(esc(f"PEMERINTAH PROVINSI {s['province']}".upper()), st["cb"])] if s["province"] else []
    if s["agency"]:
        lines.append(Paragraph(esc(s["agency"].upper()), st["cb"]))
    lines.append(Paragraph(esc(s["school_name"].upper()), st["school"]))
    for txt in [s["address"], *s["other_info"].splitlines()]:
        if txt.strip():
            lines.append(Paragraph(esc(txt.strip()), st["small"]))
    logo = ""
    if s.get("logo"):
        raw = base64.b64decode(s["logo"].split(",", 1)[1])
        w, h = ImageReader(io.BytesIO(raw)).getSize()
        logo = Image(io.BytesIO(raw), width=22 * mm, height=22 * mm * h / w)
    t = Table([[logo, lines, ""]], colWidths=[28 * mm, 124 * mm, 28 * mm])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ALIGN", (0, 0), (0, 0), "CENTER")]))
    return [t, Spacer(1, 2 * mm), HRFlowable(width="100%", thickness=2, color=colors.black, spaceAfter=1),
            HRFlowable(width="100%", thickness=0.6, color=colors.black, spaceAfter=6 * mm)]


def student_page(st, s, student, ctx):
    story = kop(st, s)
    story += [Paragraph(esc(s["title"] or "LAPORAN HASIL BELAJAR"), st["title"]), Spacer(1, 5 * mm)]
    ident = [
        ["Nama Murid", ":", student["name"], "Kelas", ":", ctx["class_name"]],
        ["NISN", ":", student["nisn"], "Semester", ":", ctx["semester_label"]],
        ["Nama Sekolah", ":", s["school_name"], "Tahun Ajaran", ":", ctx["year_label"]],
    ]
    it = Table([[Paragraph(esc(str(c)), st["n"]) for c in r] for r in ident], colWidths=[28 * mm, 4 * mm, 70 * mm, 26 * mm, 4 * mm, 48 * mm])
    it.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 1), ("TOPPADDING", (0, 0), (-1, -1), 1),
                            ("LEFTPADDING", (0, 0), (-1, -1), 1), ("RIGHTPADDING", (0, 0), (-1, -1), 1)]))
    story += [it, Spacer(1, 5 * mm)]

    n = max([len(x["cols"]) for x in ctx["subjects"]] + [1])
    val_w = 110 * mm / n
    data = [["No", "Mata Pelajaran", "Nilai"] + [""] * (n - 1)]
    for i, x in enumerate(ctx["subjects"], start=1):
        cells = [Paragraph(f"<font size=7 color='#555555'>{c.label}</font><br/>{esc(c.scores.get(student['id'], '')) or '&nbsp;'}", st["cell"]) for c in x["cols"]]
        data.append([str(i), Paragraph(esc(x["subject"]), st["n"])] + cells + [""] * (n - len(cells)))
    if not ctx["subjects"]:
        data.append(["", Paragraph("Belum ada nilai", st["n"])] + [""] * n)
    gt = Table(data, colWidths=[10 * mm, 60 * mm] + [val_w] * n, repeatRows=1)
    gt.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.6, colors.black),
        ("SPAN", (2, 0), (-1, 0)),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"), ("ALIGN", (0, 1), (0, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story += [gt, Spacer(1, 10 * mm)]

    wk = ctx["homeroom"] or {"name": "", "nip": ""}
    dots = "................................"
    sig = Table([
        ["", "", Paragraph(esc(", ".join(x for x in [s["place"], fmt_date(s["issue_date"])] if x)), st["c"])],
        [Paragraph("Orang Tua/Wali", st["c"]), "", Paragraph("Wali Kelas", st["c"])],
        ["", "", ""],
        [Paragraph(dots, st["c"]), "", Paragraph(f"<b><u>{esc(wk['name']) or dots}</u></b>", st["c"])],
        ["", "", Paragraph(esc(f"NIP. {wk['nip']}") if wk["nip"] else "", st["c"])],
    ], colWidths=[60 * mm, 60 * mm, 60 * mm], rowHeights=[None, None, 18 * mm, None, None])
    head = Table([
        [Paragraph("Mengetahui,", st["c"])], [Paragraph("Kepala Sekolah", st["c"])], [""],
        [Paragraph(f"<b><u>{esc(s['principal_name']) or dots}</u></b>", st["c"])],
        [Paragraph(esc(f"NIP. {s['principal_nip']}") if s["principal_nip"] else "", st["c"])],
    ], colWidths=[80 * mm], rowHeights=[None, None, 18 * mm, None, None])
    story.append(KeepTogether([sig, Spacer(1, 4 * mm), head]))
    return story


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
    subjects = []
    for x in await subject_columns(year, semester, class_name):
        chosen = sel.get(x["subject"])
        cols = [c for c in x["columns"] if chosen is None or c.id in chosen]
        if cols:
            subjects.append({"subject": x["subject"], "cols": cols})
    ctx = {"class_name": class_name, "semester_label": "1 (Ganjil)" if semester == "ganjil" else "2 (Genap)",
           "year_label": s["year_label"] or year.replace("-", "/"), "subjects": subjects,
           "homeroom": await homeroom_teacher(year, class_name)}
    st = styles()
    story = []
    for i, stu in enumerate(students):
        if i:
            story.append(PageBreak())
        story += student_page(st, s, stu, ctx)
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=12 * mm, bottomMargin=12 * mm,
                      title=f"Raport {class_name}").build(story)
    buf.seek(0)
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

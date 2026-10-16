import re
from typing import Dict, Literal, Optional

from bson import ObjectId
from fastapi import Depends, HTTPException
from pydantic import BaseModel, field_validator

from server import api, db, BaseDocument, require_profile, now_iso
from students import class_students, student_out

NUM_RE = re.compile(r"^\d+([.,]\d+)?$")
Semester = Literal["ganjil", "genap"]
Kind = Literal["formatif", "sumatif"]


class Assessment(BaseDocument):
    year: str
    semester: str
    subject: str
    class_name: str
    type: str
    seq: int
    label: str
    description: str
    scores: Dict[str, str] = {}
    created_at: str


class AssessmentIn(BaseModel):
    semester: Semester
    subject: str
    class_name: str
    type: Kind
    description: str

    @field_validator("description")
    @classmethod
    def strip(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Deskripsi wajib diisi")
        return v


class AssessmentUpdate(BaseModel):
    description: Optional[str] = None
    scores: Optional[Dict[str, str]] = None


def clean_score(v):
    v = (v or "").strip()
    if not v:
        return ""
    if NUM_RE.match(v):
        n = float(v.replace(",", "."))
        if not 0 <= n <= 100:
            raise HTTPException(400, f"Nilai {v} di luar rentang 0-100")
        return v
    if any(ch.isdigit() for ch in v) or len(v) > 10:
        raise HTTPException(400, f"Nilai '{v}' tidak valid")
    return v


async def check_access(profile, subject, class_name):
    if profile["role"] == "admin":
        return
    a = await db.assignments.find_one({"teacher_id": profile["pid"], "year": profile["year"]})
    teaching = (a or {}).get("teaching", [])
    if not any(t["subject"] == subject and class_name in t["classes"] for t in teaching):
        raise HTTPException(403, "Anda tidak mengampu mapel/kelas ini")


def assessment_out(a: Assessment):
    return {"id": a.id, "semester": a.semester, "subject": a.subject, "class_name": a.class_name, "type": a.type,
            "label": a.label, "description": a.description, "scores": a.scores}


async def get_assessment(aid, profile):
    doc = await db.assessments.find_one({"_id": ObjectId(aid), "year": profile["year"]}) if ObjectId.is_valid(aid) else None
    if not doc:
        raise HTTPException(404, "Penilaian tidak ditemukan")
    a = Assessment.from_mongo(doc)
    await check_access(profile, a.subject, a.class_name)
    return a


async def renumber(year, semester, subject, class_name, kind):
    docs = await db.assessments.find({"year": year, "semester": semester, "subject": subject,
                                      "class_name": class_name, "type": kind}).sort("seq", 1).to_list(500)
    prefix = "F" if kind == "formatif" else "S"
    for i, d in enumerate(docs, start=1):
        await db.assessments.update_one({"_id": d["_id"]}, {"$set": {"seq": i, "label": f"{prefix}{i}"}})


@api.get("/grades/sheet")
async def grade_sheet(semester: Semester, subject: str, class_name: str, profile=Depends(require_profile)):
    await check_access(profile, subject, class_name)
    students = await class_students(profile["year"], class_name)
    docs = await db.assessments.find({"year": profile["year"], "semester": semester, "subject": subject,
                                      "class_name": class_name}).sort([("type", 1), ("seq", 1)]).to_list(500)
    return {"students": [student_out(s) for s in students],
            "assessments": [assessment_out(Assessment.from_mongo(d)) for d in docs]}


@api.post("/grades/assessments")
async def create_assessment(body: AssessmentIn, profile=Depends(require_profile)):
    await check_access(profile, body.subject, body.class_name)
    if not await db.students.find_one({"year": profile["year"], "class_name": body.class_name}):
        raise HTTPException(400, f"Daftar murid kelas {body.class_name} belum diinput oleh admin")
    q = {"year": profile["year"], "semester": body.semester, "subject": body.subject,
         "class_name": body.class_name, "type": body.type}
    last = await db.assessments.find_one(q, sort=[("seq", -1)])
    seq = (last["seq"] + 1) if last else 1
    a = Assessment(**q, seq=seq, label=f"{'F' if body.type == 'formatif' else 'S'}{seq}",
                   description=body.description, created_at=now_iso())
    res = await db.assessments.insert_one(a.to_mongo())
    a.id = str(res.inserted_id)
    return assessment_out(a)


@api.put("/grades/assessments/{aid}")
async def update_assessment(aid: str, body: AssessmentUpdate, profile=Depends(require_profile)):
    a = await get_assessment(aid, profile)
    upd = {}
    if body.description is not None:
        if not body.description.strip():
            raise HTTPException(400, "Deskripsi wajib diisi")
        upd["description"] = body.description.strip()
    if body.scores is not None:
        valid_ids = {s.id for s in await class_students(profile["year"], a.class_name)}
        upd["scores"] = {sid: clean_score(v) for sid, v in body.scores.items() if sid in valid_ids and clean_score(v) != ""}
    if upd:
        await db.assessments.update_one({"_id": ObjectId(a.id)}, {"$set": upd})
    return assessment_out(await get_assessment(aid, profile))


@api.delete("/grades/assessments/{aid}")
async def delete_assessment(aid: str, profile=Depends(require_profile)):
    a = await get_assessment(aid, profile)
    await db.assessments.delete_one({"_id": ObjectId(a.id)})
    await renumber(a.year, a.semester, a.subject, a.class_name, a.type)
    return {"ok": True}

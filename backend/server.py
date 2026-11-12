from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

import os
import re
import base64
import hashlib
import secrets
import logging
from datetime import datetime, timezone, timedelta, date
from typing import List, Optional, Annotated

import bcrypt
import jwt
from bson import ObjectId
from cryptography.fernet import Fernet
from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field, BeforeValidator, ConfigDict, field_validator
from starlette.middleware.cors import CORSMiddleware

client = AsyncIOMotorClient(os.environ['MONGO_URL'])
db = client[os.environ['DB_NAME']]

JWT_SECRET = os.environ['JWT_SECRET']
JWT_ALG = "HS256"
FERNET = Fernet(base64.urlsafe_b64encode(hashlib.sha256(JWT_SECRET.encode()).digest()))
START_YEAR = 2026
PIN_RE = re.compile(r"^\d{6}$")
MAX_ATTEMPTS = 5
LOCK_MINUTES = 15

DEFAULT_SUBJECTS = [
    "Pendidikan Agama dan Budi Pekerti", "Pendidikan Pancasila", "Bahasa Indonesia", "Matematika",
    "Ilmu Pengetahuan Alam", "Ilmu Pengetahuan Sosial", "Bahasa Inggris",
    "Pendidikan Jasmani, Olahraga, dan Kesehatan", "Informatika", "Prakarya",
]
DEFAULT_CLASSES = [f"{g}{c}" for g in (7, 8, 9) for c in "ABCDEFGH"]

app = FastAPI()
api = APIRouter(prefix="/api")
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


# ---------- Models ----------
PyObjectId = Annotated[str, BeforeValidator(lambda v: str(v) if isinstance(v, ObjectId) else v)]


class BaseDocument(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    id: Optional[PyObjectId] = Field(default=None, alias="_id")

    @classmethod
    def from_mongo(cls, doc):
        return cls.model_validate(doc) if doc else None

    def to_mongo(self):
        data = self.model_dump(by_alias=True, exclude={"id"})
        if self.id:
            data["_id"] = ObjectId(self.id)
        return data


class MasterItem(BaseDocument):
    kind: str
    name: str
    order: int = 0


class Teacher(BaseDocument):
    name: str
    nip: str
    pin_hash: str
    pin_enc: str
    created_at: str


class TeachingItem(BaseModel):
    subject: str
    classes: List[str]


class Assignment(BaseDocument):
    teacher_id: str
    year: str
    teaching: List[TeachingItem] = []
    subjects: List[str] = []
    classes: List[str] = []
    is_homeroom: bool = False
    homeroom_class: Optional[str] = None


class LoginIn(BaseModel):
    username: str
    password: str


class PinIn(BaseModel):
    pin: str
    year: str


class AssignmentIn(BaseModel):
    teaching: List[TeachingItem]
    is_homeroom: bool = False
    homeroom_class: Optional[str] = None


class ProfileIn(AssignmentIn):
    name: str
    nip: str
    pin: Optional[str] = None
    year: str

    @field_validator("name", "nip")
    @classmethod
    def strip(cls, v):
        v = v.strip()
        if not v:
            raise ValueError("Wajib diisi")
        return v


class ResetPinIn(BaseModel):
    new_pin: Optional[str] = None


class MasterIn(BaseModel):
    name: str


# ---------- Helpers ----------
def hash_pin(pin):
    return bcrypt.hashpw(pin.encode(), bcrypt.gensalt()).decode()


def verify_pin(pin, hashed):
    return bcrypt.checkpw(pin.encode(), hashed.encode())


def check_pin_format(pin):
    if not pin or not PIN_RE.match(pin):
        raise HTTPException(400, "PIN harus terdiri dari 6 digit angka")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def academic_years(today: Optional[date] = None):
    today = today or datetime.now(timezone.utc).date()
    current = today.year if today.month >= 7 else today.year - 1
    last = max(current, START_YEAR)
    years = []
    for y in range(START_YEAR, last + 1):
        years.append({"id": f"{y}-{y+1}", "label": f"{y}/{y+1}", "active": y == max(current, START_YEAR)})
    return list(reversed(years))


def valid_year(year):
    if year not in {y["id"] for y in academic_years()}:
        raise HTTPException(400, "Tahun ajaran tidak valid")


def make_token(payload, hours):
    payload = {**payload, "exp": datetime.now(timezone.utc) + timedelta(hours=hours)}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALG)


def read_token(request: Request, cookie: str, header: str, typ: str):
    token = request.cookies.get(cookie) or request.headers.get(header)
    if not token:
        return None
    try:
        data = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALG])
    except jwt.InvalidTokenError:
        return None
    return data if data.get("type") == typ else None


def set_cookie(resp: Response, key, value, hours):
    resp.set_cookie(key=key, value=value, httponly=True, secure=True, samesite="none", max_age=hours * 3600, path="/")


async def require_session(request: Request):
    data = read_token(request, "access_token", "X-Session-Token", "session")
    if not data:
        raise HTTPException(401, "Sesi berakhir, silakan login kembali")
    return data


async def require_profile(request: Request, _=Depends(require_session)):
    data = read_token(request, "profile_token", "X-Profile-Token", "profile")
    if not data:
        raise HTTPException(401, "Silakan masuk ke profil terlebih dahulu")
    return data


async def require_admin(profile=Depends(require_profile)):
    if profile["role"] != "admin":
        raise HTTPException(403, "Hanya admin yang dapat mengakses")
    return profile


async def check_lock(identifier):
    rec = await db.login_attempts.find_one({"identifier": identifier})
    if rec and rec.get("locked_until") and datetime.fromisoformat(rec["locked_until"]) > datetime.now(timezone.utc):
        raise HTTPException(429, f"Terlalu banyak percobaan. Coba lagi dalam {LOCK_MINUTES} menit")


async def register_fail(identifier):
    rec = await db.login_attempts.find_one_and_update(
        {"identifier": identifier}, {"$inc": {"count": 1}}, upsert=True, return_document=True)
    if rec["count"] >= MAX_ATTEMPTS:
        until = (datetime.now(timezone.utc) + timedelta(minutes=LOCK_MINUTES)).isoformat()
        await db.login_attempts.update_one({"identifier": identifier}, {"$set": {"locked_until": until, "count": 0}})


async def clear_fail(identifier):
    await db.login_attempts.delete_one({"identifier": identifier})


def client_ip(request: Request):
    return request.headers.get("x-forwarded-for", request.client.host if request.client else "").split(",")[0].strip()


async def master_names(kind):
    docs = await db.master.find({"kind": kind}).sort("order", 1).to_list(500)
    return [MasterItem.from_mongo(d).name for d in docs]


async def validate_assignment(data: AssignmentIn, year: str, teacher_id: Optional[str]):
    subjects, classes = await master_names("subject"), await master_names("class")
    if not data.teaching:
        raise HTTPException(400, "Tambahkan minimal 1 mata pelajaran beserta kelasnya")
    names = [t.subject for t in data.teaching]
    if len(set(names)) != len(names):
        raise HTTPException(400, "Mata pelajaran tidak boleh dipilih lebih dari sekali")
    for t in data.teaching:
        if not t.classes:
            raise HTTPException(400, f"Pilih minimal 1 kelas untuk {t.subject}")
        if t.subject not in subjects or any(c not in classes for c in t.classes):
            raise HTTPException(400, "Mata pelajaran atau kelas tidak valid")
    if data.is_homeroom:
        if not data.homeroom_class or data.homeroom_class not in classes:
            raise HTTPException(400, "Wali kelas wajib memilih kelas yang diwali")
        q = {"year": year, "is_homeroom": True, "homeroom_class": data.homeroom_class}
        if teacher_id:
            q["teacher_id"] = {"$ne": teacher_id}
        if await db.assignments.find_one(q):
            raise HTTPException(400, f"Kelas {data.homeroom_class} sudah memiliki wali kelas")


async def save_assignment(teacher_id, year, data: AssignmentIn):
    order = await master_names("class")
    all_classes = sorted({c for t in data.teaching for c in t.classes}, key=order.index)
    teaching = [TeachingItem(subject=t.subject, classes=sorted(set(t.classes), key=order.index)) for t in data.teaching]
    doc = Assignment(teacher_id=teacher_id, year=year, teaching=teaching,
                     subjects=[t.subject for t in teaching], classes=all_classes,
                     is_homeroom=data.is_homeroom,
                     homeroom_class=data.homeroom_class if data.is_homeroom else None).to_mongo()
    await db.assignments.update_one({"teacher_id": teacher_id, "year": year}, {"$set": doc}, upsert=True)


def assignment_out(a: Optional[Assignment]):
    if not a:
        return None
    return {"teaching": [t.model_dump() for t in a.teaching], "subjects": a.subjects, "classes": a.classes, "is_homeroom": a.is_homeroom, "homeroom_class": a.homeroom_class}


async def teacher_out(t: Teacher, year: str, with_pin=False):
    a = Assignment.from_mongo(await db.assignments.find_one({"teacher_id": t.id, "year": year}))
    out = {"id": t.id, "name": t.name, "nip": t.nip, "assignment": assignment_out(a)}
    if with_pin:
        out["pin"] = FERNET.decrypt(t.pin_enc.encode()).decode()
    return out


async def get_teacher(tid):
    if not ObjectId.is_valid(tid):
        raise HTTPException(404, "Profil tidak ditemukan")
    t = Teacher.from_mongo(await db.teachers.find_one({"_id": ObjectId(tid)}))
    if not t:
        raise HTTPException(404, "Profil tidak ditemukan")
    return t


async def ensure_nip_unique(nip, exclude_id=None):
    q = {"nip": nip}
    if exclude_id:
        q["_id"] = {"$ne": ObjectId(exclude_id)}
    if await db.teachers.find_one(q):
        raise HTTPException(400, "NIP sudah terdaftar")


async def update_teacher(t: Teacher, data: ProfileIn):
    valid_year(data.year)
    await ensure_nip_unique(data.nip, t.id)
    await validate_assignment(data, data.year, t.id)
    upd = {"name": data.name, "nip": data.nip}
    if data.pin:
        check_pin_format(data.pin)
        upd.update(pin_hash=hash_pin(data.pin), pin_enc=FERNET.encrypt(data.pin.encode()).decode())
    await db.teachers.update_one({"_id": ObjectId(t.id)}, {"$set": upd})
    await save_assignment(t.id, data.year, data)
    return await teacher_out(await get_teacher(t.id), data.year)


# ---------- Auth ----------
@api.post("/auth/login")
async def login(body: LoginIn, request: Request, response: Response):
    ident = f"login:{client_ip(request)}"
    await check_lock(ident)
    if body.username != os.environ['APP_USERNAME'] or body.password != os.environ['APP_PASSWORD']:
        await register_fail(ident)
        raise HTTPException(401, "Username atau password salah")
    await clear_fail(ident)
    token = make_token({"type": "session", "sub": body.username}, 12)
    set_cookie(response, "access_token", token, 12)
    response.delete_cookie("profile_token", path="/", secure=True, samesite="none")
    return {"username": body.username, "session_token": token}


@api.get("/auth/me")
async def me(session=Depends(require_session)):
    return {"username": session["sub"]}


@api.post("/auth/logout")
async def logout(response: Response):
    for k in ("access_token", "profile_token"):
        response.delete_cookie(k, path="/", secure=True, samesite="none")
    return {"ok": True}


@api.get("/academic-years")
async def get_years(_=Depends(require_session)):
    return academic_years()


@api.get("/master")
async def get_master(_=Depends(require_session)):
    out = {}
    for kind, key in (("subject", "subjects"), ("class", "classes")):
        docs = await db.master.find({"kind": kind}).sort("order", 1).to_list(500)
        out[key] = [{"id": m.id, "name": m.name} for m in map(MasterItem.from_mongo, docs)]
    return out


# ---------- Profiles ----------
@api.get("/profiles")
async def list_profiles(year: str, _=Depends(require_session)):
    valid_year(year)
    docs = await db.teachers.find().sort("name", 1).to_list(1000)
    return [await teacher_out(Teacher.from_mongo(d), year) for d in docs]


@api.post("/profiles")
async def create_profile(body: ProfileIn, _=Depends(require_session)):
    valid_year(body.year)
    check_pin_format(body.pin)
    await ensure_nip_unique(body.nip)
    await validate_assignment(body, body.year, None)
    t = Teacher(name=body.name, nip=body.nip, pin_hash=hash_pin(body.pin),
                pin_enc=FERNET.encrypt(body.pin.encode()).decode(), created_at=now_iso())
    res = await db.teachers.insert_one(t.to_mongo())
    await save_assignment(str(res.inserted_id), body.year, body)
    return await teacher_out(await get_teacher(str(res.inserted_id)), body.year)


@api.post("/profiles/{pid}/verify")
async def verify_profile(pid: str, body: PinIn, request: Request, response: Response, _=Depends(require_session)):
    valid_year(body.year)
    ident = f"pin:{pid}:{client_ip(request)}"
    await check_lock(ident)
    if pid == "admin":
        ok = body.pin == os.environ['ADMIN_PIN']
    else:
        ok = verify_pin(body.pin, (await get_teacher(pid)).pin_hash)
    if not ok:
        await register_fail(ident)
        raise HTTPException(401, "PIN salah")
    await clear_fail(ident)
    token = make_token({"type": "profile", "role": "admin" if pid == "admin" else "teacher", "pid": pid, "year": body.year}, 12)
    set_cookie(response, "profile_token", token, 12)
    return {"role": "admin" if pid == "admin" else "teacher", "year": body.year, "profile_token": token}


@api.post("/profiles/exit")
async def exit_profile(response: Response):
    response.delete_cookie("profile_token", path="/", secure=True, samesite="none")
    return {"ok": True}


@api.get("/profile/me")
async def my_profile(profile=Depends(require_profile)):
    if profile["role"] == "admin":
        return {"role": "admin", "year": profile["year"], "name": "Administrator"}
    t = await get_teacher(profile["pid"])
    return {"role": "teacher", "year": profile["year"], **(await teacher_out(t, profile["year"]))}


@api.put("/profile/me")
async def edit_my_profile(body: ProfileIn, profile=Depends(require_profile)):
    if profile["role"] != "teacher":
        raise HTTPException(403, "Hanya untuk profil guru")
    if body.year != profile["year"]:
        raise HTTPException(400, "Tahun ajaran tidak sesuai sesi")
    return await update_teacher(await get_teacher(profile["pid"]), body)


# ---------- Admin ----------
@api.get("/admin/teachers")
async def admin_teachers(year: str, _=Depends(require_admin)):
    valid_year(year)
    docs = await db.teachers.find().sort("name", 1).to_list(1000)
    return [await teacher_out(Teacher.from_mongo(d), year, with_pin=True) for d in docs]


@api.put("/admin/teachers/{tid}")
async def admin_edit_teacher(tid: str, body: ProfileIn, _=Depends(require_admin)):
    return await update_teacher(await get_teacher(tid), body)


@api.post("/admin/teachers/{tid}/reset-pin")
async def admin_reset_pin(tid: str, body: ResetPinIn, _=Depends(require_admin)):
    t = await get_teacher(tid)
    pin = body.new_pin or f"{secrets.randbelow(10**6):06d}"
    check_pin_format(pin)
    await db.teachers.update_one({"_id": ObjectId(t.id)}, {"$set": {
        "pin_hash": hash_pin(pin), "pin_enc": FERNET.encrypt(pin.encode()).decode()}})
    await db.login_attempts.delete_many({"identifier": {"$regex": f"^pin:{t.id}:"}})
    return {"id": t.id, "pin": pin}


@api.delete("/admin/teachers/{tid}")
async def admin_delete_teacher(tid: str, _=Depends(require_admin)):
    t = await get_teacher(tid)
    await db.teachers.delete_one({"_id": ObjectId(t.id)})
    await db.assignments.delete_many({"teacher_id": t.id})
    return {"ok": True}


import students  # noqa: E402,F401  (must register before generic /admin/{path_kind} routes)
import grades  # noqa: E402,F401
import report  # noqa: E402,F401


def kind_of(path_kind):
    if path_kind not in ("classes", "subjects"):
        raise HTTPException(404, "Tidak ditemukan")
    return "class" if path_kind == "classes" else "subject"


async def assert_name_free(kind, name, exclude_id=None):
    q = {"kind": kind, "name": name}
    if exclude_id:
        q["_id"] = {"$ne": ObjectId(exclude_id)}
    if await db.master.find_one(q):
        raise HTTPException(400, f"'{name}' sudah ada")


@api.post("/admin/{path_kind}")
async def add_master(path_kind: str, body: MasterIn, _=Depends(require_admin)):
    kind, name = kind_of(path_kind), body.name.strip()
    if not name:
        raise HTTPException(400, "Nama wajib diisi")
    await assert_name_free(kind, name)
    count = await db.master.count_documents({"kind": kind})
    res = await db.master.insert_one(MasterItem(kind=kind, name=name, order=count).to_mongo())
    return {"id": str(res.inserted_id), "name": name}


@api.put("/admin/{path_kind}/{mid}")
async def edit_master(path_kind: str, mid: str, body: MasterIn, _=Depends(require_admin)):
    kind, name = kind_of(path_kind), body.name.strip()
    old = MasterItem.from_mongo(await db.master.find_one({"_id": ObjectId(mid), "kind": kind})) if ObjectId.is_valid(mid) else None
    if not old or not name:
        raise HTTPException(404 if not old else 400, "Data tidak valid")
    await assert_name_free(kind, name, mid)
    await db.master.update_one({"_id": ObjectId(mid)}, {"$set": {"name": name}})
    field = "classes" if kind == "class" else "subjects"
    await db.assignments.update_many({field: old.name}, {"$set": {f"{field}.$": name}})
    if kind == "subject":
        await db.assignments.update_many({"teaching.subject": old.name}, {"$set": {"teaching.$[t].subject": name}},
                                         array_filters=[{"t.subject": old.name}])
    else:
        await db.assignments.update_many({"teaching.classes": old.name}, {"$set": {"teaching.$[].classes.$[c]": name}},
                                         array_filters=[{"c": old.name}])
    if kind == "class":
        await db.assignments.update_many({"homeroom_class": old.name}, {"$set": {"homeroom_class": name}})
    key = "class_name" if kind == "class" else "subject"
    for coll in ([db.students] if kind == "class" else []) + [db.assessments, db.report_selections]:
        await coll.update_many({key: old.name}, {"$set": {key: name}})
    return {"id": mid, "name": name}


@api.delete("/admin/{path_kind}/{mid}")
async def delete_master(path_kind: str, mid: str, _=Depends(require_admin)):
    kind = kind_of(path_kind)
    old = MasterItem.from_mongo(await db.master.find_one({"_id": ObjectId(mid), "kind": kind})) if ObjectId.is_valid(mid) else None
    if not old:
        raise HTTPException(404, "Data tidak ditemukan")
    field = "classes" if kind == "class" else "subjects"
    used = await db.assignments.find_one({"$or": [{field: old.name}, {"homeroom_class": old.name}]} if kind == "class" else {field: old.name})
    if used:
        raise HTTPException(400, f"'{old.name}' masih digunakan oleh profil guru")
    await db.master.delete_one({"_id": ObjectId(mid)})
    return {"ok": True}


@app.on_event("startup")
async def startup():
    await db.teachers.create_index("nip", unique=True)
    await db.assignments.create_index([("teacher_id", 1), ("year", 1)], unique=True)
    await db.login_attempts.create_index("identifier")
    for kind, names in (("subject", DEFAULT_SUBJECTS), ("class", DEFAULT_CLASSES)):
        if await db.master.count_documents({"kind": kind}) == 0:
            await db.master.insert_many([MasterItem(kind=kind, name=n, order=i).to_mongo() for i, n in enumerate(names)])


app.include_router(api)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ['CORS_ORIGINS'].split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown():
    client.close()

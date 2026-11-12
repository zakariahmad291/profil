import base64
import io
from pathlib import Path

from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

FONT_DIR = Path("/usr/share/fonts/truetype/liberation")
DEFAULT_LOGO = Path(__file__).parent / "default_logo.png"
W, H = 612, 935.4  # F4/Folio, same as the school's sample raport
NAVY, BROWN, SLATE = (0, 0, 0.502), (0.6, 0.2, 0), (0.122, 0.22, 0.392)
MIN_COLS = 3
ROW_H = 20.05

for name, file in (("TNR", "LiberationSerif-Regular.ttf"), ("TNR-B", "LiberationSerif-Bold.ttf"),
                   ("TNR-I", "LiberationSerif-Italic.ttf")):
    pdfmetrics.registerFont(TTFont(name, str(FONT_DIR / file)))

# decorative page frame traced from the sample raport (x0, top, x1, bottom, colour)
FRAME = [
    (15.8, 29.1, 17.8, 43.1, NAVY), (15.8, 45.6, 17.8, 886.6, NAVY), (15.8, 890.6, 17.8, 905.3, NAVY),
    (17.8, 29.1, 30.0, 31.1, NAVY), (17.8, 41.1, 23.4, 43.1, NAVY), (17.8, 45.6, 23.4, 47.6, NAVY),
    (17.8, 884.6, 23.4, 886.6, NAVY), (17.8, 890.6, 23.4, 892.6, NAVY), (17.8, 903.3, 30.0, 905.3, NAVY),
    (23.4, 36.1, 26.4, 898.3, BROWN), (26.4, 36.1, 587.6, 39.1, BROWN), (26.4, 41.1, 34.6, 43.1, NAVY),
    (26.4, 45.6, 30.0, 47.6, SLATE), (26.4, 884.6, 30.0, 886.6, SLATE), (26.4, 890.6, 34.6, 892.6, NAVY),
    (26.4, 895.3, 587.6, 898.3, BROWN), (28.0, 31.1, 30.0, 36.1, NAVY), (28.0, 39.1, 30.0, 43.1, NAVY),
    (28.0, 43.1, 30.0, 47.6, SLATE), (28.0, 886.6, 30.0, 888.6, SLATE), (28.0, 888.6, 30.0, 895.3, NAVY),
    (28.0, 898.3, 30.0, 905.3, NAVY), (32.6, 29.1, 34.6, 36.1, NAVY), (32.6, 39.1, 34.6, 43.1, NAVY),
    (32.6, 892.6, 34.6, 895.3, NAVY), (32.6, 898.3, 34.6, 905.3, NAVY), (34.6, 29.1, 578.4, 31.1, NAVY),
    (34.6, 903.3, 578.4, 905.3, NAVY), (576.4, 31.1, 578.4, 36.1, NAVY), (576.4, 39.1, 578.4, 43.1, NAVY),
    (576.4, 890.6, 578.4, 895.3, NAVY), (576.4, 898.3, 578.4, 905.3, NAVY), (578.4, 41.1, 584.6, 43.1, NAVY),
    (578.4, 890.6, 584.6, 892.6, NAVY), (581.0, 29.1, 583.0, 36.1, NAVY), (581.0, 39.1, 583.0, 47.6, NAVY),
    (581.0, 884.6, 583.0, 888.6, SLATE), (581.0, 888.6, 583.0, 895.3, NAVY), (581.0, 898.3, 583.0, 905.3, NAVY),
    (583.0, 29.1, 595.2, 31.1, NAVY), (583.0, 45.6, 584.6, 47.6, NAVY), (583.0, 884.6, 584.6, 886.6, SLATE),
    (583.0, 903.3, 595.2, 905.3, NAVY), (584.6, 39.1, 587.6, 898.3, BROWN), (587.6, 41.1, 595.2, 43.1, NAVY),
    (587.6, 45.6, 595.2, 47.6, NAVY), (587.6, 884.6, 593.2, 886.6, SLATE), (587.6, 890.6, 595.2, 892.6, NAVY),
    (593.2, 31.1, 595.2, 43.1, NAVY), (593.2, 47.6, 595.2, 886.6, NAVY), (593.2, 892.6, 595.2, 905.3, NAVY),
]


def label_cols(rows, kind, prefix):
    seqs = sorted({c.seq for x in rows for c in x["cols"] if c.type == kind})
    return [f"{prefix}{i}" for i in range(1, max(seqs + [MIN_COLS]) + 1)]


class Page:
    def __init__(self, c):
        self.c = c

    def box(self, x0, top, x1, bottom, color=(0, 0, 0)):
        self.c.setFillColorRGB(*color)
        self.c.rect(x0, H - bottom, x1 - x0, bottom - top, stroke=0, fill=1)

    def text(self, x, top, s, font="TNR", size=14, align="l", max_w=None, underline=False):
        s = str(s or "")
        while max_w and size > 7 and pdfmetrics.stringWidth(s, font, size) > max_w:
            size -= 0.25
        w = pdfmetrics.stringWidth(s, font, size)
        x = x - w / 2 if align == "c" else x - w if align == "r" else x
        y = H - top - 0.891 * size
        self.c.setFillColorRGB(0, 0, 0)
        self.c.setFont(font, size)
        self.c.drawString(x, y, s)
        if underline and s:
            self.box(x, top + size * 1.0, x + w, top + size * 1.0 + 0.9)


def draw_header(p, s):
    for x0, t, x1, b, col in FRAME:
        p.box(x0, t, x1, b, col)
    logo = DEFAULT_LOGO.read_bytes() if not s.get("logo") else base64.b64decode(s["logo"].split(",", 1)[1])
    p.c.drawImage(ImageReader(io.BytesIO(logo)), 33.2, H - 117.4, 57.5, 68.3, preserveAspectRatio=True, mask="auto")
    cx, mw = 334.5, 470
    if s["province"]:
        p.text(cx, 47, f"PEMERINTAH PROVINSI {s['province']}".upper(), "TNR-B", 14, "c", mw)
    p.text(cx, 64, (s["agency"] or "").upper(), "TNR-B", 14, "c", mw)
    p.text(cx, 81, (s["school_name"] or "").upper(), "TNR-B", 20, "c", mw)
    p.text(cx, 107, s["address"], "TNR-B", 11, "c", mw)
    info = [ln.strip() for ln in (s["other_info"] or "").splitlines() if ln.strip()]
    p.text(cx, 122, "  ".join(info), "TNR-B", 11, "c", 480)
    p.box(34, 138, 578, 139)
    p.box(34, 140, 578, 141)


def draw_grades(p, student, ctx):
    rows, fl, sl = ctx["rows"], ctx["f_cols"], ctx["s_cols"]
    fw, sw = (433 - 306) / len(fl), (561 - 435) / len(sl)
    xs = [306 + i * fw for i in range(len(fl))] + [435 + i * sw for i in range(len(sl))]
    ws = [fw] * len(fl) + [sw] * len(sl)
    bottom = 361 + len(rows) * ROW_H
    thin = 0.75
    p.box(47, 320, 563, 322)
    p.box(47, bottom, 563, bottom + 2)
    for x in (47, 261, 304, 433, 561):
        p.box(x, 320, x + 2, bottom)
    p.box(49, 359, 561, 361)
    p.box(306, 340, 433, 340 + thin)
    p.box(435, 340, 561, 340 + thin)
    p.box(91, 322, 91 + thin, bottom)
    for x in xs:
        if x not in (306, 435):
            p.box(x, 341, x + thin, bottom)
    for i in range(1, len(rows)):
        y = 361 + i * ROW_H - 0.5
        p.box(49, y, 561, y + thin)
    p.text(70, 333, "NO.", "TNR-B", 14, "c")
    p.text(176, 333, "MATA PELAJARAN", "TNR-B", 14, "c")
    p.text(283.5, 333, "KKTP", "TNR-B", 13.5, "c", 40)
    p.text(369.5, 323, "FORMATIF", "TNR-B", 14, "c")
    p.text(498, 323, "SUMATIF", "TNR-B", 14, "c")
    for x, w, lbl in zip(xs, ws, fl + sl):
        p.text(x + w / 2, 343, lbl, "TNR-B", 14, "c", w - 2)
    for i, r in enumerate(rows):
        top = 361 + i * ROW_H + 1.8
        p.text(70, top, i + 1, "TNR", 14, "c")
        p.text(94, top, r["subject"], "TNR", 14, max_w=165)
        p.text(283.5, top, r["kktp"], "TNR-I", 14, "c", 38)
        vals = {c.label: c.scores.get(student["id"], "") for c in r["cols"]}
        for x, w, lbl in zip(xs, ws, fl + sl):
            p.text(x + w / 2, top, vals.get(lbl, ""), "TNR", 14, "c", w - 3)
    return bottom - 561


def draw_footer(p, s, ctx, note, dy):
    p.text(51, 585 + dy, "KETIDAKHADIRAN", "TNR-B", 14)
    p.text(308, 585 + dy, "CATATAN WALI KELAS", "TNR-B", 14)
    for x0, x1 in ((47, 221), (304, 563)):
        p.box(x0, 602 + dy, x1, 604 + dy)
        p.box(x0, 662 + dy, x1, 664 + dy)
        p.box(x0, 602 + dy, x0 + 2, 664 + dy)
        p.box(x1 - 2, 602 + dy, x1, 664 + dy)
    p.box(134, 604 + dy, 134.75, 662 + dy)
    for y in (622, 643):
        p.box(49, y + dy, 219, y + 0.75 + dy)
    for top, (k, lbl) in zip((605, 625, 646), [("sick", "1. Sakit"), ("permit", "2. Izin"), ("absent", "3. Alfa")]):
        p.text(51, top + dy, lbl, "TNR", 14)
        p.text(155, top + dy, note.get(k, ""), "TNR", 14, "c", 38)
        p.text(179, top + dy, "hari", "TNR", 14)
    lines = simpleSplit(note.get("note", "") or "", "TNR", 12, 245)[:4]
    for i, ln in enumerate(lines):
        p.text(310, 607 + dy + i * 13.5, ln, "TNR", 12)

    place = ", ".join(x for x in [s["place"], ctx["issue_date"]] if x)
    wk = ctx["homeroom"] or {"name": "", "nip": ""}
    line = "____________________"
    p.text(436, 687 + dy, place, "TNR", 12)
    p.text(50, 707 + dy, "Orangtua/Wali Murid", "TNR", 12)
    p.text(436, 707 + dy, "Wali Kelas", "TNR", 12)
    p.text(306, 747 + dy, "Mengetahui,", "TNR", 12, "c")
    p.text(306, 767 + dy, f"Kepala {s['school_name']}", "TNR", 12, "c", 300)
    p.text(50, 790 + dy, line, "TNR-B", 12)
    if wk["name"]:
        p.text(436, 790 + dy, wk["name"], "TNR-B", 12, max_w=140, underline=True)
    else:
        p.text(436, 790 + dy, line, "TNR-B", 12)
    p.text(436, 806 + dy, f"NIP. {wk['nip']}", "TNR-B", 12, max_w=128)
    if s["principal_name"]:
        p.text(306, 851 + dy, s["principal_name"], "TNR-B", 12, "c", 300, underline=True)
    else:
        p.text(306, 851 + dy, line, "TNR-B", 12, "c")
    p.text(306, 867 + dy, f"NIP. {s['principal_nip']}", "TNR-B", 12, "c")


def render(settings, students, ctx, title):
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=(W, H))
    c.setTitle(title)
    for st in students:
        p = Page(c)
        draw_header(p, settings)
        p.text(306, 164, (settings["title"] or "LAPORAN HASIL BELAJAR").upper(), "TNR-B", 16, "c", 500)
        p.text(306, 184, f"TAHUN AJARAN {ctx['year_label']}", "TNR-B", 16, "c")
        for top, (l1, v1, l2, v2) in ((243, ("Nama", st["name"], "NISN", st["nisn"])),
                                      (263, ("Kelas", ctx["class_name"], "Semester", ctx["semester_label"]))):
            p.text(51, top, l1, "TNR", 14)
            p.text(94, top, ":", "TNR", 14)
            p.text(101, top, v1, "TNR", 14, max_w=270)
            p.text(378, top, l2, "TNR", 14)
            p.text(436, top, ":", "TNR", 14)
            p.text(443, top, v2, "TNR", 14, max_w=120)
        p.text(51, 304, "NILAI AKADEMIK", "TNR-B", 14)
        dy = draw_grades(p, st, ctx)
        draw_footer(p, settings, ctx, ctx["notes"].get(st["id"]) or {}, dy)
        c.showPage()
    c.save()
    buf.seek(0)
    return buf

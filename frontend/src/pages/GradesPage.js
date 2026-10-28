import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, Users } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { AppHeader, yearLabel } from "@/components/AppHeader";
import { AssessmentList } from "@/components/grades/AssessmentList";
import { GradeEditor } from "@/components/grades/GradeEditor";
import { RecapTable } from "@/components/grades/RecapTable";
import { useApp } from "@/context/AppContext";
import { api, errMsg } from "@/lib/api";

const SEMESTERS = [{ id: "ganjil", label: "Ganjil" }, { id: "genap", label: "Genap" }];

export default function GradesPage() {
  const { profile, year } = useApp();
  const nav = useNavigate();
  const combos = (profile.assignment?.teaching || []).flatMap((t) => t.classes.map((c) => ({ key: `${t.subject}|${c}`, subject: t.subject, class_name: c })));
  const [semester, setSemester] = useState("");
  const [combo, setCombo] = useState("");
  const [sheet, setSheet] = useState(null);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState(null);
  const [mode, setMode] = useState("input");
  const current = combos.find((c) => c.key === combo);

  const load = useCallback(async (keepId) => {
    if (!semester || !current) return;
    setError("");
    try {
      const { data } = await api.get("/grades/sheet", { params: { semester, subject: current.subject, class_name: current.class_name } });
      setSheet(data);
      setSelected(keepId && data.assessments.some((a) => a.id === keepId) ? keepId : data.assessments[0]?.id || null);
    } catch (e) { setError(errMsg(e)); setSheet(null); }
  }, [semester, current?.key]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { setSheet(null); load(); }, [load]);

  const active = sheet?.assessments.find((a) => a.id === selected);

  return (
    <div className="min-h-screen">
      <AppHeader />
      <main className="max-w-7xl mx-auto px-4 sm:px-8 py-10 space-y-8">
        <div>
          <Button variant="ghost" className="-ml-3 text-[#64748B]" onClick={() => nav("/guru")} data-testid="grades-back-btn"><ArrowLeft className="h-4 w-4 mr-1" />Kembali</Button>
          <p className="text-xs uppercase tracking-[0.25em] text-[#D97706] font-semibold mt-2">TA {yearLabel(year)}</p>
          <h1 className="font-heading text-4xl sm:text-5xl font-extrabold tracking-tight text-[#0F2C59] mt-1">Input Nilai</h1>
        </div>
        <section className="rounded-xl bg-white border border-[#E2E8F0] p-5 grid md:grid-cols-[auto_1fr] gap-6 items-end">
          <div className="space-y-2">
            <div className="text-sm font-semibold text-[#0F172A]">1. Semester</div>
            <div className="flex gap-2">
              {SEMESTERS.map((s) => (
                <button key={s.id} onClick={() => setSemester(s.id)} data-testid={`semester-${s.id}-btn`}
                  className={`rounded-lg border px-5 h-10 text-sm font-semibold transition-colors ${semester === s.id ? "bg-[#0F2C59] text-white border-[#0F2C59]" : "bg-white border-[#CBD5E1] text-[#334155] hover:border-[#0F2C59]"}`}>
                  {s.label}
                </button>
              ))}
            </div>
          </div>
          <div className="space-y-2">
            <div className="text-sm font-semibold text-[#0F172A]">2. Mata Pelajaran & Kelas</div>
            <Select value={combo || undefined} onValueChange={(v) => v && setCombo(v)} disabled={!semester}>
              <SelectTrigger className="bg-white h-10" data-testid="grades-combo-select"><SelectValue placeholder={semester ? "Pilih mapel & kelas" : "Pilih semester terlebih dahulu"} /></SelectTrigger>
              <SelectContent className="bg-white max-h-72">
                {combos.map((c) => <SelectItem key={c.key} value={c.key} data-testid={`grades-combo-option-${c.class_name}-${c.subject.replace(/[^a-zA-Z0-9]+/g, "-").toLowerCase()}`}>{c.subject} — {c.class_name}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
        </section>
        {error && <p className="text-[#DC2626]" data-testid="grades-error">{error}</p>}
        {sheet && sheet.students.length === 0 && (
          <div className="rounded-xl border border-[#FCD34D] bg-[#FEF3C7] p-6 flex gap-3 text-[#92400E]" data-testid="grades-no-students">
            <Users className="h-5 w-5 shrink-0" />Daftar murid kelas {current?.class_name} belum diinput oleh admin. Input nilai belum dapat dilakukan.
          </div>
        )}
        {sheet && sheet.students.length > 0 && (
          <div className="space-y-6">
          <div className="inline-flex gap-1 rounded-lg border border-[#E2E8F0] bg-white p-1" data-testid="grades-mode-switch">
            {[["input", "Input Nilai"], ["recap", "Rekap Nilai"]].map(([id, label]) => (
              <button key={id} onClick={() => setMode(id)} data-testid={`grades-mode-${id}`}
                className={`rounded-md px-4 py-1.5 text-sm font-semibold transition-colors ${mode === id ? "bg-[#0F2C59] text-white" : "text-[#64748B] hover:text-[#0F2C59]"}`}>{label}</button>
            ))}
          </div>
          {mode === "recap" ? (
            <RecapTable students={sheet.students} assessments={sheet.assessments} context={{ semester, subject: current.subject, class_name: current.class_name }} />
          ) : (
          <div className="grid lg:grid-cols-[300px_1fr] gap-6 items-start">
            <AssessmentList assessments={sheet.assessments} selected={selected} onSelect={setSelected}
              context={{ semester, ...current }} onCreated={(a) => load(a.id)} />
            {active ? (
              <GradeEditor key={active.id} assessment={active} students={sheet.students} onChanged={load} />
            ) : (
              <div className="rounded-xl border border-dashed border-[#CBD5E1] p-10 text-center text-[#64748B]" data-testid="grades-empty">Belum ada penilaian. Klik "Tambah Penilaian" untuk mulai.</div>
            )}
          </div>
          )}
          </div>
        )}
      </main>
    </div>
  );
}

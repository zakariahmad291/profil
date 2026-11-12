import { useCallback, useEffect, useState } from "react";
import { Download, Printer, FileText } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { ClassSemesterPicker } from "@/components/report/ClassSemesterPicker";
import { api, errMsg } from "@/lib/api";
import { fetchFile } from "@/lib/download";

const slug = (s) => s.replace(/[^a-zA-Z0-9]+/g, "-").toLowerCase();

const SubjectSelector = ({ s, onToggle }) => (
  <div className="py-3 flex flex-col sm:flex-row sm:items-center gap-3" data-testid={`report-subject-${slug(s.subject)}`}>
    <div className="sm:w-64 font-semibold text-[#0F172A]">{s.subject}</div>
    <div className="flex flex-wrap gap-2">
      {s.columns.map((c) => (
        <label key={c.id} title={c.description} className={`flex items-center gap-2 rounded-full border px-3 py-1 text-sm cursor-pointer ${s.selected.includes(c.id) ? "border-[#0F2C59] bg-[#0F2C59]/5" : "border-[#CBD5E1]"}`}>
          <Checkbox checked={s.selected.includes(c.id)} onCheckedChange={() => onToggle(s, c.id)} data-testid={`report-col-${slug(s.subject)}-${c.label}`} />
          <span className="font-mono-pin font-bold text-[#D97706]">{c.label}</span>
          <span className="text-[#64748B] truncate max-w-[140px]">{c.description}</span>
        </label>
      ))}
    </div>
  </div>
);

export const ReportPanel = ({ fixedClass }) => {
  const [semester, setSemester] = useState("");
  const [cls, setCls] = useState(fixedClass || "");
  const [cfg, setCfg] = useState(null);
  const [busy, setBusy] = useState("");

  const load = useCallback(async () => {
    if (!semester || !cls) return;
    try { setCfg((await api.get("/report/config", { params: { semester, class_name: cls } })).data); }
    catch (e) { setCfg(null); toast.error(errMsg(e)); }
  }, [semester, cls]);
  useEffect(() => { setCfg(null); load(); }, [load]);

  const toggle = async (s, id) => {
    const ids = s.selected.includes(id) ? s.selected.filter((x) => x !== id) : [...s.selected, id];
    setCfg((c) => ({ ...c, subjects: c.subjects.map((x) => (x.subject === s.subject ? { ...x, selected: ids } : x)) }));
    try { await api.put("/report/config", { semester, class_name: cls, subject: s.subject, assessment_ids: ids }); }
    catch (e) { toast.error(errMsg(e)); load(); }
  };

  const run = async (key, params, open) => {
    setBusy(key);
    try { await fetchFile("/report/pdf", { semester, class_name: cls, ...params }, "raport.pdf", { open }); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(""); }
  };

  return (
    <div className="space-y-6" data-testid="report-panel">
      <ClassSemesterPicker semester={semester} setSemester={setSemester} cls={cls} setCls={setCls} fixedClass={fixedClass} prefix="report" />
      {cfg && (
        <>
          <section className="rounded-xl bg-white border border-[#E2E8F0] p-5">
            <h3 className="font-heading text-xl font-semibold text-[#1E3A8A]">Nilai yang Ditampilkan di Raport</h3>
            <p className="text-sm text-[#64748B] mt-1">Centang nilai per mapel. Setiap nilai yang dipilih tampil sebagai kolom sendiri. Pilihan tersimpan otomatis.</p>
            <div className="divide-y divide-[#E2E8F0] mt-3">
              {cfg.subjects.length === 0 && <p className="py-4 text-[#64748B]" data-testid="report-no-grades">Belum ada nilai pada semester ini</p>}
              {cfg.subjects.map((s) => <SubjectSelector key={s.subject} s={s} onToggle={toggle} />)}
            </div>
          </section>
          <section className="rounded-xl bg-white border border-[#E2E8F0]">
            <div className="p-5 border-b border-[#E2E8F0] flex flex-col sm:flex-row sm:items-center gap-3">
              <div className="mr-auto">
                <h3 className="font-heading text-xl font-semibold text-[#1E3A8A]">Cetak & Unduh Raport</h3>
                <p className="text-sm text-[#64748B]">Kelas {cls} · {cfg.students.length} murid · Wali kelas: {cfg.homeroom?.name || "belum ditentukan"}</p>
              </div>
              <Button variant="outline" disabled={!!busy || !cfg.students.length} onClick={() => run("print-all", {}, true)} data-testid="report-print-class-btn"><Printer className="h-4 w-4 mr-1" />Cetak Satu Kelas</Button>
              <Button disabled={!!busy || !cfg.students.length} onClick={() => run("all", {})} className="bg-[#059669] hover:bg-[#047857] text-white" data-testid="report-download-class-btn"><Download className="h-4 w-4 mr-1" />{busy === "all" ? "Menyiapkan..." : "Unduh PDF Satu Kelas"}</Button>
            </div>
            <ul className="divide-y divide-[#F1F5F9]">
              {cfg.students.length === 0 && <li className="p-5 text-[#64748B]" data-testid="report-no-students">Belum ada murid di kelas ini</li>}
              {cfg.students.map((st, i) => (
                <li key={st.id} className="flex items-center gap-3 px-5 py-2.5" data-testid={`report-student-${i + 1}`}>
                  <span className="w-8 text-[#64748B]">{i + 1}</span>
                  <span className="mr-auto font-medium text-[#0F172A]">{st.name}</span>
                  <Button size="sm" variant="ghost" disabled={!!busy} onClick={() => run(`p-${st.id}`, { student_id: st.id }, true)} data-testid={`report-print-student-${i + 1}`}><Printer className="h-4 w-4" /></Button>
                  <Button size="sm" variant="ghost" disabled={!!busy} onClick={() => run(st.id, { student_id: st.id })} data-testid={`report-download-student-${i + 1}`}>
                    {busy === st.id ? "..." : <><FileText className="h-4 w-4 mr-1" />PDF</>}
                  </Button>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  );
};

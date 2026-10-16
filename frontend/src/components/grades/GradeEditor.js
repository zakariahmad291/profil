import { useState } from "react";
import { Eraser, Save, Trash2, Pencil, Check } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { api, errMsg } from "@/lib/api";

export const isValidScore = (v) => {
  const s = (v || "").trim();
  if (!s) return true;
  if (/^\d+([.,]\d+)?$/.test(s)) return Number(s.replace(",", ".")) <= 100;
  return !/\d/.test(s) && s.length <= 10;
};

const parsePaste = (text) => {
  const rows = text.replace(/\r/g, "").split("\n");
  while (rows.length && rows[rows.length - 1] === "") rows.pop();
  return rows.flatMap((r) => r.split("\t")).map((c) => c.trim());
};

export const GradeEditor = ({ assessment, students, onChanged }) => {
  const [scores, setScores] = useState(() => Object.fromEntries(students.map((s) => [s.id, assessment.scores[s.id] || ""])));
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [editDesc, setEditDesc] = useState(false);
  const [desc, setDesc] = useState(assessment.description);
  const invalid = students.filter((s) => !isValidScore(scores[s.id])).length;

  const setOne = (id, v) => { setScores((p) => ({ ...p, [id]: v })); setDirty(true); };

  const onPaste = (idx) => (e) => {
    const text = e.clipboardData.getData("text");
    if (!/[\t\n]/.test(text.trim())) return;
    e.preventDefault();
    const vals = parsePaste(text);
    setScores((p) => {
      const next = { ...p };
      vals.forEach((v, i) => { const s = students[idx + i]; if (s) next[s.id] = v; });
      return next;
    });
    setDirty(true);
    if (vals.length > students.length - idx) toast.warning(`${vals.length - (students.length - idx)} nilai berlebih diabaikan`);
    else toast.success(`${vals.length} nilai ditempel`);
  };

  const clearAll = () => {
    if (!window.confirm(`Kosongkan semua nilai ${assessment.label}?`)) return;
    setScores(Object.fromEntries(students.map((s) => [s.id, ""]))); setDirty(true);
  };

  const save = async () => {
    if (invalid) return toast.error(`${invalid} nilai tidak valid (0-100 atau karakter seperti "-")`);
    setBusy(true);
    try { await api.put(`/grades/assessments/${assessment.id}`, { scores }); toast.success("Nilai tersimpan"); setDirty(false); onChanged(assessment.id); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };

  const saveDesc = async () => {
    try { await api.put(`/grades/assessments/${assessment.id}`, { description: desc }); setEditDesc(false); toast.success("Deskripsi diperbarui"); onChanged(assessment.id); }
    catch (e) { toast.error(errMsg(e)); }
  };

  const remove = async () => {
    if (!window.confirm(`Hapus penilaian ${assessment.label} beserta seluruh nilainya? Penilaian yang sama di kelas lain yang selevel juga ikut terhapus, dan label lain akan diurutkan ulang.`)) return;
    try { await api.delete(`/grades/assessments/${assessment.id}`); toast.success("Penilaian dihapus"); onChanged(); } catch (e) { toast.error(errMsg(e)); }
  };

  return (
    <section className="rounded-xl bg-white border border-[#E2E8F0]" data-testid="grade-editor">
      <div className="p-5 border-b border-[#E2E8F0] flex flex-col sm:flex-row sm:items-center gap-3">
        <div className="mr-auto min-w-0 flex items-center gap-3">
          <span className="font-mono-pin text-2xl font-bold text-[#D97706]" data-testid="grade-editor-label">{assessment.label}</span>
          {editDesc ? (
            <div className="flex gap-2"><Input value={desc} onChange={(e) => setDesc(e.target.value)} className="h-9" data-testid="grade-desc-input" />
              <Button size="icon" variant="ghost" onClick={saveDesc} data-testid="grade-desc-save-btn"><Check className="h-4 w-4 text-[#059669]" /></Button></div>
          ) : (
            <><span className="font-heading text-lg font-semibold text-[#0F172A] truncate" data-testid="grade-editor-desc">{assessment.description}</span>
              <Button size="icon" variant="ghost" onClick={() => setEditDesc(true)} data-testid="grade-desc-edit-btn"><Pencil className="h-4 w-4" /></Button></>
          )}
        </div>
        <Button variant="outline" onClick={clearAll} data-testid="grade-clear-btn"><Eraser className="h-4 w-4 mr-1" />Clear</Button>
        <Button variant="ghost" onClick={remove} data-testid="grade-delete-btn"><Trash2 className="h-4 w-4 text-[#DC2626]" /></Button>
        <Button onClick={save} disabled={busy || !dirty} className="bg-[#0F2C59] hover:bg-[#163B72]" data-testid="grade-save-btn"><Save className="h-4 w-4 mr-1" />{busy ? "Menyimpan..." : "Simpan"}</Button>
      </div>
      <p className="px-5 pt-4 text-xs text-[#64748B]">Ketik nilai satu per satu, atau salin kolom/baris dari Excel / Google Sheet lalu tempel (Ctrl+V) di kotak nilai murid pertama. Nilai 0-100, atau karakter seperti "-".</p>
      <div className="p-5 overflow-x-auto">
        <table className="w-full text-sm">
          <thead><tr className="text-left text-[#64748B] border-b border-[#E2E8F0]">
            <th className="py-2 w-12">No</th><th className="py-2">Nama</th><th className="py-2 hidden sm:table-cell">NISN</th><th className="py-2 w-32">Nilai {assessment.label}</th>
          </tr></thead>
          <tbody>
            {students.map((s, i) => (
              <tr key={s.id} className="border-b border-[#F1F5F9]" data-testid={`grade-row-${s.id}`}>
                <td className="py-1.5" data-testid={`grade-row-no-${i + 1}`}>{i + 1}</td>
                <td className="py-1.5 font-medium text-[#0F172A]">{s.name}</td>
                <td className="py-1.5 hidden sm:table-cell font-mono-pin text-xs text-[#64748B]">{s.nisn}</td>
                <td className="py-1.5">
                  <Input value={scores[s.id]} onChange={(e) => setOne(s.id, e.target.value)} onPaste={onPaste(i)} data-testid={`grade-input-${i}`}
                    className={`h-9 text-center font-mono-pin ${isValidScore(scores[s.id]) ? "" : "border-[#DC2626] bg-red-50 focus-visible:ring-[#DC2626]"}`} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {dirty && <p className="text-xs text-[#B45309] mt-3" data-testid="grade-unsaved">Ada perubahan yang belum disimpan</p>}
      </div>
    </section>
  );
};

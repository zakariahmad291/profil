import { useState } from "react";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { FormDialog } from "@/components/FormDialog";
import { api, errMsg } from "@/lib/api";

const TYPES = [{ id: "formatif", label: "Formatif" }, { id: "sumatif", label: "Sumatif" }];

const NewAssessmentDialog = ({ open, onClose, context, onCreated }) => {
  const [type, setType] = useState("");
  const [desc, setDesc] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (!type) return toast.error("Pilih jenis nilai");
    if (!desc.trim()) return toast.error("Deskripsi wajib diisi");
    setBusy(true);
    try {
      const { data } = await api.post("/grades/assessments", { ...context, type, description: desc });
      toast.success(`Penilaian ${data.label} dibuat${data.also_in?.length ? `, juga muncul di kelas ${data.also_in.join(", ")}` : ""}`);
      setType(""); setDesc(""); onCreated(data);
    } catch (err) { toast.error(errMsg(err)); } finally { setBusy(false); }
  };

  return (
    <FormDialog open={open} onClose={onClose} title="Tambah Penilaian" description={`${context.subject} — ${context.class_name} · Semester ${context.semester}`} testId="new-assessment-dialog">
      <form onSubmit={submit} className="space-y-5">
        <div className="space-y-2">
          <Label>Jenis Nilai</Label>
          <div className="grid grid-cols-2 gap-3">
            {TYPES.map((t) => (
              <button type="button" key={t.id} onClick={() => setType(t.id)} data-testid={`assessment-type-${t.id}-btn`}
                className={`rounded-lg border p-4 text-left transition-colors ${type === t.id ? "border-[#0F2C59] bg-[#0F2C59] text-white" : "border-[#CBD5E1] hover:border-[#0F2C59]"}`}>
                <div className="font-heading font-semibold">{t.label}</div>
                <div className={`text-xs ${type === t.id ? "text-white/70" : "text-[#64748B]"}`}>Label otomatis {t.id === "formatif" ? "F1, F2, ..." : "S1, S2, ..."}</div>
              </button>
            ))}
          </div>
        </div>
        <div className="space-y-2">
          <Label>Deskripsi</Label>
          <Input value={desc} onChange={(e) => setDesc(e.target.value)} placeholder="cth. Ulangan Bab 1" data-testid="assessment-desc-input" />
        </div>
        <Button type="submit" disabled={busy} className="w-full bg-[#0F2C59] hover:bg-[#163B72]" data-testid="assessment-create-btn">{busy ? "Menyimpan..." : "Buat Penilaian"}</Button>
      </form>
    </FormDialog>
  );
};

export const AssessmentList = ({ assessments, selected, onSelect, context, onCreated }) => {
  const [open, setOpen] = useState(false);
  const groups = [["formatif", "Formatif"], ["sumatif", "Sumatif"]];
  return (
    <aside className="rounded-xl bg-white border border-[#E2E8F0] p-4 space-y-4" data-testid="assessment-list">
      <Button onClick={() => setOpen(true)} className="w-full bg-[#D97706] hover:bg-[#B45309] text-white" data-testid="add-assessment-btn"><Plus className="h-4 w-4 mr-1" />Tambah Penilaian</Button>
      {groups.map(([k, label]) => (
        <div key={k}>
          <div className="text-xs font-semibold uppercase tracking-wider text-[#64748B] mb-2">{label}</div>
          {assessments.filter((a) => a.type === k).length === 0 && <p className="text-sm text-[#94A3B8]">Belum ada</p>}
          <ul className="space-y-1">
            {assessments.filter((a) => a.type === k).map((a) => (
              <li key={a.id}>
                <button onClick={() => onSelect(a.id)} data-testid={`assessment-item-${a.label}`}
                  className={`w-full flex items-center gap-3 rounded-lg px-3 py-2 text-left transition-colors ${selected === a.id ? "bg-[#0F2C59] text-white" : "hover:bg-[#F1F5F9]"}`}>
                  <span className={`font-mono-pin text-sm font-bold w-8 ${selected === a.id ? "text-[#FCD34D]" : "text-[#D97706]"}`}>{a.label}</span>
                  <span className="text-sm truncate">{a.description}</span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      ))}
      <NewAssessmentDialog open={open} onClose={() => setOpen(false)} context={context} onCreated={(a) => { setOpen(false); onCreated(a); }} />
    </aside>
  );
};

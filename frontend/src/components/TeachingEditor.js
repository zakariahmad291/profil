import { useState } from "react";
import { Pencil, Trash2, Plus, X } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ChipSelect } from "@/components/ChipSelect";

const slug = (s) => s.replace(/[^a-zA-Z0-9]+/g, "-").toLowerCase();

export const TeachingEditor = ({ subjects, classes, value, onChange }) => {
  const [subject, setSubject] = useState("");
  const [picked, setPicked] = useState([]);
  const [editIdx, setEditIdx] = useState(null);

  const reset = () => { setSubject(""); setPicked([]); setEditIdx(null); };
  const available = subjects.filter((s) => s === subject || !value.some((v, i) => v.subject === s && i !== editIdx));
  const sortCls = (list) => [...list].sort((a, b) => classes.indexOf(a) - classes.indexOf(b));

  const save = () => {
    if (!subject) return toast.error("Pilih mata pelajaran terlebih dahulu");
    if (!picked.length) return toast.error(`Pilih minimal 1 kelas untuk ${subject}`);
    const item = { subject, classes: sortCls(picked) };
    onChange(editIdx === null ? [...value, item] : value.map((v, i) => (i === editIdx ? item : v)));
    reset();
  };
  const edit = (i) => { setEditIdx(i); setSubject(value[i].subject); setPicked(value[i].classes); };
  const remove = (i) => { onChange(value.filter((_, j) => j !== i)); if (editIdx === i) reset(); };

  return (
    <div className="space-y-4" data-testid="teaching-editor">
      {value.length > 0 && (
        <ul className="rounded-lg border border-[#E2E8F0] divide-y divide-[#E2E8F0] bg-white" data-testid="teaching-list">
          {value.map((v, i) => (
            <li key={v.subject} className={`flex items-center gap-3 px-4 py-3 ${editIdx === i ? "bg-[#FEF3C7]/60" : ""}`} data-testid={`teaching-item-${slug(v.subject)}`}>
              <div className="mr-auto min-w-0">
                <div className="font-semibold text-[#0F172A]">{v.subject}</div>
                <div className="text-sm text-[#64748B]" data-testid={`teaching-item-classes-${slug(v.subject)}`}>Kelas: {v.classes.join(", ")}</div>
              </div>
              <Button type="button" size="icon" variant="ghost" onClick={() => edit(i)} data-testid={`teaching-edit-btn-${slug(v.subject)}`}><Pencil className="h-4 w-4" /></Button>
              <Button type="button" size="icon" variant="ghost" onClick={() => remove(i)} data-testid={`teaching-delete-btn-${slug(v.subject)}`}><Trash2 className="h-4 w-4 text-[#DC2626]" /></Button>
            </li>
          ))}
        </ul>
      )}
      <div className="rounded-lg border border-dashed border-[#CBD5E1] p-4 space-y-4 bg-[#F8FAFC]">
        <div className="text-sm font-semibold text-[#1E3A8A]">{editIdx === null ? "Tambah Mata Pelajaran" : "Edit Mata Pelajaran"}</div>
        <Select key={editIdx ?? "new"} value={subject} onValueChange={(v) => v && setSubject(v)}>
          <SelectTrigger className="bg-white" data-testid="teaching-subject-select"><SelectValue placeholder="Pilih mata pelajaran" /></SelectTrigger>
          <SelectContent className="bg-white max-h-64">
            {available.map((s) => <SelectItem key={s} value={s} data-testid={`teaching-subject-option-${slug(s)}`}>{s}</SelectItem>)}
          </SelectContent>
        </Select>
        {subject && (
          <div className="space-y-2">
            <div className="text-xs text-[#64748B]">Pilih kelas yang diampu untuk {subject}</div>
            <ChipSelect options={classes} value={picked} onChange={setPicked} testPrefix="form-class" compact />
          </div>
        )}
        <div className="flex gap-2">
          <Button type="button" onClick={save} className="bg-[#D97706] hover:bg-[#B45309] text-white" data-testid="teaching-save-btn">
            <Plus className="h-4 w-4 mr-1" />{editIdx === null ? "Tambahkan" : "Simpan Perubahan"}
          </Button>
          {(editIdx !== null || subject) && (
            <Button type="button" variant="outline" onClick={reset} data-testid="teaching-cancel-btn"><X className="h-4 w-4 mr-1" />Batal</Button>
          )}
        </div>
      </div>
    </div>
  );
};

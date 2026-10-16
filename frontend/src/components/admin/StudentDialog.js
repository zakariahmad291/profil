import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { FormDialog } from "@/components/FormDialog";
import { api, errMsg } from "@/lib/api";

const empty = { name: "", gender: "", religion: "", nisn: "", class_name: "", no: "" };
const RELIGIONS = ["Islam", "Kristen", "Katolik", "Hindu", "Buddha", "Konghucu"];

const Pick = ({ value, onChange, options, placeholder, testId }) => (
  <Select value={value || undefined} onValueChange={(v) => v && onChange(v)}>
    <SelectTrigger className="bg-white" data-testid={testId}><SelectValue placeholder={placeholder} /></SelectTrigger>
    <SelectContent className="bg-white max-h-64">
      {options.map((o) => <SelectItem key={o.value} value={o.value} data-testid={`${testId}-option-${o.value}`}>{o.label}</SelectItem>)}
    </SelectContent>
  </Select>
);

export const StudentDialog = ({ open, student, classes, defaultClass, onClose, onSaved }) => {
  const [f, setF] = useState(empty);
  const [busy, setBusy] = useState(false);
  const set = (k, v) => setF((s) => ({ ...s, [k]: v }));

  useEffect(() => {
    if (open) setF(student ? { ...student, no: String(student.no) } : { ...empty, class_name: defaultClass || "" });
  }, [open, student, defaultClass]);

  const submit = async (e) => {
    e.preventDefault();
    if (!f.name.trim() || !f.gender || !f.religion.trim() || !f.nisn.trim() || !f.class_name) return toast.error("Semua kolom wajib diisi");
    setBusy(true);
    const payload = { ...f, no: f.no ? Number(f.no) : null };
    try {
      if (student) await api.put(`/admin/students/${student.id}`, payload);
      else await api.post("/admin/students", payload);
      toast.success(student ? "Data murid diperbarui" : "Murid ditambahkan");
      onSaved();
    } catch (err) { toast.error(errMsg(err)); } finally { setBusy(false); }
  };

  const relOpts = [...new Set([...RELIGIONS, f.religion].filter(Boolean))].map((r) => ({ value: r, label: r }));

  return (
    <FormDialog open={open} onClose={onClose} title={student ? "Edit Data Murid" : "Tambah Murid"} testId="student-dialog">
      <form onSubmit={submit} className="space-y-4">
        <div className="space-y-2"><Label>Nama Lengkap</Label><Input value={f.name} onChange={(e) => set("name", e.target.value)} data-testid="student-name-input" /></div>
        <div className="grid sm:grid-cols-2 gap-4">
          <div className="space-y-2"><Label>NISN</Label><Input value={f.nisn} onChange={(e) => set("nisn", e.target.value)} data-testid="student-nisn-input" /></div>
          <div className="space-y-2"><Label>No. Urut (opsional)</Label><Input type="number" min="1" value={f.no} onChange={(e) => set("no", e.target.value)} data-testid="student-no-input" /></div>
          <div className="space-y-2"><Label>Jenis Kelamin</Label>
            <Pick value={f.gender} onChange={(v) => set("gender", v)} placeholder="Pilih" testId="student-gender-select" options={[{ value: "L", label: "Laki-laki (L)" }, { value: "P", label: "Perempuan (P)" }]} />
          </div>
          <div className="space-y-2"><Label>Agama</Label>
            <Pick value={f.religion} onChange={(v) => set("religion", v)} placeholder="Pilih" testId="student-religion-select" options={relOpts} />
          </div>
          <div className="space-y-2"><Label>Kelas</Label>
            <Pick value={f.class_name} onChange={(v) => set("class_name", v)} placeholder="Pilih kelas" testId="student-class-select" options={classes.map((c) => ({ value: c, label: c }))} />
          </div>
        </div>
        <Button type="submit" disabled={busy} className="w-full bg-[#0F2C59] hover:bg-[#163B72]" data-testid="student-submit-btn">{busy ? "Menyimpan..." : "Simpan"}</Button>
      </form>
    </FormDialog>
  );
};

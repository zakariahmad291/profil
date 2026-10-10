import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ChipSelect } from "@/components/ChipSelect";
import { PinInput } from "@/components/PinInput";
import { api, errMsg } from "@/lib/api";

const empty = { name: "", nip: "", subjects: [], classes: [], is_homeroom: false, homeroom_class: null };

const Field = ({ label, hint, children }) => (
  <div className="space-y-2">
    <Label className="text-[#0F172A] font-semibold">{label}</Label>
    {children}
    {hint && <p className="text-xs text-[#64748B]">{hint}</p>}
  </div>
);

export const TeacherForm = ({ initial, requirePin, onSubmit, submitLabel = "Simpan" }) => {
  const [master, setMaster] = useState({ subjects: [], classes: [] });
  const [f, setF] = useState({ ...empty, ...initial });
  const [pin, setPin] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k, v) => setF((s) => ({ ...s, [k]: v }));

  useEffect(() => {
    api.get("/master").then(({ data }) => setMaster({
      subjects: data.subjects.map((s) => s.name), classes: data.classes.map((c) => c.name),
    }));
  }, []);

  const validate = () => {
    if (!f.name.trim()) return "Nama lengkap wajib diisi";
    if (!f.nip.trim()) return "NIP wajib diisi";
    if (!f.subjects.length) return "Pilih minimal 1 mata pelajaran";
    if (!f.classes.length) return "Pilih minimal 1 kelas yang diampu";
    if (f.is_homeroom && !f.homeroom_class) return "Pilih kelas yang diwali";
    if ((requirePin || pin) && !/^\d{6}$/.test(pin)) return "PIN harus 6 digit angka";
    return null;
  };

  const submit = async (e) => {
    e.preventDefault();
    const v = validate();
    if (v) return toast.error(v);
    setBusy(true);
    try {
      await onSubmit({ ...f, homeroom_class: f.is_homeroom ? f.homeroom_class : null, pin: pin || null });
    } catch (err) {
      toast.error(errMsg(err));
    } finally { setBusy(false); }
  };

  return (
    <form onSubmit={submit} className="space-y-6" data-testid="teacher-form">
      <div className="grid sm:grid-cols-2 gap-5">
        <Field label="Nama Lengkap + Gelar">
          <Input value={f.name} onChange={(e) => set("name", e.target.value)} placeholder="cth. Siti Aminah, S.Pd." data-testid="form-name-input" />
        </Field>
        <Field label="NIP">
          <Input value={f.nip} onChange={(e) => set("nip", e.target.value)} placeholder="cth. 198501012010012001" data-testid="form-nip-input" />
        </Field>
      </div>
      <Field label="Mata Pelajaran" hint="Bisa memilih lebih dari satu">
        <ChipSelect options={master.subjects} value={f.subjects} onChange={(v) => set("subjects", v)} testPrefix="form-subject" />
      </Field>
      <Field label="Kelas yang Diampu">
        <ChipSelect options={master.classes} value={f.classes} onChange={(v) => set("classes", v)} testPrefix="form-class" compact />
      </Field>
      <div className="rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-4 space-y-4">
        <div className="flex items-center justify-between gap-4">
          <div>
            <div className="font-semibold text-[#0F172A]">Wali Kelas</div>
            <div className="text-xs text-[#64748B]">Aktifkan jika Anda menjadi wali kelas pada tahun ajaran ini</div>
          </div>
          <Switch checked={f.is_homeroom} onCheckedChange={(v) => set("is_homeroom", v)} data-testid="form-homeroom-switch" />
        </div>
        {f.is_homeroom && (
          <Select value={f.homeroom_class || ""} onValueChange={(v) => set("homeroom_class", v)}>
            <SelectTrigger className="bg-white" data-testid="form-homeroom-select"><SelectValue placeholder="Pilih kelas yang diwali" /></SelectTrigger>
            <SelectContent className="bg-white max-h-64">
              {master.classes.map((c) => (
                <SelectItem key={c} value={c} data-testid={`form-homeroom-option-${c}`}>{c}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        )}
      </div>
      <Field label={requirePin ? "PIN (6 digit angka)" : "PIN Baru (opsional)"} hint={requirePin ? "PIN digunakan untuk masuk ke profil Anda" : "Kosongkan jika tidak ingin mengubah PIN"}>
        <PinInput value={pin} onChange={setPin} testId="form-pin-input" />
      </Field>
      <Button type="submit" disabled={busy} className="w-full h-11 bg-[#0F2C59] hover:bg-[#163B72]" data-testid="form-submit-btn">
        {busy ? "Menyimpan..." : submitLabel}
      </Button>
    </form>
  );
};

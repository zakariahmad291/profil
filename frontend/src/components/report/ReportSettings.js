import { useEffect, useRef, useState } from "react";
import { Upload, Trash2, Save } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { api, errMsg } from "@/lib/api";

const FIELDS = [
  ["province", "Nama Provinsi", "cth. DKI Jakarta"],
  ["agency", "Nama Dinas / Instansi", "cth. Dinas Pendidikan"],
  ["school_name", "Nama Sekolah", "cth. SMP Negeri 37 Jakarta"],
  ["address", "Alamat Sekolah", "Alamat lengkap sekolah"],
  ["title", "Judul Raport", "cth. Laporan Hasil Belajar"],
  ["year_label", "Tahun Ajaran di Raport", "Kosongkan untuk mengikuti tahun ajaran aktif"],
  ["place", "Tempat Penerbitan", "cth. Jakarta"],
  ["principal_name", "Nama Kepala Sekolah", "Nama lengkap + gelar"],
  ["principal_nip", "NIP Kepala Sekolah", ""],
];

export const ReportSettings = () => {
  const [f, setF] = useState(null);
  const [busy, setBusy] = useState(false);
  const fileRef = useRef(null);
  const [subjects, setSubjects] = useState([]);
  useEffect(() => {
    api.get("/master").then(({ data }) => setSubjects(data.subjects.map((s) => s.name)));
  }, []);
  useEffect(() => {
    let alive = true;
    api.get("/report/settings").then(({ data }) => { if (alive) setF((cur) => cur || data); });
    return () => { alive = false; };
  }, []);
  if (!f) return null;
  const set = (k, v) => setF((s) => ({ ...s, [k]: v }));

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    const { logo, ...payload } = f;
    try { setF((await api.put("/admin/report/settings", payload)).data); toast.success("Pengaturan raport disimpan"); }
    catch (err) { toast.error(errMsg(err)); } finally { setBusy(false); }
  };

  const upload = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    const fd = new FormData(); fd.append("file", file);
    try { const { data } = await api.post("/admin/report/logo", fd); set("logo", data.logo); toast.success("Logo diunggah"); }
    catch (err) { toast.error(errMsg(err)); }
  };

  const removeLogo = async () => {
    try { await api.delete("/admin/report/logo"); set("logo", null); toast.success("Logo dihapus"); }
    catch (err) { toast.error(errMsg(err)); }
  };

  return (
    <form onSubmit={save} className="rounded-xl bg-white border border-[#E2E8F0] p-6 space-y-6 max-w-4xl" data-testid="report-settings">
      <div className="flex items-center gap-5">
        <div className="h-24 w-24 rounded-lg border border-dashed border-[#CBD5E1] grid place-items-center overflow-hidden bg-[#F8FAFC]">
          {f.logo ? <img src={f.logo} alt="Logo sekolah" className="max-h-full max-w-full object-contain" data-testid="report-logo-preview" /> : <span className="text-xs text-[#94A3B8]">Belum ada logo</span>}
        </div>
        <div className="space-y-2">
          <div className="font-semibold text-[#0F172A]">Logo Sekolah</div>
          <div className="flex gap-2">
            <Button type="button" variant="outline" onClick={() => fileRef.current?.click()} data-testid="report-logo-upload-btn"><Upload className="h-4 w-4 mr-1" />Upload Logo</Button>
            {f.logo && <Button type="button" variant="ghost" onClick={removeLogo} data-testid="report-logo-delete-btn"><Trash2 className="h-4 w-4 text-[#DC2626]" /></Button>}
          </div>
          <p className="text-xs text-[#64748B]">PNG atau JPG, maksimal 1 MB</p>
          <input ref={fileRef} type="file" accept="image/png,image/jpeg" className="hidden" onChange={upload} data-testid="report-logo-input" />
        </div>
      </div>
      <div className="grid sm:grid-cols-2 gap-5">
        {FIELDS.map(([k, label, ph]) => (
          <div key={k} className="space-y-2">
            <Label>{label}</Label>
            <Input value={f[k] || ""} placeholder={ph} onChange={(e) => set(k, e.target.value)} data-testid={`report-setting-${k}`} />
          </div>
        ))}
        <div className="space-y-2">
          <Label>Tanggal Penerbitan</Label>
          <Input type="date" value={f.issue_date || ""} onChange={(e) => set("issue_date", e.target.value)} data-testid="report-setting-issue_date" />
        </div>
      </div>
      <div className="space-y-2">
        <Label>Informasi Sekolah Lainnya</Label>
        <Textarea rows={3} value={f.other_info || ""} placeholder="cth. Telp. (021) xxxx · Email · Website · NPSN (satu baris per info)" onChange={(e) => set("other_info", e.target.value)} data-testid="report-setting-other_info" />
      </div>
      <div className="space-y-3">
        <div>
          <div className="font-semibold text-[#0F172A]">KKTP per Mata Pelajaran</div>
          <p className="text-xs text-[#64748B]">Kosongkan untuk memakai KKTP default.</p>
        </div>
        <div className="flex items-center gap-3">
          <Label className="w-40">KKTP Default</Label>
          <Input className="w-24 text-center" value={f.default_kktp || ""} onChange={(e) => set("default_kktp", e.target.value)} data-testid="report-setting-default_kktp" />
        </div>
        <div className="grid sm:grid-cols-2 gap-x-6 gap-y-2">
          {subjects.map((s) => (
            <div key={s} className="flex items-center gap-3">
              <span className="flex-1 text-sm text-[#334155]">{s}</span>
              <Input className="w-20 h-9 text-center" placeholder={f.default_kktp || "75"} value={(f.kktp || {})[s] || ""}
                onChange={(e) => set("kktp", { ...(f.kktp || {}), [s]: e.target.value })} data-testid={`report-kktp-${s.replace(/[^a-zA-Z0-9]+/g, "-").toLowerCase()}`} />
            </div>
          ))}
        </div>
      </div>
      <Button type="submit" disabled={busy} className="bg-[#0F2C59] hover:bg-[#163B72]" data-testid="report-settings-save-btn"><Save className="h-4 w-4 mr-1" />{busy ? "Menyimpan..." : "Simpan Pengaturan"}</Button>
    </form>
  );
};

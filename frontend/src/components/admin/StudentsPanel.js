import { useCallback, useEffect, useRef, useState } from "react";
import { Download, Upload, Plus, Pencil, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { StudentDialog } from "@/components/admin/StudentDialog";
import { yearLabel } from "@/components/AppHeader";
import { api, errMsg } from "@/lib/api";

const VIEWS = [{ id: "class", label: "Per Kelas" }, { id: "7", label: "Seluruh Kelas 7" }, { id: "8", label: "Seluruh Kelas 8" }, { id: "9", label: "Seluruh Kelas 9" }, { id: "all", label: "Semua Kelas (7, 8, 9)" }];

const ViewTabs = ({ value, onChange, counts }) => {
  const total = (g) => Object.entries(counts).filter(([c]) => g === "all" || new RegExp(`^${g}(?!\\d)`).test(c)).reduce((s, [, n]) => s + n, 0);
  return (
    <div className="inline-flex flex-wrap gap-1 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] p-1" data-testid="student-view-switch">
      {VIEWS.map((v) => (
        <button key={v.id} onClick={() => onChange(v.id)} data-testid={`student-view-${v.id}`}
          className={`rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${value === v.id ? "bg-white text-[#0F2C59] shadow-sm" : "text-[#64748B] hover:text-[#0F2C59]"}`}>
          {v.label}{v.id !== "class" && <span className="ml-1 text-[#94A3B8]">({total(v.id)})</span>}
        </button>
      ))}
    </div>
  );
};

const ClassTabs = ({ classes, counts, value, onChange }) => (
  <div className="flex flex-wrap gap-2" data-testid="student-class-filter">
    {classes.map((c) => (
      <button key={c} onClick={() => onChange(c)} data-testid={`student-class-tab-${c}`}
        className={`rounded-full border px-3 py-1.5 text-sm transition-colors ${value === c ? "bg-[#0F2C59] border-[#0F2C59] text-white" : "bg-white border-[#CBD5E1] text-[#334155] hover:border-[#0F2C59]"}`}>
        {c} <span className={value === c ? "text-white/70" : "text-[#94A3B8]"}>({counts[c] || 0})</span>
      </button>
    ))}
  </div>
);

export const StudentsPanel = ({ year }) => {
  const [classes, setClasses] = useState([]);
  const [counts, setCounts] = useState({});
  const [cls, setCls] = useState("");
  const [view, setView] = useState("class");
  const [rows, setRows] = useState([]);
  const [dialog, setDialog] = useState(null);
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef(null);

  useEffect(() => {
    api.get("/master").then(({ data }) => { const c = data.classes.map((x) => x.name); setClasses(c); setCls((v) => v || c[0] || ""); });
  }, []);

  const load = useCallback(async () => {
    const { data } = await api.get("/admin/students/summary");
    setCounts(data);
    if (view !== "class") setRows((await api.get("/admin/students", { params: view === "all" ? {} : { grade: view } })).data);
    else if (cls) setRows((await api.get("/admin/students", { params: { class_name: cls } })).data);
  }, [cls, view]);
  useEffect(() => { load(); }, [load]);

  const downloadTemplate = async () => {
    const { data } = await api.get("/admin/students/template", { responseType: "blob" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(data); a.download = "template_data_murid.xlsx"; a.click();
    URL.revokeObjectURL(a.href);
  };

  const upload = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData(); fd.append("file", file);
      const { data } = await api.post("/admin/students/upload", fd);
      toast.success(`Upload selesai: ${data.inserted} murid baru, ${data.updated} diperbarui`);
      if (data.errors.length) toast.warning(`${data.errors.length} baris dilewati: ` + data.errors.slice(0, 5).map((x) => `baris ${x.row} (${x.message})`).join("; "), { duration: 10000 });
      load();
    } catch (err) { toast.error(errMsg(err)); } finally { setUploading(false); }
  };

  const remove = async (s) => {
    if (!window.confirm(`Hapus murid ${s.name}?`)) return;
    try { await api.delete(`/admin/students/${s.id}`); toast.success("Murid dihapus"); load(); } catch (err) { toast.error(errMsg(err)); }
  };

  return (
    <div className="rounded-xl bg-white border border-[#E2E8F0]" data-testid="students-panel">
      <div className="p-5 border-b border-[#E2E8F0] space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center gap-3">
          <h3 className="font-heading text-xl font-semibold text-[#1E3A8A] mr-auto">Data Murid · TA {yearLabel(year)}</h3>
          <Button variant="outline" onClick={downloadTemplate} data-testid="download-template-btn"><Download className="h-4 w-4 mr-1" />Unduh Template</Button>
          <Button variant="outline" disabled={uploading} onClick={() => fileRef.current?.click()} data-testid="upload-students-btn"><Upload className="h-4 w-4 mr-1" />{uploading ? "Mengunggah..." : "Upload Excel"}</Button>
          <input ref={fileRef} type="file" accept=".xlsx" className="hidden" onChange={upload} data-testid="upload-students-input" />
          <Button className="bg-[#0F2C59] hover:bg-[#163B72]" onClick={() => setDialog({})} data-testid="add-student-btn"><Plus className="h-4 w-4 mr-1" />Tambah Murid</Button>
        </div>
        <ViewTabs value={view} onChange={setView} counts={counts} />
        {view === "class" && <ClassTabs classes={classes} counts={counts} value={cls} onChange={setCls} />}
      </div>
      <div className="overflow-x-auto">
        <Table>
          <TableHeader><TableRow>
            <TableHead className="w-14">No</TableHead><TableHead>Nama Lengkap</TableHead><TableHead>Jenis Kelamin</TableHead>
            <TableHead>Agama</TableHead><TableHead>NISN</TableHead><TableHead>Kelas</TableHead><TableHead className="text-right">Aksi</TableHead>
          </TableRow></TableHeader>
          <TableBody>
            {rows.length === 0 && <TableRow><TableCell colSpan={7} className="text-center text-[#64748B] py-10" data-testid="students-empty">{view === "class" ? `Belum ada murid di kelas ${cls}` : "Belum ada murid"}</TableCell></TableRow>}
            {rows.map((s, i) => (
              <TableRow key={s.id} data-testid={`student-row-${s.id}`}>
                <TableCell data-testid={`student-row-no-${i + 1}`}>{i + 1}</TableCell>
                <TableCell className="font-medium text-[#0F172A]">{s.name}</TableCell>
                <TableCell>{s.gender}</TableCell><TableCell>{s.religion}</TableCell>
                <TableCell className="font-mono-pin text-xs">{s.nisn}</TableCell><TableCell>{s.class_name}</TableCell>
                <TableCell className="text-right whitespace-nowrap">
                  <Button size="icon" variant="ghost" onClick={() => setDialog({ student: s })} data-testid={`edit-student-btn-${s.id}`}><Pencil className="h-4 w-4" /></Button>
                  <Button size="icon" variant="ghost" onClick={() => remove(s)} data-testid={`delete-student-btn-${s.id}`}><Trash2 className="h-4 w-4 text-[#DC2626]" /></Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <StudentDialog open={!!dialog} student={dialog?.student} classes={classes} defaultClass={cls}
        onClose={() => setDialog(null)} onSaved={() => { setDialog(null); load(); }} />
    </div>
  );
};

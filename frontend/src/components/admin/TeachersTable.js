import { useCallback, useEffect, useState } from "react";
import { Eye, EyeOff, Pencil, RotateCcw, Trash2, Search } from "lucide-react";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { FormDialog } from "@/components/FormDialog";
import { TeacherForm } from "@/components/TeacherForm";
import { ResetPinDialog } from "@/components/admin/ResetPinDialog";
import { yearLabel } from "@/components/AppHeader";
import { api, errMsg } from "@/lib/api";

const PinCell = ({ t }) => {
  const [show, setShow] = useState(false);
  return (
    <div className="flex items-center gap-2">
      <span className="font-mono-pin text-[#0F2C59]" data-testid={`pin-value-${t.id}`}>{show ? t.pin : "••••••"}</span>
      <button onClick={() => setShow((s) => !s)} className="text-slate-400 hover:text-[#0F2C59]" data-testid={`view-pin-btn-${t.id}`} aria-label="Lihat PIN">
        {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
      </button>
    </div>
  );
};

export const TeachersTable = ({ year }) => {
  const [rows, setRows] = useState([]);
  const [q, setQ] = useState("");
  const [editing, setEditing] = useState(null);
  const [resetting, setResetting] = useState(null);

  const load = useCallback(() => api.get("/admin/teachers", { params: { year } }).then(({ data }) => setRows(data)), [year]);
  useEffect(() => { load(); }, [load]);

  const save = async (payload) => {
    await api.put(`/admin/teachers/${editing.id}`, { ...payload, year });
    toast.success("Data guru diperbarui");
    setEditing(null); load();
  };
  const remove = async (t) => {
    if (!window.confirm(`Hapus profil ${t.name}? Semua data tahun ajaran guru ini akan terhapus.`)) return;
    try { await api.delete(`/admin/teachers/${t.id}`); toast.success("Profil dihapus"); load(); } catch (e) { toast.error(errMsg(e)); }
  };

  const ql = q.toLowerCase();
  const filtered = rows.filter((t) => [t.name, t.nip, ...(t.assignment?.subjects || []), ...(t.assignment?.classes || [])].join(" ").toLowerCase().includes(ql));

  return (
    <div className="rounded-xl bg-white border border-[#E2E8F0]" data-testid="teachers-table">
      <div className="p-5 flex flex-col sm:flex-row sm:items-center gap-4 border-b border-[#E2E8F0]">
        <h3 className="font-heading text-xl font-semibold text-[#1E3A8A] mr-auto">Data Guru <span className="text-sm text-[#64748B] font-normal">({rows.length})</span></h3>
        <div className="relative sm:w-72">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
          <Input className="pl-9" placeholder="Cari nama, NIP, mapel, kelas" value={q} onChange={(e) => setQ(e.target.value)} data-testid="teachers-search-input" />
        </div>
      </div>
      <div className="overflow-x-auto">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Nama</TableHead><TableHead>NIP</TableHead><TableHead>Mata Pelajaran</TableHead>
              <TableHead>Kelas Diampu</TableHead><TableHead>Wali Kelas</TableHead><TableHead>PIN</TableHead><TableHead className="text-right">Aksi</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filtered.length === 0 && (
              <TableRow><TableCell colSpan={7} className="text-center text-[#64748B] py-10" data-testid="teachers-empty">Belum ada data guru</TableCell></TableRow>
            )}
            {filtered.map((t) => (
              <TableRow key={t.id} data-testid={`teacher-row-${t.id}`}>
                <TableCell className="font-medium text-[#0F172A] min-w-[180px]">{t.name}</TableCell>
                <TableCell className="font-mono-pin text-xs">{t.nip}</TableCell>
                <TableCell className="max-w-[240px] text-sm">{t.assignment ? (t.assignment.teaching || []).map((x) => <div key={x.subject}>{x.subject} <span className="text-[#64748B]">({x.classes.join(", ")})</span></div>) : <span className="text-slate-400 italic">Belum terdata di TA {yearLabel(year)}</span>}</TableCell>
                <TableCell className="max-w-[180px] text-sm">{t.assignment?.classes.join(", ")}</TableCell>
                <TableCell>{t.assignment?.is_homeroom ? <span className="text-xs font-semibold bg-[#FEF3C7] text-[#B45309] rounded-full px-2.5 py-0.5">{t.assignment.homeroom_class}</span> : "—"}</TableCell>
                <TableCell><PinCell t={t} /></TableCell>
                <TableCell className="text-right whitespace-nowrap">
                  <Button size="icon" variant="ghost" onClick={() => setEditing(t)} data-testid={`edit-teacher-btn-${t.id}`}><Pencil className="h-4 w-4" /></Button>
                  <Button size="icon" variant="ghost" onClick={() => setResetting(t)} data-testid={`reset-pin-btn-${t.id}`}><RotateCcw className="h-4 w-4 text-[#D97706]" /></Button>
                  <Button size="icon" variant="ghost" onClick={() => remove(t)} data-testid={`delete-teacher-btn-${t.id}`}><Trash2 className="h-4 w-4 text-[#DC2626]" /></Button>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
      <FormDialog open={!!editing} onClose={() => setEditing(null)} title="Edit Data Guru" description={`Tahun Ajaran ${yearLabel(year)}`} testId="admin-edit-teacher-dialog">
        {editing && <TeacherForm initial={{ name: editing.name, nip: editing.nip, ...(editing.assignment || {}) }} onSubmit={save} />}
      </FormDialog>
      <ResetPinDialog teacher={resetting} onClose={() => setResetting(null)} onDone={load} />
    </div>
  );
};

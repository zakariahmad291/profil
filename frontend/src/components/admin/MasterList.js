import { useCallback, useEffect, useState } from "react";
import { Plus, Pencil, Trash2, Check, X } from "lucide-react";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { api, errMsg } from "@/lib/api";

const Row = ({ item, kind, onChanged }) => {
  const [edit, setEdit] = useState(false);
  const [name, setName] = useState(item.name);
  const run = async (fn, ok) => {
    try { await fn(); toast.success(ok); setEdit(false); onChanged(); } catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <li className="flex items-center gap-3 py-3 px-4" data-testid={`master-row-${item.id}`}>
      {edit ? (
        <Input value={name} onChange={(e) => setName(e.target.value)} className="h-9" data-testid={`master-edit-input-${item.id}`} />
      ) : (
        <span className="mr-auto text-[#0F172A]">{item.name}</span>
      )}
      {edit ? (
        <>
          <Button size="icon" variant="ghost" onClick={() => run(() => api.put(`/admin/${kind}/${item.id}`, { name }), "Data diperbarui")} data-testid={`master-save-${item.id}`}><Check className="h-4 w-4 text-[#059669]" /></Button>
          <Button size="icon" variant="ghost" onClick={() => { setEdit(false); setName(item.name); }} data-testid={`master-cancel-${item.id}`}><X className="h-4 w-4" /></Button>
        </>
      ) : (
        <>
          <Button size="icon" variant="ghost" onClick={() => setEdit(true)} data-testid={`master-edit-${item.id}`}><Pencil className="h-4 w-4" /></Button>
          <Button size="icon" variant="ghost" onClick={() => window.confirm(`Hapus "${item.name}"?`) && run(() => api.delete(`/admin/${kind}/${item.id}`), "Data dihapus")} data-testid={`master-delete-${item.id}`}><Trash2 className="h-4 w-4 text-[#DC2626]" /></Button>
        </>
      )}
    </li>
  );
};

export const MasterList = ({ kind, title }) => {
  const [items, setItems] = useState([]);
  const [name, setName] = useState("");
  const load = useCallback(() => api.get("/master").then(({ data }) => setItems(kind === "classes" ? data.classes : data.subjects)), [kind]);
  useEffect(() => { load(); }, [load]);

  const add = async (e) => {
    e.preventDefault();
    if (!name.trim()) return;
    try { await api.post(`/admin/${kind}`, { name }); setName(""); toast.success("Data ditambahkan"); load(); } catch (err) { toast.error(errMsg(err)); }
  };

  return (
    <div className="rounded-xl bg-white border border-[#E2E8F0] max-w-2xl" data-testid={`master-list-${kind}`}>
      <div className="p-5 border-b border-[#E2E8F0]">
        <h3 className="font-heading text-xl font-semibold text-[#1E3A8A]">{title} <span className="text-sm text-[#64748B] font-normal">({items.length})</span></h3>
        <form onSubmit={add} className="flex gap-2 mt-4">
          <Input value={name} onChange={(e) => setName(e.target.value)} placeholder={kind === "classes" ? "cth. 7I" : "cth. Seni Budaya"} data-testid={`master-add-input-${kind}`} />
          <Button type="submit" className="bg-[#0F2C59] hover:bg-[#163B72]" data-testid={`master-add-btn-${kind}`}><Plus className="h-4 w-4 mr-1" />Tambah</Button>
        </form>
      </div>
      <ul className="divide-y divide-[#E2E8F0]">
        {items.map((it) => <Row key={it.id} item={it} kind={kind} onChanged={load} />)}
      </ul>
    </div>
  );
};

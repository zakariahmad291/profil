import { useState } from "react";
import { Printer, FileText, MessageSquare } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { api, errMsg } from "@/lib/api";

const empty = { sick: "", permit: "", absent: "", note: "" };

export const StudentNoteRow = ({ st, idx, ctx, initial, busy, onPrint, onDownload }) => {
  const [n, setN] = useState({ ...empty, ...initial });
  const [saved, setSaved] = useState({ ...empty, ...initial });
  const [open, setOpen] = useState(false);

  const persist = async (next = n) => {
    if (JSON.stringify(next) === JSON.stringify(saved)) return;
    try { await api.put("/report/notes", { ...ctx, student_id: st.id, ...next }); setSaved(next); }
    catch (e) { toast.error(errMsg(e)); }
  };
  const num = (k) => (
    <Input value={n[k]} inputMode="numeric" onChange={(e) => setN((p) => ({ ...p, [k]: e.target.value.replace(/\D/g, "").slice(0, 3) }))}
      onBlur={() => persist()} className="h-8 w-14 text-center px-1" data-testid={`report-${k}-input-${idx}`} />
  );

  return (
    <li className="px-5 py-2.5" data-testid={`report-student-${idx}`}>
      <div className="flex flex-wrap items-center gap-3">
        <span className="w-8 text-[#64748B]">{idx}</span>
        <span className="mr-auto font-medium text-[#0F172A] min-w-[180px]">{st.name}</span>
        <div className="flex items-center gap-1.5 text-xs text-[#64748B]">
          <span>S</span>{num("sick")}<span>I</span>{num("permit")}<span>A</span>{num("absent")}
        </div>
        <Button size="sm" variant={n.note ? "secondary" : "ghost"} onClick={() => setOpen((o) => !o)} data-testid={`report-note-toggle-${idx}`}>
          <MessageSquare className="h-4 w-4 mr-1" />Catatan
        </Button>
        <Button size="sm" variant="ghost" disabled={busy} onClick={onPrint} data-testid={`report-print-student-${idx}`}><Printer className="h-4 w-4" /></Button>
        <Button size="sm" variant="ghost" disabled={busy} onClick={onDownload} data-testid={`report-download-student-${idx}`}><FileText className="h-4 w-4 mr-1" />PDF</Button>
      </div>
      {open && (
        <Textarea rows={3} maxLength={300} className="mt-2" placeholder="Catatan wali kelas untuk murid ini (maks. 300 karakter)" value={n.note}
          onChange={(e) => setN((p) => ({ ...p, note: e.target.value }))} onBlur={() => persist()} data-testid={`report-note-input-${idx}`} />
      )}
    </li>
  );
};

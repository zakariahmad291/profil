import { useState } from "react";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { api, errMsg } from "@/lib/api";

const cellCls = "border border-[#CBD5E1] px-2 py-1.5";
const headCls = `${cellCls} bg-[#0F2C59] text-white font-semibold text-center`;

const RecapHead = ({ groups }) => (
  <thead>
    <tr>
      <th rowSpan={2} className={`${headCls} w-12`}>No</th>
      <th rowSpan={2} className={`${headCls} text-left min-w-[220px]`}>Nama Murid</th>
      {groups.map(([title, list]) => <th key={title} colSpan={Math.max(list.length, 1)} className={headCls} data-testid={`recap-head-${title.toLowerCase()}`}>{title}</th>)}
    </tr>
    <tr>
      {groups.map(([title, list]) => (list.length ? list.map((a) => (
        <th key={a.id} title={a.description} className={`${headCls} bg-[#163B72] min-w-[56px]`} data-testid={`recap-sub-${a.label}`}>{a.label}</th>
      )) : <th key={title} className={`${headCls} bg-[#163B72]`}>-</th>))}
    </tr>
  </thead>
);

export const RecapTable = ({ students, assessments, context }) => {
  const [busy, setBusy] = useState(false);
  const groups = [["Formatif", assessments.filter((a) => a.type === "formatif")], ["Sumatif", assessments.filter((a) => a.type === "sumatif")]];
  const cols = groups.flatMap(([, list]) => (list.length ? list : [null]));

  const download = async () => {
    setBusy(true);
    try {
      const { data, headers } = await api.get("/grades/recap/export", { params: context, responseType: "blob" });
      const name = /filename="([^"]+)"/.exec(headers["content-disposition"] || "")?.[1] || "rekap_nilai.xlsx";
      const a = document.createElement("a");
      a.href = URL.createObjectURL(data); a.download = name; a.click();
      URL.revokeObjectURL(a.href);
    } catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };

  return (
    <section className="rounded-xl bg-white border border-[#E2E8F0]" data-testid="recap-panel">
      <div className="p-5 border-b border-[#E2E8F0] flex flex-col sm:flex-row sm:items-center gap-3">
        <div className="mr-auto">
          <h3 className="font-heading text-xl font-semibold text-[#1E3A8A]">Rekap Nilai</h3>
          <p className="text-sm text-[#64748B]" data-testid="recap-context">{context.subject} — Kelas {context.class_name} · Semester {context.semester === "ganjil" ? "Ganjil" : "Genap"}</p>
        </div>
        <Button onClick={download} disabled={busy} className="bg-[#059669] hover:bg-[#047857] text-white" data-testid="recap-download-btn">
          <Download className="h-4 w-4 mr-1" />{busy ? "Menyiapkan..." : "Unduh Excel"}
        </Button>
      </div>
      <div className="p-5 overflow-x-auto">
        <table className="w-full text-sm border-collapse" data-testid="recap-table">
          <RecapHead groups={groups} />
          <tbody>
            {students.length === 0 && <tr><td colSpan={2 + cols.length} className={`${cellCls} text-center text-[#64748B] py-8`}>Belum ada murid</td></tr>}
            {students.map((s, i) => (
              <tr key={s.id} className="even:bg-[#F8FAFC]" data-testid={`recap-row-${i + 1}`}>
                <td className={`${cellCls} text-center`}>{i + 1}</td>
                <td className={`${cellCls} font-medium text-[#0F172A]`}>{s.name}</td>
                {cols.map((a, j) => <td key={a?.id || j} className={`${cellCls} text-center font-mono-pin`}>{a ? a.scores[s.id] || "" : ""}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
};

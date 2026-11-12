import { useEffect, useState } from "react";
import { Download } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { ClassSemesterPicker } from "@/components/report/ClassSemesterPicker";
import { api, errMsg } from "@/lib/api";
import { fetchFile } from "@/lib/download";

const cell = "border border-[#CBD5E1] px-2 py-1.5";
const head = `${cell} bg-[#0F2C59] text-white font-semibold text-center`;

const LegerTable = ({ data }) => {
  const cols = data.subjects.flatMap((s) => s.columns);
  return (
    <div className="overflow-x-auto">
      <table className="text-sm border-collapse min-w-full" data-testid="leger-table">
        <thead>
          <tr>
            <th rowSpan={2} className={head}>No</th>
            <th rowSpan={2} className={head}>NISN</th>
            <th rowSpan={2} className={`${head} text-left min-w-[200px]`}>Nama Murid</th>
            {data.subjects.map((s) => <th key={s.subject} colSpan={s.columns.length} className={head} data-testid={`leger-subject-${s.subject.replace(/[^a-zA-Z0-9]+/g, "-").toLowerCase()}`}>{s.subject}</th>)}
          </tr>
          <tr>{cols.map((a) => <th key={a.id} title={a.description} className={`${head} bg-[#163B72] min-w-[48px]`}>{a.label}</th>)}</tr>
        </thead>
        <tbody>
          {data.students.map((st, i) => (
            <tr key={st.id} className="even:bg-[#F8FAFC]" data-testid={`leger-row-${i + 1}`}>
              <td className={`${cell} text-center`}>{i + 1}</td>
              <td className={`${cell} font-mono-pin text-xs`}>{st.nisn}</td>
              <td className={`${cell} font-medium text-[#0F172A] whitespace-nowrap`}>{st.name}</td>
              {cols.map((a) => <td key={a.id} className={`${cell} text-center font-mono-pin`}>{a.scores[st.id] || ""}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export const LegerPanel = ({ fixedClass }) => {
  const [semester, setSemester] = useState("");
  const [cls, setCls] = useState(fixedClass || "");
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!semester || !cls) return;
    let alive = true;
    setData(null);
    api.get("/leger", { params: { semester, class_name: cls } })
      .then(({ data: d }) => { if (alive) setData(d); })
      .catch((e) => toast.error(errMsg(e)));
    return () => { alive = false; };
  }, [semester, cls]);

  const download = async () => {
    setBusy(true);
    try { await fetchFile("/leger/export", { semester, class_name: cls }, `Leger_${cls}.xlsx`); }
    catch (e) { toast.error(errMsg(e)); } finally { setBusy(false); }
  };

  return (
    <div className="space-y-6" data-testid="leger-panel">
      <ClassSemesterPicker semester={semester} setSemester={setSemester} cls={cls} setCls={setCls} fixedClass={fixedClass} prefix="leger" />
      {data && (
        <section className="rounded-xl bg-white border border-[#E2E8F0]">
          <div className="p-5 border-b border-[#E2E8F0] flex flex-col sm:flex-row sm:items-center gap-3">
            <div className="mr-auto">
              <h3 className="font-heading text-xl font-semibold text-[#1E3A8A]">Pratinjau Leger Nilai</h3>
              <p className="text-sm text-[#64748B]">Kelas {cls} · Semester {semester === "ganjil" ? "Ganjil" : "Genap"} · {data.subjects.length} mapel</p>
            </div>
            <Button onClick={download} disabled={busy} className="bg-[#059669] hover:bg-[#047857] text-white" data-testid="leger-download-btn">
              <Download className="h-4 w-4 mr-1" />{busy ? "Menyiapkan..." : "Unduh Excel"}
            </Button>
          </div>
          <div className="p-5">
            {data.students.length === 0 ? <p className="text-[#64748B]" data-testid="leger-empty">Belum ada murid di kelas ini</p>
              : data.subjects.length === 0 ? <p className="text-[#64748B]" data-testid="leger-no-grades">Belum ada nilai pada semester ini</p>
              : <LegerTable data={data} />}
          </div>
        </section>
      )}
    </div>
  );
};

import { useEffect, useState } from "react";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { RecapTable } from "@/components/grades/RecapTable";
import { api, errMsg } from "@/lib/api";

const Pick = ({ label, value, onChange, options, testId }) => (
  <div className="space-y-2">
    <div className="text-sm font-semibold text-[#0F172A]">{label}</div>
    <Select value={value || undefined} onValueChange={(v) => v && onChange(v)}>
      <SelectTrigger className="bg-white" data-testid={testId}><SelectValue placeholder={`Pilih ${label.toLowerCase()}`} /></SelectTrigger>
      <SelectContent className="bg-white max-h-72">
        {options.map((o) => <SelectItem key={o.value} value={o.value} data-testid={`${testId}-option-${o.value.replace(/[^a-zA-Z0-9]+/g, "-").toLowerCase()}`}>{o.label}</SelectItem>)}
      </SelectContent>
    </Select>
  </div>
);

export const AdminRecap = () => {
  const [master, setMaster] = useState({ subjects: [], classes: [] });
  const [ctx, setCtx] = useState({ semester: "", subject: "", class_name: "" });
  const [sheet, setSheet] = useState(null);
  const [error, setError] = useState("");
  const set = (k, v) => setCtx((c) => ({ ...c, [k]: v }));
  const ready = ctx.semester && ctx.subject && ctx.class_name;

  useEffect(() => {
    api.get("/master").then(({ data }) => setMaster({ subjects: data.subjects.map((s) => s.name), classes: data.classes.map((c) => c.name) }));
  }, []);

  useEffect(() => {
    if (!ready) return;
    let alive = true;
    setError(""); setSheet(null);
    api.get("/grades/sheet", { params: ctx })
      .then(({ data }) => { if (alive) setSheet(data); })
      .catch((e) => { if (alive) { setSheet(null); setError(errMsg(e)); } });
    return () => { alive = false; };
  }, [ctx, ready]);

  const opts = (list) => list.map((x) => ({ value: x, label: x }));

  return (
    <div className="space-y-6" data-testid="admin-recap">
      <div className="rounded-xl bg-white border border-[#E2E8F0] p-5 grid sm:grid-cols-3 gap-4">
        <Pick label="Semester" value={ctx.semester} onChange={(v) => set("semester", v)} testId="recap-semester-select" options={[{ value: "ganjil", label: "Ganjil" }, { value: "genap", label: "Genap" }]} />
        <Pick label="Mata Pelajaran" value={ctx.subject} onChange={(v) => set("subject", v)} testId="recap-subject-select" options={opts(master.subjects)} />
        <Pick label="Kelas" value={ctx.class_name} onChange={(v) => set("class_name", v)} testId="recap-class-select" options={opts(master.classes)} />
      </div>
      {error && <p className="text-[#DC2626]" data-testid="recap-error">{error}</p>}
      {ready && sheet && <RecapTable students={sheet.students} assessments={sheet.assessments} context={ctx} />}
    </div>
  );
};

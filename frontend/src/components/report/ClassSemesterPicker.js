import { useEffect, useState } from "react";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { api } from "@/lib/api";

const btn = (on) => `rounded-lg border px-5 h-10 text-sm font-semibold transition-colors ${on ? "bg-[#0F2C59] text-white border-[#0F2C59]" : "bg-white border-[#CBD5E1] text-[#334155] hover:border-[#0F2C59]"}`;

export const ClassSemesterPicker = ({ semester, setSemester, cls, setCls, fixedClass, prefix }) => {
  const [classes, setClasses] = useState([]);
  useEffect(() => {
    if (!fixedClass) api.get("/master").then(({ data }) => setClasses(data.classes.map((c) => c.name)));
  }, [fixedClass]);

  return (
    <section className="rounded-xl bg-white border border-[#E2E8F0] p-5 flex flex-col sm:flex-row gap-6 sm:items-end">
      <div className="space-y-2">
        <div className="text-sm font-semibold text-[#0F172A]">Semester</div>
        <div className="flex gap-2">
          {[["ganjil", "Ganjil"], ["genap", "Genap"]].map(([id, label]) => (
            <button key={id} onClick={() => setSemester(id)} className={btn(semester === id)} data-testid={`${prefix}-semester-${id}-btn`}>{label}</button>
          ))}
        </div>
      </div>
      <div className="space-y-2 sm:w-56">
        <div className="text-sm font-semibold text-[#0F172A]">Kelas</div>
        {fixedClass ? (
          <div className="h-10 px-4 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] flex items-center font-semibold text-[#0F2C59]" data-testid={`${prefix}-fixed-class`}>{fixedClass}</div>
        ) : (
          <Select value={cls || undefined} onValueChange={(v) => v && setCls(v)}>
            <SelectTrigger className="bg-white h-10" data-testid={`${prefix}-class-select`}><SelectValue placeholder="Pilih kelas" /></SelectTrigger>
            <SelectContent className="bg-white max-h-72">
              {classes.map((c) => <SelectItem key={c} value={c} data-testid={`${prefix}-class-option-${c}`}>{c}</SelectItem>)}
            </SelectContent>
          </Select>
        )}
      </div>
    </section>
  );
};

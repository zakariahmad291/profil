import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { CalendarDays, ArrowRight } from "lucide-react";
import { AppHeader } from "@/components/AppHeader";
import { useApp } from "@/context/AppContext";
import { api } from "@/lib/api";

export default function YearPage() {
  const { chooseYear, year: current } = useApp();
  const nav = useNavigate();
  const [years, setYears] = useState([]);

  useEffect(() => { api.get("/academic-years").then(({ data }) => setYears(data)); }, []);

  const pick = (id) => { chooseYear(id); nav("/profil"); };

  return (
    <div className="min-h-screen">
      <AppHeader />
      <main className="max-w-5xl mx-auto px-4 sm:px-8 py-14">
        <p className="text-xs uppercase tracking-[0.25em] text-[#D97706] font-semibold">Langkah 1 dari 2</p>
        <h1 className="font-heading text-4xl sm:text-5xl font-extrabold tracking-tight text-[#0F2C59] mt-2">Pilih Tahun Ajaran</h1>
        <p className="text-[#64748B] mt-3 max-w-xl">Tahun ajaran baru otomatis tersedia setiap tanggal 1 Juli.</p>
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5 mt-10">
          {years.map((y, i) => (
            <button
              key={y.id}
              onClick={() => pick(y.id)}
              style={{ animationDelay: `${i * 60}ms` }}
              data-testid={`year-card-${y.id}`}
              className={`fade-up group text-left rounded-xl bg-white border p-6 shadow-[0_4px_20px_-2px_rgba(15,44,89,0.08)] hover:shadow-[0_12px_30px_-4px_rgba(15,44,89,0.15)] hover:-translate-y-1 transition-[transform,box-shadow] duration-300 ${
                current === y.id ? "border-[#D97706]" : "border-[#E2E8F0]"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="h-10 w-10 rounded-md bg-[#0F2C59]/5 text-[#0F2C59] grid place-items-center"><CalendarDays className="h-5 w-5" /></div>
                {y.active && <span className="text-xs font-semibold uppercase tracking-wider bg-[#FEF3C7] text-[#B45309] rounded-full px-2.5 py-1" data-testid={`year-active-badge-${y.id}`}>Aktif</span>}
              </div>
              <div className="font-heading text-3xl font-bold text-[#0F2C59] mt-6">{y.label}</div>
              <div className="flex items-center gap-1 text-sm text-[#64748B] mt-1 group-hover:text-[#D97706] transition-colors">
                Pilih tahun ajaran <ArrowRight className="h-4 w-4" />
              </div>
            </button>
          ))}
        </div>
      </main>
    </div>
  );
}

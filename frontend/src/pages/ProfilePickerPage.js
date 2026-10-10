import { useCallback, useEffect, useState } from "react";
import { ShieldCheck, Plus } from "lucide-react";
import { toast } from "sonner";
import { AppHeader, yearLabel } from "@/components/AppHeader";
import { PinDialog } from "@/components/PinDialog";
import { FormDialog } from "@/components/FormDialog";
import { TeacherForm } from "@/components/TeacherForm";
import { useApp } from "@/context/AppContext";
import { api } from "@/lib/api";

const initials = (n) => n.replace(/,.*$/, "").split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0]).join("").toUpperCase();

const cardCls = "fade-up group flex flex-col items-center text-center rounded-xl bg-white border border-[#E2E8F0] p-6 hover:ring-4 hover:ring-[#D97706]/40 hover:-translate-y-1 transition-[transform,box-shadow] duration-200";

const TeacherCard = ({ t, onClick, delay }) => (
  <button onClick={onClick} className={cardCls} style={{ animationDelay: delay }} data-testid={`profile-card-${t.id}`}>
    <div className="h-20 w-20 rounded-full bg-[#1E3A8A] text-white grid place-items-center font-heading text-2xl font-bold">{initials(t.name)}</div>
    <div className="font-heading font-semibold text-[#0F172A] mt-4 leading-snug">{t.name}</div>
    <div className="text-xs text-[#64748B] mt-1">NIP {t.nip}</div>
    {t.assignment ? (
      t.assignment.is_homeroom && <span className="mt-3 text-xs font-semibold bg-[#FEF3C7] text-[#B45309] rounded-full px-2.5 py-0.5">Wali Kelas {t.assignment.homeroom_class}</span>
    ) : (
      <span className="mt-3 text-xs bg-slate-100 text-slate-500 rounded-full px-2.5 py-0.5">Belum terdata di TA ini</span>
    )}
  </button>
);

export default function ProfilePickerPage() {
  const { year } = useApp();
  const [teachers, setTeachers] = useState([]);
  const [target, setTarget] = useState(null);
  const [creating, setCreating] = useState(false);

  const load = useCallback(() => api.get("/profiles", { params: { year } }).then(({ data }) => setTeachers(data)), [year]);
  useEffect(() => { load(); }, [load]);

  const create = async (payload) => {
    const { data } = await api.post("/profiles", { ...payload, year });
    toast.success("Profil berhasil dibuat. Masukkan PIN untuk masuk.");
    setCreating(false);
    await load();
    setTarget({ id: data.id, name: data.name });
  };

  return (
    <div className="min-h-screen">
      <AppHeader />
      <main className="max-w-7xl mx-auto px-4 sm:px-8 py-14">
        <p className="text-xs uppercase tracking-[0.25em] text-[#D97706] font-semibold">Langkah 2 dari 2 · TA {yearLabel(year)}</p>
        <h1 className="font-heading text-4xl sm:text-5xl font-extrabold tracking-tight text-[#0F2C59] mt-2">Siapa yang menggunakan?</h1>
        <p className="text-[#64748B] mt-3">Pilih profil Anda, atau buat profil baru jika belum punya.</p>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-5 mt-10" data-testid="profile-grid">
          <button onClick={() => setTarget({ id: "admin", name: "Administrator" })} className={`${cardCls} border-[#0F2C59]`} data-testid="profile-card-admin">
            <div className="h-20 w-20 rounded-full batik-bg text-[#FCD34D] grid place-items-center"><ShieldCheck className="h-9 w-9" /></div>
            <div className="font-heading font-semibold text-[#0F172A] mt-4">Administrator</div>
            <span className="mt-3 text-xs font-semibold uppercase tracking-wider bg-[#0F2C59] text-white rounded-full px-2.5 py-0.5">Admin</span>
          </button>
          {teachers.map((t, i) => (
            <TeacherCard key={t.id} t={t} delay={`${(i + 1) * 40}ms`} onClick={() => setTarget({ id: t.id, name: t.name })} />
          ))}
          <button onClick={() => setCreating(true)} className={`${cardCls} border-dashed border-2 border-[#CBD5E1] justify-center`} data-testid="btn-create-profile">
            <div className="h-20 w-20 rounded-full border-2 border-dashed border-[#94A3B8] text-[#64748B] grid place-items-center group-hover:text-[#D97706] group-hover:border-[#D97706] transition-colors"><Plus className="h-8 w-8" /></div>
            <div className="font-heading font-semibold text-[#334155] mt-4">Buat Profil Baru</div>
          </button>
        </div>
      </main>
      <PinDialog target={target} onClose={() => setTarget(null)} />
      <FormDialog open={creating} onClose={() => setCreating(false)} title="Buat Profil Guru" description={`Data kelas & mapel untuk Tahun Ajaran ${yearLabel(year)}`} testId="create-profile-dialog">
        <TeacherForm requirePin onSubmit={create} submitLabel="Buat Profil" />
      </FormDialog>
    </div>
  );
}

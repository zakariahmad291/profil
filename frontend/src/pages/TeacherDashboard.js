import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Pencil, BookOpen, School, Star, AlertTriangle, ClipboardList, FileText } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { AppHeader, yearLabel } from "@/components/AppHeader";
import { FormDialog } from "@/components/FormDialog";
import { TeacherForm } from "@/components/TeacherForm";
import { useApp } from "@/context/AppContext";
import { api } from "@/lib/api";

const InfoCard = ({ icon: Icon, title, children, testId }) => (
  <div className="rounded-xl bg-white border border-[#E2E8F0] p-6 shadow-[0_4px_20px_-2px_rgba(15,44,89,0.08)]" data-testid={testId}>
    <div className="flex items-center gap-2 text-sm font-semibold text-[#64748B] uppercase tracking-wider"><Icon className="h-4 w-4 text-[#D97706]" />{title}</div>
    <div className="mt-4">{children}</div>
  </div>
);

const Tags = ({ items }) => (
  <div className="flex flex-wrap gap-2">
    {items.map((i) => <span key={i} className="text-sm rounded-full bg-[#0F2C59]/5 text-[#0F2C59] px-3 py-1">{i}</span>)}
  </div>
);

export default function TeacherDashboard() {
  const { profile, year, loadProfile } = useApp();
  const [editing, setEditing] = useState(false);
  const nav = useNavigate();
  const a = profile.assignment;

  const save = async (payload) => {
    await api.put("/profile/me", { ...payload, year });
    await loadProfile();
    toast.success("Profil berhasil diperbarui");
    setEditing(false);
  };

  return (
    <div className="min-h-screen">
      <AppHeader />
      <main className="max-w-6xl mx-auto px-4 sm:px-8 py-12 space-y-8">
        <section className="batik-bg rounded-2xl p-8 sm:p-10 text-white flex flex-col sm:flex-row sm:items-end gap-6 fade-up">
          <div className="mr-auto">
            <p className="text-xs uppercase tracking-[0.25em] text-[#FCD34D]">Profil Guru · TA {yearLabel(year)}</p>
            <h1 className="font-heading text-3xl sm:text-4xl font-extrabold tracking-tight mt-2" data-testid="teacher-name">{profile.name}</h1>
            <p className="text-white/75 mt-2 font-mono-pin" data-testid="teacher-nip">NIP {profile.nip}</p>
          </div>
          {a && (
            <Button onClick={() => nav("/guru/nilai")} className="bg-white text-[#0F2C59] hover:bg-white/90" data-testid="open-grades-btn">
              <ClipboardList className="h-4 w-4 mr-2" />Input Nilai
            </Button>
          )}
          {a?.is_homeroom && (
            <Button onClick={() => nav("/guru/wali")} className="bg-white text-[#0F2C59] hover:bg-white/90" data-testid="open-homeroom-btn">
              <FileText className="h-4 w-4 mr-2" />Raport & Leger
            </Button>
          )}
          <Button onClick={() => setEditing(true)} className="bg-[#D97706] hover:bg-[#B45309] text-white" data-testid="edit-profile-btn">
            <Pencil className="h-4 w-4 mr-2" />{a ? "Edit Profil" : "Lengkapi Data"}
          </Button>
        </section>
        {!a ? (
          <div className="rounded-xl border border-[#FCD34D] bg-[#FEF3C7] p-6 flex gap-4" data-testid="missing-assignment-alert">
            <AlertTriangle className="h-5 w-5 text-[#B45309] shrink-0 mt-0.5" />
            <div>
              <div className="font-semibold text-[#92400E]">Data tahun ajaran {yearLabel(year)} belum diisi</div>
              <p className="text-sm text-[#92400E]/80 mt-1">Silakan lengkapi mata pelajaran, kelas yang diampu, dan status wali kelas untuk tahun ajaran ini.</p>
            </div>
          </div>
        ) : (
          <div className="grid md:grid-cols-3 gap-5">
            <InfoCard icon={BookOpen} title="Mata Pelajaran" testId="teacher-subjects">
              <ul className="space-y-3">
                {(a.teaching || []).map((t) => (
                  <li key={t.subject}><div className="font-semibold text-[#0F172A]">{t.subject}</div><div className="text-sm text-[#64748B]">Kelas: {t.classes.join(", ")}</div></li>
                ))}
              </ul>
            </InfoCard>
            <InfoCard icon={School} title="Kelas Diampu" testId="teacher-classes"><Tags items={a.classes} /></InfoCard>
            <InfoCard icon={Star} title="Wali Kelas" testId="teacher-homeroom">
              <div className="font-heading text-3xl font-bold text-[#0F2C59]">{a.is_homeroom ? a.homeroom_class : "—"}</div>
              <p className="text-sm text-[#64748B] mt-1">{a.is_homeroom ? "Anda wali kelas ini" : "Bukan wali kelas"}</p>
            </InfoCard>
          </div>
        )}
      </main>
      <FormDialog open={editing} onClose={() => setEditing(false)} title="Edit Profil" description={`Tahun Ajaran ${yearLabel(year)}`} testId="edit-profile-dialog">
        <TeacherForm initial={{ name: profile.name, nip: profile.nip, ...(a || {}) }} onSubmit={save} />
      </FormDialog>
    </div>
  );
}

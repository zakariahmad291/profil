import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { GraduationCap, User, KeyRound } from "lucide-react";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { useApp } from "@/context/AppContext";
import { errMsg } from "@/lib/api";

export default function LoginPage() {
  const { login } = useApp();
  const nav = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (!username || !password) return setError("Username dan password wajib diisi");
    setBusy(true); setError("");
    try {
      await login(username, password);
      toast.success("Login berhasil");
      nav("/tahun-ajaran");
    } catch (err) {
      setError(errMsg(err));
    } finally { setBusy(false); }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-[1.1fr_1fr]">
      <aside className="relative hidden lg:block overflow-hidden">
        <img src="/hero.jpg" alt="Ruang kelas" className="absolute inset-0 h-full w-full object-cover" />
        <div className="absolute inset-0 bg-[#0F2C59]/80" />
        <div className="relative h-full flex flex-col justify-between p-12 text-white">
          <div className="flex items-center gap-3">
            <div className="h-11 w-11 rounded-md bg-[#D97706] grid place-items-center"><GraduationCap className="h-6 w-6" /></div>
            <span className="font-heading text-lg font-semibold">SMP Negeri 37 Jakarta</span>
          </div>
          <div className="max-w-md fade-up">
            <p className="text-xs uppercase tracking-[0.25em] text-[#FCD34D] mb-4">Sistem Informasi Guru</p>
            <h1 className="font-heading text-4xl sm:text-5xl font-extrabold tracking-tight leading-[1.05]">Mendidik dengan data yang tertata.</h1>
            <p className="mt-5 text-white/80 leading-relaxed">Kelola profil guru, mata pelajaran, dan kelas yang diampu untuk setiap tahun ajaran.</p>
          </div>
          <p className="text-xs text-white/60">© {new Date().getFullYear()} SMPN 37 Jakarta</p>
        </div>
      </aside>
      <main className="flex items-center justify-center px-6 py-16 bg-[#F8FAFC]">
        <div className="w-full max-w-sm fade-up">
          <div className="lg:hidden flex items-center gap-3 mb-10">
            <div className="h-10 w-10 rounded-md bg-[#0F2C59] text-white grid place-items-center"><GraduationCap className="h-5 w-5" /></div>
            <span className="font-heading font-semibold text-[#0F2C59]">SMP Negeri 37 Jakarta</span>
          </div>
          <h2 className="font-heading text-3xl font-bold tracking-tight text-[#0F2C59]">Masuk</h2>
          <p className="text-sm text-[#64748B] mt-2 mb-8">Gunakan akun sekolah untuk melanjutkan.</p>
          <form onSubmit={submit} className="space-y-5" data-testid="login-form">
            <div className="space-y-2">
              <Label htmlFor="username">Username</Label>
              <div className="relative">
                <User className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                <Input id="username" className="pl-9 h-11 bg-white" value={username} onChange={(e) => setUsername(e.target.value)} autoComplete="username" data-testid="login-username-input" />
              </div>
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <KeyRound className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                <Input id="password" type="password" className="pl-9 h-11 bg-white" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" data-testid="login-password-input" />
              </div>
            </div>
            {error && <p className="text-sm text-[#DC2626]" data-testid="login-error">{error}</p>}
            <Button type="submit" disabled={busy} className="w-full h-11 bg-[#0F2C59] hover:bg-[#163B72]" data-testid="login-submit-button">
              {busy ? "Memproses..." : "Masuk"}
            </Button>
          </form>
        </div>
      </main>
    </div>
  );
}

import { useNavigate } from "react-router-dom";
import { GraduationCap, LogOut, Users, CalendarDays } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useApp } from "@/context/AppContext";

export const yearLabel = (y) => (y ? y.replace("-", "/") : "");

export const AppHeader = () => {
  const { year, profile, logout, exitProfile } = useApp();
  const nav = useNavigate();

  const switchProfile = async () => { await exitProfile(); nav("/profil"); };
  const switchYear = async () => { await exitProfile(); nav("/tahun-ajaran"); };
  const doLogout = async () => { await logout(); nav("/login"); };

  return (
    <header className="sticky top-0 z-30 bg-[#0F2C59]/95 backdrop-blur-md border-b border-white/10 text-white">
      <div className="max-w-7xl mx-auto px-4 sm:px-8 h-16 flex items-center gap-4">
        <div className="flex items-center gap-3 mr-auto">
          <div className="h-9 w-9 rounded-md bg-[#D97706] grid place-items-center"><GraduationCap className="h-5 w-5" /></div>
          <div className="leading-tight">
            <div className="font-heading font-bold tracking-tight" data-testid="header-school-name">SMPN 37 Jakarta</div>
            <div className="text-xs text-white/70" data-testid="header-year">Tahun Ajaran {yearLabel(year)}</div>
          </div>
        </div>
        {profile && (
          <span className="hidden md:inline text-sm text-white/80 truncate max-w-[240px]" data-testid="header-profile-name">{profile.name}</span>
        )}
        {profile && (
          <Button size="sm" variant="ghost" className="text-white hover:bg-white/10 hover:text-white" onClick={switchProfile} data-testid="header-switch-profile-btn">
            <Users className="h-4 w-4 sm:mr-1" /><span className="hidden sm:inline">Ganti Profil</span>
          </Button>
        )}
        <Button size="sm" variant="ghost" className="text-white hover:bg-white/10 hover:text-white" onClick={switchYear} data-testid="header-switch-year-btn">
          <CalendarDays className="h-4 w-4 sm:mr-1" /><span className="hidden sm:inline">Tahun Ajaran</span>
        </Button>
        <Button size="sm" className="bg-white/10 hover:bg-white/20 text-white" onClick={doLogout} data-testid="header-logout-btn">
          <LogOut className="h-4 w-4 sm:mr-1" /><span className="hidden sm:inline">Keluar</span>
        </Button>
      </div>
    </header>
  );
};

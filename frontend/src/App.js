import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { Toaster } from "@/components/ui/sonner";
import { AppProvider, useApp } from "@/context/AppContext";
import LoginPage from "@/pages/LoginPage";
import YearPage from "@/pages/YearPage";
import ProfilePickerPage from "@/pages/ProfilePickerPage";
import TeacherDashboard from "@/pages/TeacherDashboard";
import AdminPage from "@/pages/AdminPage";
import GradesPage from "@/pages/GradesPage";
import HomeroomPage from "@/pages/HomeroomPage";

const Loading = () => (
  <div className="min-h-screen grid place-items-center text-[#0F2C59]" data-testid="app-loading">Memuat...</div>
);

const homeFor = (session, year, profile) => {
  if (!session) return "/login";
  if (!year) return "/tahun-ajaran";
  if (!profile) return "/profil";
  return profile.role === "admin" ? "/admin" : "/guru";
};

const Guard = ({ need, children }) => {
  const { session, year, profile } = useApp();
  if (session === null || (session && profile === null)) return <Loading />;
  const target = homeFor(session, year, profile);
  const ok = {
    login: !session,
    year: !!session,
    profile: !!session && !!year,
    teacher: !!profile && profile.role === "teacher",
    admin: !!profile && profile.role === "admin",
  }[need];
  return ok ? children : <Navigate to={target} replace />;
};

const Root = () => {
  const { session, year, profile } = useApp();
  if (session === null || (session && profile === null)) return <Loading />;
  return <Navigate to={homeFor(session, year, profile)} replace />;
};

function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Root />} />
          <Route path="/login" element={<Guard need="login"><LoginPage /></Guard>} />
          <Route path="/tahun-ajaran" element={<Guard need="year"><YearPage /></Guard>} />
          <Route path="/profil" element={<Guard need="profile"><ProfilePickerPage /></Guard>} />
          <Route path="/guru" element={<Guard need="teacher"><TeacherDashboard /></Guard>} />
          <Route path="/guru/nilai" element={<Guard need="teacher"><GradesPage /></Guard>} />
          <Route path="/guru/wali" element={<Guard need="teacher"><HomeroomPage /></Guard>} />
          <Route path="/admin" element={<Guard need="admin"><AdminPage /></Guard>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
      <Toaster position="top-right" richColors />
    </AppProvider>
  );
}

export default App;

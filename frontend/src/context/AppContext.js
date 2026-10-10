import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";

const Ctx = createContext(null);
export const useApp = () => useContext(Ctx);

export const AppProvider = ({ children }) => {
  const [session, setSession] = useState(null);
  const [year, setYear] = useState(() => sessionStorage.getItem("s37_year"));
  const [profile, setProfile] = useState(null);

  const loadProfile = useCallback(async () => {
    try {
      const { data } = await api.get("/profile/me");
      setProfile(data);
      return data;
    } catch {
      setProfile(false);
      return false;
    }
  }, []);

  useEffect(() => {
    api.get("/auth/me")
      .then(({ data }) => { setSession(data); loadProfile(); })
      .catch(() => { setSession(false); setProfile(false); });
  }, [loadProfile]);

  const login = async (username, password) => {
    const { data } = await api.post("/auth/login", { username, password });
    sessionStorage.setItem("s37_session", data.session_token);
    sessionStorage.removeItem("s37_profile");
    setSession({ username: data.username });
    setProfile(false);
  };

  const logout = async () => {
    await api.post("/auth/logout").catch(() => {});
    sessionStorage.clear();
    setSession(false);
    setProfile(false);
    setYear(null);
  };

  const chooseYear = (id) => {
    sessionStorage.setItem("s37_year", id);
    setYear(id);
  };

  const enterProfile = async (pid, pin) => {
    const { data } = await api.post(`/profiles/${pid}/verify`, { pin, year });
    sessionStorage.setItem("s37_profile", data.profile_token);
    return loadProfile();
  };

  const exitProfile = async () => {
    await api.post("/profiles/exit").catch(() => {});
    sessionStorage.removeItem("s37_profile");
    setProfile(false);
  };

  return (
    <Ctx.Provider value={{ session, year, profile, login, logout, chooseYear, enterProfile, exitProfile, loadProfile }}>
      {children}
    </Ctx.Provider>
  );
};

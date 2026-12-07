import { createContext, useContext, useEffect, useState } from "react";
import { api, TOKEN_KEY } from "../lib/apiClient.js";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(() => Boolean(sessionStorage.getItem(TOKEN_KEY)));

  useEffect(() => {
    if (!sessionStorage.getItem(TOKEN_KEY)) return;
    let active = true;
    api.get("/auth/me/").then(({ data }) => {
      if (active) setUser(data);
    }).catch(() => {
      if (active) sessionStorage.removeItem(TOKEN_KEY);
    }).finally(() => {
      if (active) setLoading(false);
    });
    return () => { active = false; };
  }, []);

  async function signIn(email, password) {
    const { data } = await api.post("/auth/login/", { email, password });
    sessionStorage.setItem(TOKEN_KEY, data.access);
    try {
      const profile = await api.get("/auth/me/");
      setUser(profile.data);
    } catch (error) {
      sessionStorage.removeItem(TOKEN_KEY);
      throw error;
    }
  }

  function signOut() {
    sessionStorage.removeItem(TOKEN_KEY);
    setUser(null);
  }

  return <AuthContext.Provider value={{ user, loading, signIn, signOut }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}

import { useCallback, useEffect, useMemo, useState } from "react";
import * as api from "../lib/api";
import { AuthContext, ThemeContext } from "../lib/contexts";

const THEME_KEY = "ll-theme";
const media = () => window.matchMedia("(prefers-color-scheme: dark)");

/** theme: "light" | "dark" | "system"; resolved: what is actually shown. */
export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(() => localStorage.getItem(THEME_KEY) || "system");
  const [systemDark, setSystemDark] = useState(() => media().matches);

  useEffect(() => {
    const m = media();
    const onChange = (e) => setSystemDark(e.matches);
    m.addEventListener("change", onChange);
    return () => m.removeEventListener("change", onChange);
  }, []);

  const resolved = theme === "system" ? (systemDark ? "dark" : "light") : theme;

  useEffect(() => {
    const root = document.documentElement;
    root.classList.toggle("dark", resolved === "dark");
    root.style.colorScheme = resolved;
    localStorage.setItem(THEME_KEY, theme);
  }, [theme, resolved]);

  const value = useMemo(
    () => ({ theme, resolved, setTheme, toggle: () => setTheme(resolved === "dark" ? "light" : "dark") }),
    [theme, resolved],
  );
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

/** user: undefined while checking the session, null when signed out. */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(undefined);

  useEffect(() => {
    api.getMe().then(setUser).catch(() => setUser(null));
    const expired = () => setUser(null);
    window.addEventListener("auth:expired", expired);
    return () => window.removeEventListener("auth:expired", expired);
  }, []);

  const signIn = useCallback(async (identifier, password, remember) => {
    const u = await api.login(identifier, password, remember);
    setUser(u);
    return u;
  }, []);

  const signUp = useCallback(async (username, email, password) => {
    const u = await api.register(username, email, password);
    setUser(u);
    return u;
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api.logout();
    } finally {
      setUser(null);
    }
  }, []);

  const value = useMemo(() => ({ user, loading: user === undefined, signIn, signUp, signOut }), [user, signIn, signUp, signOut]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

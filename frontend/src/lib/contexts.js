// React contexts and their hooks live here, apart from the provider components,
// so fast refresh keeps working (a module should export only components or only non-components).
import { createContext, useContext } from "react";

export const ThemeContext = createContext(null);
export const AuthContext = createContext(null);

export const useTheme = () => useContext(ThemeContext);
export const useAuth = () => useContext(AuthContext);

// Mirrors the backend rules in backend/legal_lense/auth.py.
export const USERNAME_RE = /^[A-Za-z0-9_.-]{3,32}$/;
export const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function passwordProblem(pw) {
  if (pw.length < 8) return "Use at least 8 characters.";
  if (/^\d+$/.test(pw) || /^[A-Za-z]+$/.test(pw)) return "Mix letters with numbers or symbols.";
  return "";
}

/** 0-4 strength score with a label, for the meter on sign-up and reset. */
export function passwordStrength(pw) {
  if (!pw) return { score: 0, label: "" };
  let score = 0;
  if (pw.length >= 8) score++;
  if (pw.length >= 12) score++;
  if (/[a-z]/.test(pw) && /[A-Z]/.test(pw)) score++;
  if (/\d/.test(pw) && /[^A-Za-z0-9]/.test(pw)) score++;
  if (passwordProblem(pw)) score = Math.min(score, 1);
  return { score, label: ["Too weak", "Weak", "Fair", "Good", "Strong"][score] };
}

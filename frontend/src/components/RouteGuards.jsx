import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../lib/contexts";
import { PageLoader } from "./ui";

/** Pages that need an account; sends visitors to sign in, then back here. */
export function RequireAuth() {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <PageLoader label="Checking your session" />;
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Outlet />;
}

/** Sign-in / sign-up pages: someone already signed in goes on to the app. */
export function GuestOnly() {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <PageLoader label="Checking your session" />;
  if (user) {
    const from = location.state?.from;
    return <Navigate to={from ? `${from.pathname}${from.search ?? ""}` : "/analyze"} replace />;
  }
  return <Outlet />;
}

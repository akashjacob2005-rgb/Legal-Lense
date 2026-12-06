import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { History, Upload } from "lucide-react";
import { useAuth } from "../lib/contexts";
import ThemeToggle from "./ThemeToggle";
import UserMenu from "./UserMenu";
import { Logo } from "./ui";

const linkClass = ({ isActive }) =>
  `flex items-center gap-2 whitespace-nowrap rounded-full px-3.5 py-2 text-sm font-semibold transition ${
    isActive ? "bg-navy/10 text-navy" : "text-ink/65 hover:bg-sand/60 hover:text-ink"
  }`;

export default function Layout() {
  const { user, loading } = useAuth();
  const [scrolled, setScrolled] = useState(false);
  const { pathname } = useLocation();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  // Braces matter: scrollTo returns a Promise in current browsers, and an effect
  // that returns anything but a cleanup function crashes React.
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <div className="flex min-h-screen flex-col">
      <header className={`no-print sticky top-0 z-30 transition-all duration-300 ${
        scrolled ? "border-b border-sand/80 bg-paper/75 shadow-sm backdrop-blur-xl" : "border-b border-transparent"
      }`}>
        <nav className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3">
          <Logo />
          <div className="flex items-center gap-1.5 sm:gap-2">
            {user && (
              <>
                <NavLink to="/history" className={linkClass} title="Your reports">
                  <History className="h-4 w-4" aria-hidden /><span className="hidden md:inline">Reports</span>
                </NavLink>
                <NavLink to="/analyze" className={linkClass} title="Analyse a document">
                  <Upload className="h-4 w-4" aria-hidden /><span className="hidden md:inline">Analyse</span>
                </NavLink>
              </>
            )}
            <ThemeToggle className="mx-1 hidden sm:flex" />
            {user ? (
              <UserMenu />
            ) : (
              !loading && (
                <>
                  <Link to="/login" className="rounded-full px-3.5 py-2 text-sm font-semibold text-ink/75 transition hover:text-ink">
                    Sign in
                  </Link>
                  <Link to="/register" className="btn-primary rounded-full px-4 py-2 text-sm">Get started</Link>
                </>
              )
            )}
          </div>
        </nav>
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="no-print border-t border-sand/80">
        <div className="mx-auto flex max-w-6xl flex-col items-center justify-between gap-4 px-5 py-8 text-sm text-ink/55 sm:flex-row">
          <p>Legal Lense is an AI assistant, not a lawyer. Always check important points with a qualified professional.</p>
          <ThemeToggle className="sm:hidden" />
        </div>
      </footer>
    </div>
  );
}

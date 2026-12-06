import { Link, NavLink, Outlet } from "react-router-dom";
import { ScanSearch } from "lucide-react";

const linkClass = ({ isActive }) =>
  `whitespace-nowrap px-3 py-2 rounded-md text-sm font-semibold transition ${
    isActive ? "bg-navy text-paper" : "text-navy hover:bg-sand"
  }`;

export default function Layout() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="no-print sticky top-0 z-20 border-b border-sand bg-paper/90 backdrop-blur">
        <nav className="mx-auto flex max-w-6xl items-center justify-between px-5 py-3">
          <Link to="/" className="flex items-center gap-2 whitespace-nowrap text-lg font-bold text-navy">
            <ScanSearch className="h-6 w-6" aria-hidden />
            Legal Lense
          </Link>
          <div className="flex items-center gap-1">
            <NavLink to="/history" className={linkClass}>
              History
            </NavLink>
            <NavLink to="/analyze" className={linkClass}>
              Analyse<span className="hidden sm:inline"> a document</span>
            </NavLink>
          </div>
        </nav>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="no-print border-t border-sand py-6 text-center text-xs text-ink/60">
        Legal Lense is an AI assistant, not a lawyer. Always check important points with a qualified professional.
      </footer>
    </div>
  );
}

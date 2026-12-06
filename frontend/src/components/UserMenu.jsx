import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ChevronDown, History, LogOut, Settings, Upload } from "lucide-react";
import { useAuth } from "../lib/contexts";

export function Avatar({ name, className = "h-9 w-9 text-sm" }) {
  return (
    <span aria-hidden className={`grid shrink-0 place-items-center rounded-full bg-linear-to-br from-navy to-gold font-bold uppercase text-on-navy ${className}`}>
      {name?.[0] ?? "?"}
    </span>
  );
}

export default function UserMenu() {
  const { user, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);
  const navigate = useNavigate();

  useEffect(() => {
    if (!open) return undefined;
    const onClick = (e) => !ref.current?.contains(e.target) && setOpen(false);
    const onKey = (e) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  async function handleSignOut() {
    setOpen(false);
    await signOut();
    navigate("/login", { state: { notice: "You've been signed out." } });
  }

  const item = "flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium text-ink/80 transition hover:bg-sand/70 hover:text-ink";

  return (
    <div ref={ref} className="relative">
      <button onClick={() => setOpen((o) => !o)} aria-haspopup="menu" aria-expanded={open}
              className="flex items-center gap-2 rounded-full border border-sand bg-surface/70 py-1 pl-1 pr-2.5 transition hover:border-navy/30">
        <Avatar name={user.username} className="h-8 w-8 text-sm" />
        <span className="hidden max-w-[8rem] truncate text-sm font-semibold sm:block">{user.username}</span>
        <ChevronDown className={`h-4 w-4 text-ink/50 transition ${open ? "rotate-180" : ""}`} aria-hidden />
      </button>

      {open && (
        <div role="menu" className="card absolute right-0 mt-2 w-64 animate-fade-up p-2 [animation-duration:180ms]">
          <div className="flex items-center gap-3 border-b border-sand px-3 pb-3 pt-2">
            <Avatar name={user.username} className="h-10 w-10 text-base" />
            <div className="min-w-0">
              <p className="truncate font-semibold">{user.username}</p>
              <p className="truncate text-xs text-ink/55">{user.email}</p>
            </div>
          </div>
          <div className="py-1.5">
            <Link role="menuitem" to="/analyze" className={item} onClick={() => setOpen(false)}>
              <Upload className="h-4 w-4" aria-hidden /> Analyse a document
            </Link>
            <Link role="menuitem" to="/history" className={item} onClick={() => setOpen(false)}>
              <History className="h-4 w-4" aria-hidden /> Your reports
            </Link>
            <Link role="menuitem" to="/account" className={item} onClick={() => setOpen(false)}>
              <Settings className="h-4 w-4" aria-hidden /> Account settings
            </Link>
          </div>
          <div className="border-t border-sand pt-1.5">
            <button role="menuitem" onClick={handleSignOut} className={`${item} hover:text-red-600 dark:hover:text-red-300`}>
              <LogOut className="h-4 w-4" aria-hidden /> Sign out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

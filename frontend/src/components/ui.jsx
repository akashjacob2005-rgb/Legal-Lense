import { useId, useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, CheckCircle2, Eye, EyeOff, Info, Loader2, ScanSearch } from "lucide-react";
import { passwordStrength } from "../lib/contexts";

/** `inverted` is for dark brand surfaces, whatever the current theme. */
export function Logo({ className = "", inverted = false }) {
  return (
    <Link to="/" className={`group flex items-center gap-2.5 whitespace-nowrap font-bold ${inverted ? "text-[#eef1fa]" : "text-ink"} ${className}`}>
      <span className={`grid h-9 w-9 place-items-center rounded-xl transition group-hover:rotate-[-6deg] ${
        inverted ? "bg-white/10 ring-1 ring-white/20" : "bg-navy text-on-navy shadow-lg shadow-navy/25"}`}>
        <ScanSearch className="h-5 w-5" aria-hidden />
      </span>
      <span className="text-lg tracking-tight">
        Legal{" "}
        <span className={inverted ? "bg-linear-to-r from-[#a9bcff] to-[#e5c07b] bg-clip-text text-transparent" : "text-gradient"}>Lense</span>
      </span>
    </Link>
  );
}

export function Spinner({ className = "h-5 w-5" }) {
  return <Loader2 className={`animate-spin ${className}`} aria-hidden />;
}

export function PageLoader({ label = "Loading" }) {
  return (
    <div className="grid min-h-[50vh] place-items-center" role="status" aria-label={label}>
      <Spinner className="h-8 w-8 text-navy" />
    </div>
  );
}

const ALERT = {
  error: { icon: AlertCircle, cls: "border-red-200 bg-red-50 text-red-800 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-200" },
  success: { icon: CheckCircle2, cls: "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-200" },
  info: { icon: Info, cls: "border-navy/20 bg-navy/5 text-ink dark:bg-navy/10" },
};

export function Alert({ kind = "error", children, className = "" }) {
  const { icon: Icon, cls } = ALERT[kind];
  return (
    <div role={kind === "error" ? "alert" : "status"} className={`flex items-start gap-2.5 rounded-xl border p-3.5 text-sm ${cls} ${className}`}>
      <Icon className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}

export function Button({ loading, children, className = "", variant = "primary", ...props }) {
  return (
    <button className={`${variant === "primary" ? "btn-primary" : "btn-ghost"} ${className}`} disabled={loading || props.disabled} {...props}>
      {loading && <Spinner className="h-4 w-4" />}
      {children}
    </button>
  );
}

const inputCls = (error, hasIcon) =>
  `peer w-full rounded-xl border bg-surface py-3 pr-4 text-ink placeholder:text-ink/40 shadow-sm outline-none transition
   focus:border-navy focus:ring-4 focus:ring-navy/15 ${hasIcon ? "pl-11" : "pl-4"}
   ${error ? "border-red-400 dark:border-red-500/60" : "border-sand hover:border-ink/20"}`;

export function Field({ label, icon: Icon, error, hint, trailing, right, className = "", ...props }) {
  const id = useId();
  return (
    <div className={className}>
      <div className="mb-1.5 flex items-center justify-between">
        <label htmlFor={id} className="text-sm font-semibold text-ink/80">{label}</label>
        {right}
      </div>
      <div className="relative">
        <input id={id} className={inputCls(error, !!Icon)} aria-invalid={!!error}
               aria-describedby={error || hint ? `${id}-msg` : undefined} {...props} />
        {Icon && <Icon className="pointer-events-none absolute left-4 top-1/2 h-4.5 w-4.5 -translate-y-1/2 text-ink/40 transition peer-focus:text-navy" aria-hidden />}
        {trailing && <div className="absolute right-2 top-1/2 -translate-y-1/2">{trailing}</div>}
      </div>
      {(error || hint) && (
        <p id={`${id}-msg`} className={`mt-1.5 text-xs ${error ? "text-red-600 dark:text-red-300" : "text-ink/55"}`}>{error || hint}</p>
      )}
    </div>
  );
}

export function PasswordField({ showStrength = false, value, ...props }) {
  const [visible, setVisible] = useState(false);
  const [capsLock, setCapsLock] = useState(false);
  const caps = (e) => setCapsLock(e.getModifierState?.("CapsLock") ?? false);
  return (
    <div>
      <Field
        type={visible ? "text" : "password"}
        value={value}
        onKeyUp={caps}
        onKeyDown={caps}
        onBlur={() => setCapsLock(false)}
        className="[&_input]:pr-12"
        trailing={
          <button type="button" onClick={() => setVisible((v) => !v)}
                  className="grid h-9 w-9 place-items-center rounded-lg text-ink/50 transition hover:bg-sand hover:text-ink"
                  aria-label={visible ? "Hide password" : "Show password"} aria-pressed={visible}>
            {visible ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
          </button>
        }
        {...props}
      />
      {capsLock && <p className="mt-1.5 text-xs font-semibold text-amber-600 dark:text-amber-300">Caps Lock is on</p>}
      {showStrength && <StrengthMeter password={value} />}
    </div>
  );
}

const BAR = ["bg-red-500", "bg-red-500", "bg-amber-500", "bg-emerald-500", "bg-emerald-500"];

function StrengthMeter({ password }) {
  const { score, label } = passwordStrength(password ?? "");
  if (!password) return null;
  return (
    <div className="mt-2" aria-live="polite">
      <div className="flex gap-1.5">
        {[1, 2, 3, 4].map((i) => (
          <span key={i} className={`h-1.5 flex-1 rounded-full transition-colors duration-300 ${i <= score ? BAR[score] : "bg-sand"}`} />
        ))}
      </div>
      <p className="mt-1 text-xs text-ink/60">Password strength: <span className="font-semibold text-ink/80">{label}</span></p>
    </div>
  );
}

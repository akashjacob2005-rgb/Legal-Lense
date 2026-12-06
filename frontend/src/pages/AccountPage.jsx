import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { CalendarDays, KeyRound, Lock, LogOut, Mail, Palette, UserRound } from "lucide-react";
import { ThemeCards } from "../components/ThemeToggle";
import { Avatar } from "../components/UserMenu";
import { Alert, Button, PasswordField } from "../components/ui";
import { changePassword } from "../lib/api";
import { passwordProblem, useAuth } from "../lib/contexts";

function Section({ icon: Icon, title, description, children }) {
  return (
    <section className="card p-6 sm:p-8">
      <div className="flex items-start gap-3">
        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-navy/10 text-navy">
          <Icon className="h-5 w-5" aria-hidden />
        </span>
        <div>
          <h2 className="text-lg font-bold">{title}</h2>
          {description && <p className="text-sm text-ink/60">{description}</p>}
        </div>
      </div>
      <div className="mt-6">{children}</div>
    </section>
  );
}

function ChangePassword() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [touched, setTouched] = useState(false);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState(null);

  const nextError = touched ? passwordProblem(next) || (next && next === current ? "Pick a password different from your current one." : "") : "";
  const confirmError = touched && confirm !== next ? "Passwords don't match." : "";

  async function submit(e) {
    e.preventDefault();
    setTouched(true);
    if (!current || passwordProblem(next) || next === current || confirm !== next) return;
    setBusy(true);
    setStatus(null);
    try {
      await changePassword(current, next);
      setStatus({ kind: "success", text: "Password changed. You've been signed out on your other devices." });
      setCurrent("");
      setNext("");
      setConfirm("");
      setTouched(false);
    } catch (err) {
      setStatus({ kind: "error", text: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-5" noValidate>
      {status && <Alert kind={status.kind}>{status.text}</Alert>}
      <PasswordField label="Current password" icon={Lock} autoComplete="current-password" value={current}
                     onChange={(e) => setCurrent(e.target.value)} error={touched && !current ? "Enter your current password." : ""} />
      <div className="grid gap-5 sm:grid-cols-2">
        <PasswordField label="New password" icon={KeyRound} autoComplete="new-password" showStrength value={next}
                       onChange={(e) => setNext(e.target.value)} error={nextError} />
        <PasswordField label="Confirm new password" icon={KeyRound} autoComplete="new-password" value={confirm}
                       onChange={(e) => setConfirm(e.target.value)} error={confirmError} />
      </div>
      <Button type="submit" loading={busy}>{busy ? "Saving…" : "Update password"}</Button>
    </form>
  );
}

export default function AccountPage() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const since = new Date(user.created_at).toLocaleDateString(undefined, { year: "numeric", month: "long", day: "numeric" });

  async function handleSignOut() {
    await signOut();
    navigate("/login", { state: { notice: "You've been signed out." } });
  }

  return (
    <div className="mx-auto max-w-3xl animate-fade-up px-5 py-12">
      <p className="text-sm font-semibold uppercase tracking-wider text-gold">Account</p>
      <h1 className="mt-1 font-serif text-4xl font-bold tracking-tight">Settings</h1>

      <div className="mt-8 space-y-6">
        <section className="card overflow-hidden">
          <div className="h-24 bg-linear-to-r from-navy/80 via-navy/50 to-gold/60" />
          <div className="flex flex-wrap items-end justify-between gap-4 px-6 pb-6 sm:px-8">
            <div className="flex items-end gap-4">
              <Avatar name={user.username} className="-mt-10 h-20 w-20 text-3xl ring-4 ring-surface" />
              <div className="pt-3">
                <p className="text-xl font-bold">{user.username}</p>
                <p className="text-sm text-ink/60">Personal account</p>
              </div>
            </div>
            <Button variant="ghost" onClick={handleSignOut} className="px-4 py-2 text-sm">
              <LogOut className="h-4 w-4" aria-hidden /> Sign out
            </Button>
          </div>
          <dl className="grid gap-px border-t border-sand bg-sand sm:grid-cols-3">
            {[
              [UserRound, "Username", user.username],
              [Mail, "Email", user.email],
              [CalendarDays, "Member since", since],
            ].map(([Icon, k, v]) => (
              <div key={k} className="bg-surface px-6 py-4">
                <dt className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-ink/50">
                  <Icon className="h-3.5 w-3.5" aria-hidden /> {k}
                </dt>
                <dd className="mt-1 truncate font-medium" title={v}>{v}</dd>
              </div>
            ))}
          </dl>
        </section>

        <Section icon={Palette} title="Appearance" description="Choose light, dark, or follow your device.">
          <ThemeCards />
        </Section>

        <Section icon={KeyRound} title="Password" description="Changing it signs you out everywhere else.">
          <ChangePassword />
        </Section>
      </div>
    </div>
  );
}

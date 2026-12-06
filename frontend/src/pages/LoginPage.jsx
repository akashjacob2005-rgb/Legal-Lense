import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowRight, Lock, User } from "lucide-react";
import AuthLayout from "../components/AuthLayout";
import { Alert, Button, Field, PasswordField } from "../components/ui";
import { useAuth } from "../lib/contexts";

export default function LoginPage() {
  const { signIn } = useAuth();
  const { state } = useLocation();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit(e) {
    e.preventDefault();
    if (!identifier.trim() || !password) {
      setError("Enter your username or email and your password.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      await signIn(identifier.trim(), password, remember);
      // GuestOnly sends the user on to where they were going.
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <AuthLayout
      title="Welcome back"
      subtitle="Sign in to analyse documents and see your reports."
      footer={<>New to Legal Lense? <Link to="/register" state={state} className="font-semibold text-navy hover:underline">Create an account</Link></>}
    >
      <form onSubmit={submit} className="space-y-5" noValidate>
        {state?.notice && !error && <Alert kind="success">{state.notice}</Alert>}
        {state?.from && !state?.notice && !error && <Alert kind="info">Please sign in to continue.</Alert>}
        {error && <Alert>{error}</Alert>}

        <Field label="Username or email" icon={User} autoComplete="username" autoFocus
               value={identifier} onChange={(e) => setIdentifier(e.target.value)} placeholder="you@example.com" />
        <PasswordField label="Password" icon={Lock} autoComplete="current-password"
                       value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Your password"
                       right={<Link to="/forgot-password" className="text-sm font-semibold text-navy hover:underline">Forgot password?</Link>} />

        <label className="flex cursor-pointer select-none items-center gap-2.5 text-sm text-ink/75">
          <input type="checkbox" checked={remember} onChange={(e) => setRemember(e.target.checked)}
                 className="h-4 w-4 rounded border-sand accent-navy" />
          Keep me signed in for 30 days
        </label>

        <Button type="submit" loading={busy} className="group w-full">
          {busy ? "Signing in…" : <>Sign in <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" aria-hidden /></>}
        </Button>
      </form>
    </AuthLayout>
  );
}

import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, AtSign, MailCheck } from "lucide-react";
import AuthLayout from "../components/AuthLayout";
import { Alert, Button, Field } from "../components/ui";
import { forgotPassword } from "../lib/api";
import { EMAIL_RE } from "../lib/contexts";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [sent, setSent] = useState(null);

  async function submit(e) {
    e.preventDefault();
    if (!EMAIL_RE.test(email.trim())) {
      setError("Enter the email address you signed up with.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      setSent(await forgotPassword(email.trim()));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const back = (
    <Link to="/login" className="inline-flex items-center gap-1.5 font-semibold text-navy hover:underline">
      <ArrowLeft className="h-4 w-4" aria-hidden /> Back to sign in
    </Link>
  );

  if (sent) {
    return (
      <AuthLayout title="Check your inbox" footer={back}>
        <div className="card p-6 text-center">
          <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-300">
            <MailCheck className="h-7 w-7" aria-hidden />
          </span>
          <p className="mt-4 text-ink/80">{sent.message}</p>
          <p className="mt-1 text-sm text-ink/55">Sent to <span className="font-semibold text-ink/80">{email.trim()}</span></p>
        </div>
        {sent.dev_reset_url ? (
          <Alert kind="info" className="mt-5">
            <p className="font-semibold">Development mode</p>
            <p className="mt-1 text-ink/70">Email isn’t set up on this server, so here’s the link directly.</p>
            <a href={sent.dev_reset_url} className="btn-primary mt-3 px-4 py-2 text-sm">Open reset link</a>
          </Alert>
        ) : (
          <p className="mt-5 text-center text-xs text-ink/50">
            Running Legal Lense yourself? Email isn’t set up yet, so the link is printed in the backend terminal.
          </p>
        )}
        <button onClick={() => setSent(null)} className="mt-4 w-full text-sm font-semibold text-ink/60 hover:text-ink">
          Use a different email
        </button>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout title="Forgot your password?" subtitle="Enter your email and we'll send you a link to choose a new one." footer={back}>
      <form onSubmit={submit} className="space-y-5" noValidate>
        {error && <Alert>{error}</Alert>}
        <Field label="Email" icon={AtSign} type="email" autoComplete="email" autoFocus placeholder="you@example.com"
               value={email} onChange={(e) => setEmail(e.target.value)} />
        <Button type="submit" loading={busy} className="w-full">{busy ? "Sending…" : "Send reset link"}</Button>
      </form>
    </AuthLayout>
  );
}

import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { ArrowLeft, Lock } from "lucide-react";
import AuthLayout from "../components/AuthLayout";
import { Alert, Button, PasswordField } from "../components/ui";
import { resetPassword } from "../lib/api";
import { passwordProblem } from "../lib/contexts";

export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? "";
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [touched, setTouched] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const pwError = touched ? passwordProblem(password) : "";
  const confirmError = touched && confirm !== password ? "Passwords don't match." : "";

  async function submit(e) {
    e.preventDefault();
    setTouched(true);
    if (passwordProblem(password) || confirm !== password) return;
    setBusy(true);
    setError("");
    try {
      await resetPassword(token, password);
      navigate("/login", { replace: true, state: { notice: "Your password has been changed. Sign in with your new password." } });
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  const footer = (
    <Link to="/login" className="inline-flex items-center gap-1.5 font-semibold text-navy hover:underline">
      <ArrowLeft className="h-4 w-4" aria-hidden /> Back to sign in
    </Link>
  );

  if (!token) {
    return (
      <AuthLayout title="Link not valid" footer={footer}>
        <Alert>This page needs the link from your reset email.</Alert>
        <Link to="/forgot-password" className="btn-primary mt-5 w-full">Request a new link</Link>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout title="Choose a new password" subtitle="This will sign you out on every other device." footer={footer}>
      <form onSubmit={submit} className="space-y-5" noValidate>
        {error && (
          <Alert>
            {error}{" "}
            {/expired|invalid/i.test(error) && <Link to="/forgot-password" className="font-semibold underline">Request a new link</Link>}
          </Alert>
        )}
        <PasswordField label="New password" icon={Lock} autoComplete="new-password" autoFocus showStrength
                       value={password} onChange={(e) => setPassword(e.target.value)} error={pwError} />
        <PasswordField label="Confirm new password" icon={Lock} autoComplete="new-password"
                       value={confirm} onChange={(e) => setConfirm(e.target.value)} error={confirmError} />
        <Button type="submit" loading={busy} className="w-full">{busy ? "Saving…" : "Set new password"}</Button>
      </form>
    </AuthLayout>
  );
}

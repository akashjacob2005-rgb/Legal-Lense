import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { ArrowRight, AtSign, Lock, User } from "lucide-react";
import AuthLayout from "../components/AuthLayout";
import { Alert, Button, Field, PasswordField } from "../components/ui";
import { EMAIL_RE, USERNAME_RE, passwordProblem, useAuth } from "../lib/contexts";

function validate({ username, email, password, confirm }) {
  const e = {};
  if (!USERNAME_RE.test(username.trim())) e.username = "3–32 characters: letters, numbers, dots, dashes or underscores.";
  if (!EMAIL_RE.test(email.trim())) e.email = "Enter a valid email address.";
  const pw = passwordProblem(password);
  if (pw) e.password = pw;
  if (!confirm) e.confirm = "Type your password again.";
  else if (confirm !== password) e.confirm = "Passwords don't match.";
  return e;
}

export default function RegisterPage() {
  const { signUp } = useAuth();
  const { state } = useLocation();
  const [form, setForm] = useState({ username: "", email: "", password: "", confirm: "" });
  const [touched, setTouched] = useState({});
  const [serverFields, setServerFields] = useState({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const errors = validate(form);
  const show = (name) => (touched[name] && errors[name]) || serverFields[name] || "";
  const bind = (name) => ({
    value: form[name],
    onChange: (e) => {
      setForm((f) => ({ ...f, [name]: e.target.value }));
      setServerFields((s) => ({ ...s, [name]: "" }));
    },
    onBlur: () => setTouched((t) => ({ ...t, [name]: true })),
    error: show(name),
  });

  async function submit(e) {
    e.preventDefault();
    setTouched({ username: true, email: true, password: true, confirm: true });
    if (Object.keys(errors).length) return;
    setBusy(true);
    setError("");
    try {
      await signUp(form.username.trim(), form.email.trim(), form.password);
    } catch (err) {
      setServerFields(err.fields ?? {});
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      subtitle="Free to use. Your reports stay private to you."
      footer={<>Already have an account? <Link to="/login" state={state} className="font-semibold text-navy hover:underline">Sign in</Link></>}
    >
      <form onSubmit={submit} className="space-y-5" noValidate>
        {error && <Alert>{error}</Alert>}
        <div className="grid gap-5 sm:grid-cols-2">
          <Field label="Username" icon={User} autoComplete="username" autoFocus placeholder="asha.k" {...bind("username")} />
          <Field label="Email" icon={AtSign} type="email" autoComplete="email" placeholder="you@example.com" {...bind("email")} />
        </div>
        <PasswordField label="Password" icon={Lock} autoComplete="new-password" placeholder="At least 8 characters"
                       showStrength hint={!show("password") ? "Use 8+ characters with a mix of letters, numbers and symbols." : ""}
                       {...bind("password")} />
        <PasswordField label="Confirm password" icon={Lock} autoComplete="new-password" placeholder="Type it again"
                       {...bind("confirm")} />
        <Button type="submit" loading={busy} className="group w-full">
          {busy ? "Creating your account…" : <>Create account <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" aria-hidden /></>}
        </Button>
        <p className="text-center text-xs text-ink/50">
          Legal Lense is an AI assistant, not a lawyer. Check important points with a qualified professional.
        </p>
      </form>
    </AuthLayout>
  );
}

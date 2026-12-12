import { FormEvent, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { AuthShell } from "./LoginPage";
import { resetPassword } from "../utils/api";

export default function ResetPasswordPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    if (password !== confirmation) {
      setError("Passwords do not match.");
      return;
    }
    const token = params.get("token");
    if (!token) {
      setError("The reset token is missing.");
      return;
    }
    try {
      const result = await resetPassword(token, password);
      setMessage(result.detail);
      window.setTimeout(() => navigate("/login", { replace: true }), 1200);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The password could not be reset.");
    }
  }

  return (
    <AuthShell
      title="Choose a new password"
      subtitle="Use a strong password that you do not reuse elsewhere."
      footer={<Link className="text-emerald-300 hover:text-emerald-200" to="/login">Back to sign in</Link>}
    >
      <form className="space-y-5" onSubmit={handleSubmit}>
        <label className="block">
          <span className="mb-2 block text-sm text-slate-300">New password</span>
          <input required minLength={8} maxLength={128} type="password" value={password} onChange={(event) => setPassword(event.target.value)} className="w-full rounded-xl border border-white/10 bg-slate-800 px-4 py-3 text-white outline-none focus:border-emerald-400" />
        </label>
        <label className="block">
          <span className="mb-2 block text-sm text-slate-300">Confirm password</span>
          <input required minLength={8} maxLength={128} type="password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} className="w-full rounded-xl border border-white/10 bg-slate-800 px-4 py-3 text-white outline-none focus:border-emerald-400" />
        </label>
        {message ? <p className="rounded-xl border border-emerald-400/30 bg-emerald-500/10 p-3 text-sm text-emerald-200">{message}</p> : null}
        {error ? <p className="rounded-xl border border-rose-400/30 bg-rose-500/10 p-3 text-sm text-rose-200">{error}</p> : null}
        <button type="submit" className="w-full rounded-xl bg-emerald-500 px-4 py-3 font-semibold text-white transition hover:bg-emerald-400">
          Reset password
        </button>
      </form>
    </AuthShell>
  );
}

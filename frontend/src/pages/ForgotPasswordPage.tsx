import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { AuthShell } from "./LoginPage";
import { forgotPassword } from "../utils/api";

export default function ForgotPasswordPage() {
  const [username, setUsername] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [developmentToken, setDevelopmentToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);
    setDevelopmentToken(null);
    try {
      const result = await forgotPassword(username);
      setMessage(result.detail);
      setDevelopmentToken(result.development_reset_token || null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The reset request could not be created.");
    }
  }

  return (
    <AuthShell
      title="Reset your password"
      subtitle="Enter your username to create a password reset request."
      footer={<Link className="text-emerald-300 hover:text-emerald-200" to="/login">Back to sign in</Link>}
    >
      <form className="space-y-5" onSubmit={handleSubmit}>
        <label className="block">
          <span className="mb-2 block text-sm text-slate-300">Username</span>
          <input required value={username} onChange={(event) => setUsername(event.target.value)} className="w-full rounded-xl border border-white/10 bg-slate-800 px-4 py-3 text-white outline-none focus:border-emerald-400" />
        </label>
        {message ? <p className="rounded-xl border border-emerald-400/30 bg-emerald-500/10 p-3 text-sm text-emerald-200">{message}</p> : null}
        {error ? <p className="rounded-xl border border-rose-400/30 bg-rose-500/10 p-3 text-sm text-rose-200">{error}</p> : null}
        {developmentToken ? (
          <Link to={"/reset-password?token=" + encodeURIComponent(developmentToken)} className="block rounded-xl border border-amber-400/30 bg-amber-500/10 p-3 text-sm text-amber-200">
            Development reset link
          </Link>
        ) : null}
        <button type="submit" className="w-full rounded-xl bg-emerald-500 px-4 py-3 font-semibold text-white transition hover:bg-emerald-400">
          Create reset request
        </button>
      </form>
    </AuthShell>
  );
}

import { FormEvent, useState } from "react";
import { KeyRound, MailCheck, ShieldAlert } from "lucide-react";
import { Link } from "react-router-dom";
import { Button, Card } from "../components/ui";
import { useAuth } from "../auth/AuthContext";
import { deactivateAccount, requestEmailVerification } from "../utils/api";

export default function SecurityPage() {
  const { user, changePassword, revokeAllSessions, logout } = useAuth();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [verificationToken, setVerificationToken] = useState<string | null>(null);
  const [deactivatePassword, setDeactivatePassword] = useState("");

  async function submitPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage(null);
    setError(null);
    if (newPassword !== confirmation) {
      setError("New passwords do not match.");
      return;
    }
    try {
      await changePassword(currentPassword, newPassword);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmation("");
      setMessage("Password changed. Other sessions were signed out.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Password could not be changed.");
    }
  }

  async function verifyEmail() {
    setError(null);
    try {
      const result = await requestEmailVerification();
      setVerificationToken(result.development_verification_token || null);
      setMessage(result.detail);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification could not be requested.");
    }
  }

  async function deactivate() {
    if (!window.confirm("Deactivate your account? You will be signed out immediately.")) return;
    setError(null);
    try {
      await deactivateAccount(deactivatePassword);
      await logout();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Account could not be deactivated.");
    }
  }

  return (
    <div className="space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <p className="text-sm text-emerald-300">Account security</p>
        <h2 className="mt-2 text-2xl font-semibold">Protect your account</h2>
        <p className="mt-2 text-sm text-slate-400">Manage your password, sessions, email verification, and account status.</p>
      </Card>

      {message ? <p className="rounded-xl border border-emerald-400/30 bg-emerald-500/10 p-3 text-sm text-emerald-200">{message}</p> : null}
      {error ? <p className="rounded-xl border border-rose-400/30 bg-rose-500/10 p-3 text-sm text-rose-200">{error}</p> : null}

      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex items-center gap-2 text-emerald-300"><KeyRound size={18} /><h3 className="font-semibold">Change password</h3></div>
        <form className="mt-5 grid gap-4 md:grid-cols-3" onSubmit={submitPassword}>
          <input required type="password" placeholder="Current password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} className="rounded-xl border border-white/10 bg-slate-800 px-3 py-2 text-white outline-none focus:border-emerald-400" />
          <input required minLength={8} type="password" placeholder="New password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} className="rounded-xl border border-white/10 bg-slate-800 px-3 py-2 text-white outline-none focus:border-emerald-400" />
          <input required minLength={8} type="password" placeholder="Confirm new password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} className="rounded-xl border border-white/10 bg-slate-800 px-3 py-2 text-white outline-none focus:border-emerald-400" />
          <Button type="submit" className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200 md:col-span-3">Change password</Button>
        </form>
      </Card>

      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex items-center gap-2 text-sky-300"><ShieldAlert size={18} /><h3 className="font-semibold">Active sessions</h3></div>
        <p className="mt-2 text-sm text-slate-400">Sign out every browser and device connected to this account.</p>
        <Button onClick={() => void revokeAllSessions()} className="mt-4 border-sky-400/30 bg-sky-500/10 text-sky-200">Revoke all sessions</Button>
      </Card>

      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex items-center gap-2 text-violet-300"><MailCheck size={18} /><h3 className="font-semibold">Email verification</h3></div>
        <p className="mt-2 text-sm text-slate-400">{user?.email || "No email address added."}</p>
        <p className="mt-1 text-sm text-slate-500">{user?.email_verified ? "Verified" : "Not verified"}</p>
        {user?.email && !user.email_verified ? <Button onClick={() => void verifyEmail()} className="mt-4 border-violet-400/30 bg-violet-500/10 text-violet-200">Request verification</Button> : null}
        {verificationToken ? (
          <Link to={"/verify-email?token=" + encodeURIComponent(verificationToken)} className="mt-3 block rounded-xl border border-amber-400/20 bg-amber-500/10 p-3 text-xs text-amber-200">
            Open development verification link
          </Link>
        ) : null}
      </Card>

      <Card className="border-rose-400/20 bg-rose-500/5 text-slate-100">
        <h3 className="font-semibold text-rose-200">Deactivate account</h3>
        <p className="mt-2 text-sm text-slate-400">This signs you out and prevents future logins until an administrator reactivates the account.</p>
        <input type="password" placeholder="Enter your password" value={deactivatePassword} onChange={(event) => setDeactivatePassword(event.target.value)} className="mt-4 w-full max-w-sm rounded-xl border border-white/10 bg-slate-800 px-3 py-2 text-white outline-none focus:border-rose-400" />
        <div><Button onClick={() => void deactivate()} disabled={!deactivatePassword} className="mt-3 border-rose-400/30 bg-rose-500/10 text-rose-200">Deactivate account</Button></div>
      </Card>
    </div>
  );
}

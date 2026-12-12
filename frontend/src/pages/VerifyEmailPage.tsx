import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { confirmEmailVerification } from "../utils/api";

export default function VerifyEmailPage() {
  const [params] = useSearchParams();
  const [message, setMessage] = useState("Verifying your email address...");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = params.get("token");
    if (!token) {
      setError("The verification token is missing.");
      return;
    }
    void confirmEmailVerification(token)
      .then((result) => setMessage(result.detail))
      .catch((err) => setError(err instanceof Error ? err.message : "Email verification failed."));
  }, [params]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-950 px-4 text-slate-100">
      <div className="max-w-md rounded-3xl border border-white/10 bg-slate-900 p-8 text-center">
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-300">Apex Learn</p>
        <h1 className="mt-3 text-2xl font-semibold">Email verification</h1>
        <p className={error ? "mt-4 text-sm text-rose-200" : "mt-4 text-sm text-emerald-200"}>{error || message}</p>
        <Link to="/login" className="mt-6 inline-flex rounded-xl bg-emerald-500 px-4 py-2 text-sm font-semibold text-white">Go to sign in</Link>
      </div>
    </div>
  );
}

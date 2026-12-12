import { useCallback, useEffect, useState } from "react";
import { ShieldCheck, UserRoundCog } from "lucide-react";
import { ErrorState, LoadingState } from "../components/AsyncState";
import { Button, Card } from "../components/ui";
import { fetchUsers, updateUserRole, updateUserStatus } from "../utils/api";
import type { CurrentUser } from "../utils/auth";
import { useAuth } from "../auth/AuthContext";

export default function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState<CurrentUser[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updatingId, setUpdatingId] = useState<number | null>(null);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setUsers((await fetchUsers()).items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Users could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  async function changeRole(target: CurrentUser, role: "student" | "teacher") {
    setUpdatingId(target.id);
    setError(null);
    try {
      const updated = await updateUserRole(target.id, role);
      setUsers((items) => items.map((item) => (item.id === updated.id ? updated : item)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "The user role could not be updated.");
    } finally {
      setUpdatingId(null);
    }
  }

  async function changeStatus(target: CurrentUser) {
    setUpdatingId(target.id);
    setError(null);
    try {
      const updated = await updateUserStatus(target.id, !target.is_active);
      setUsers((items) => items.map((item) => (item.id === updated.id ? updated : item)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "The account status could not be updated.");
    } finally {
      setUpdatingId(null);
    }
  }

  return (
    <div className="space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex items-center gap-3">
          <ShieldCheck className="text-emerald-300" />
          <div>
            <p className="text-sm text-emerald-300">Administrator controls</p>
            <h2 className="mt-1 text-2xl font-semibold">Manage account roles</h2>
          </div>
        </div>
        <p className="mt-3 text-sm text-slate-400">
          New accounts start as Students. Promote a specific account to Teacher when they need content-management access.
        </p>
      </Card>

      {loading ? <LoadingState message="Loading users..." /> : null}
      {error ? <ErrorState message={error} onRetry={() => void loadUsers()} /> : null}
      {!loading && !error ? (
        <Card className="border-white/10 bg-slate-900/70 p-0 text-slate-100">
          <div className="divide-y divide-white/10">
            {users.map((item) => (
              <div key={item.id} className="flex flex-col gap-4 p-5 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-center gap-3">
                  <UserRoundCog size={20} className="text-slate-400" />
                  <div>
                    <p className="font-semibold text-white">{item.username}</p>
                    <p className="text-sm text-slate-500">Account #{item.id}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <span className="rounded-full border border-white/10 px-3 py-1 text-xs uppercase tracking-wide text-slate-300">
                    {item.role}
                  </span>
                  <span className={item.is_active === false ? "rounded-full bg-rose-500/15 px-3 py-1 text-xs text-rose-200" : "rounded-full bg-emerald-500/15 px-3 py-1 text-xs text-emerald-200"}>
                    {item.is_active === false ? "inactive" : "active"}
                  </span>
                  {item.role !== "admin" && item.id !== currentUser?.id ? (
                    <>
                      <Button
                        disabled={updatingId === item.id}
                        onClick={() => void changeRole(item, item.role === "teacher" ? "student" : "teacher")}
                        className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200"
                      >
                        {updatingId === item.id ? "Saving..." : item.role === "teacher" ? "Make Student" : "Make Teacher"}
                      </Button>
                      <Button
                        disabled={updatingId === item.id}
                        onClick={() => void changeStatus(item)}
                        className="border-rose-400/30 bg-rose-500/10 text-rose-200"
                      >
                        {item.is_active === false ? "Reactivate" : "Deactivate"}
                      </Button>
                    </>
                  ) : null}
                </div>
              </div>
            ))}
          </div>
        </Card>
      ) : null}
    </div>
  );
}

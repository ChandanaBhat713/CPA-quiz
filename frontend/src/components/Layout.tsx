import { AnimatePresence, motion } from "framer-motion";
import {
  BarChart3,
  BookOpen,
  BrainCircuit,
  Clock3,
  FileUp,
  History,
  House,
  Menu,
  Moon,
  Search,
  Sun,
  Trophy,
  UserCircle,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

type Theme = "light" | "dark";

const THEME_STORAGE_KEY = "apex-learn.theme";

function getInitialTheme(): Theme {
  if (typeof window === "undefined") return "light";

  const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
  if (saved === "dark" || saved === "light") return saved;

  return window.matchMedia?.("(prefers-color-scheme: dark)").matches
    ? "dark"
    : "light";
}

const navItems = [
  { to: "/", label: "Dashboard", icon: House },
  { to: "/questions", label: "Questions", icon: BrainCircuit },
  { to: "/quiz/setup", label: "Quiz", icon: BookOpen },
  { to: "/review", label: "Review", icon: Search },
  { to: "/history", label: "History", icon: History },
  { to: "/bookmarks", label: "Bookmarks", icon: Trophy },
  { to: "/import", label: "Import PDF", icon: FileUp },
  { to: "/statistics", label: "Statistics", icon: BarChart3 },
];

export default function Layout({ children }: { children: React.ReactNode }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [theme, setTheme] = useState<Theme>(getInitialTheme);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const darkMode = theme === "dark";
  const [toasts, setToasts] = useState<
    Array<{ id: number; message: string; tone: string }>
  >([]);
  const roleNavItems = user?.role === "student"
    ? navItems.filter((item) => item.to !== "/import")
    : navItems;
  const visibleNavItems = user?.role === "admin"
    ? [...roleNavItems, { to: "/admin/users", label: "Manage users", icon: Trophy }]
    : roleNavItems;

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document.documentElement.classList.toggle("dark", darkMode);
    document.documentElement.style.colorScheme = theme;
    window.localStorage.setItem(THEME_STORAGE_KEY, theme);
  }, [darkMode, theme]);

  useEffect(() => {
    const handler = (event: Event) => {
      const customEvent = event as CustomEvent<{
        message: string;
        tone?: string;
      }>;
      const { message, tone = "info" } = customEvent.detail || {};
      const id = Date.now();
      setToasts((prev) => [...prev, { id, message, tone }]);
      window.setTimeout(() => {
        setToasts((prev) => prev.filter((toast) => toast.id !== id));
      }, 2600);
    };
    window.addEventListener("app:toast", handler as EventListener);
    return () =>
      window.removeEventListener("app:toast", handler as EventListener);
  }, []);

  useEffect(() => {
    setMobileNavOpen(false);
    setProfileOpen(false);
  }, [location.pathname]);

  const isActiveRoute = (path: string) =>
    path === "/"
      ? location.pathname === "/" || location.pathname === "/dashboard"
      : location.pathname === path || location.pathname.startsWith(path + "/");

  return (
    <div className="app-shell min-h-screen transition-colors">
      <div className="flex min-h-screen flex-col lg:flex-row">
        <aside className={(mobileNavOpen ? "block" : "hidden") + " w-full border-b border-white/10 bg-slate-900/80 p-4 backdrop-blur lg:block lg:w-72 lg:border-b-0 lg:border-r lg:p-6"}>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.25em] text-emerald-400">
                Apex Learn
              </p>
              <h2 className="mt-1 text-xl font-semibold">EdTech OS</h2>
            </div>
            <button
              type="button"
              className="theme-toggle rounded-full border border-white/10 p-2 text-slate-300 transition hover:border-emerald-400/50 hover:text-emerald-300"
              onClick={() => setTheme((value) => (value === "dark" ? "light" : "dark"))}
              aria-label={darkMode ? "Switch to light mode" : "Switch to dark mode"}
              title={darkMode ? "Switch to light mode" : "Switch to dark mode"}
            >
              {darkMode ? <Sun size={16} /> : <Moon size={16} />}
            </button>
          </div>

          <nav className="mt-8 space-y-2">
            {visibleNavItems.map(({ to, label, icon: Icon }) => {
              const active = isActiveRoute(to);
              return (
                <Link
                  key={to}
                  to={to}
                  onClick={() => setMobileNavOpen(false)}
                  className={`flex items-center gap-3 rounded-xl px-3 py-3 text-sm transition ${active ? "bg-emerald-500/15 text-emerald-300" : "text-slate-300 hover:bg-white/5 hover:text-white"}`}
                >
                  <Icon size={16} />
                  <span>{label}</span>
                </Link>
              );
            })}
          </nav>

          <div className="mt-10 rounded-2xl border border-emerald-400/20 bg-emerald-500/10 p-4">
            <div className="flex items-center gap-2 text-emerald-300">
              <Clock3 size={16} />
              <span className="text-sm font-medium">Study Sprint</span>
            </div>
            <p className="mt-2 text-sm text-slate-300">
              Start a focused quiz whenever you are ready.
            </p>
            <button
              type="button"
              className="mt-4 rounded-full bg-emerald-500 px-3 py-2 text-sm font-semibold text-white"
              onClick={() => navigate("/quiz/setup")}
            >
              Start a quiz
            </button>
          </div>
        </aside>

        <div className="flex-1">
          <header className="border-b border-white/10 bg-slate-900/70 px-4 py-4 backdrop-blur sm:px-6 lg:px-8">
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  className="rounded-full border border-white/10 p-2 text-slate-300 lg:hidden"
                  onClick={() => setMobileNavOpen((open) => !open)}
                  aria-label={mobileNavOpen ? "Close navigation menu" : "Open navigation menu"}
                  aria-expanded={mobileNavOpen}
                >
                  <Menu size={16} />
                </button>
                <div>
                  <p className="text-sm text-slate-400">
                    Premium learning workspace
                  </p>
                  <h1 className="text-lg font-semibold">
                    {visibleNavItems.find(
                      (item) =>
                        isActiveRoute(item.to),
                    )?.label || "Dashboard"}
                  </h1>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Link
                  to="/questions"
                  className="flex items-center gap-2 rounded-full border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-300 transition hover:border-emerald-400/50 hover:text-white"
                  aria-label="Search questions"
                >
                  <Search size={14} />
                  <span className="hidden sm:inline">Search questions</span>
                </Link>
                <div className="relative">
                  <button
                    type="button"
                    onClick={() => setProfileOpen((open) => !open)}
                    className="rounded-full border border-white/10 p-2 text-slate-300 transition hover:border-emerald-400/50 hover:text-emerald-200"
                    aria-label="Open profile menu"
                    aria-expanded={profileOpen}
                    title="Profile"
                  >
                    <UserCircle size={19} />
                  </button>
                  {profileOpen ? (
                    <div className="absolute right-0 top-12 z-50 w-56 rounded-2xl border border-white/10 bg-slate-900 p-4 text-left shadow-2xl shadow-black/30">
                      <p className="font-semibold text-white">{user?.username}</p>
                      <p className="mt-1 text-xs uppercase tracking-wide text-slate-500">{user?.role}</p>
                      <Link
                        to="/account/security"
                        onClick={() => setProfileOpen(false)}
                        className="mt-4 block rounded-xl border border-white/10 px-3 py-2 text-sm text-slate-300 transition hover:border-emerald-400/40 hover:text-emerald-200"
                      >
                        Account security
                      </Link>
                      <button
                        type="button"
                        onClick={() => void logout()}
                        className="mt-4 w-full rounded-xl border border-rose-400/30 px-3 py-2 text-sm text-rose-200 transition hover:bg-rose-500/10"
                      >
                        Sign out
                      </button>
                    </div>
                  ) : null}
                </div>
              </div>
            </div>
          </header>

          <main className="px-4 py-6 sm:px-6 lg:px-8">
            <AnimatePresence mode="wait">
              <motion.div
                key={location.pathname}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.2 }}
              >
                {children}
              </motion.div>
            </AnimatePresence>
          </main>
        </div>
      </div>

      <div className="pointer-events-none fixed bottom-4 right-4 z-50 flex flex-col gap-2">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={`rounded-xl border px-4 py-3 text-sm shadow-lg ${toast.tone === "success" ? "border-emerald-500/30 bg-emerald-500/15 text-emerald-200" : toast.tone === "error" ? "border-rose-500/30 bg-rose-500/15 text-rose-200" : "border-sky-500/30 bg-sky-500/15 text-sky-200"}`}
          >
            {toast.message}
          </div>
        ))}
      </div>
    </div>
  );
}

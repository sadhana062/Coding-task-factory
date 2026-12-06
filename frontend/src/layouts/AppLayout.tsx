import React, { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  Bell,
  ChevronRight,
  Code2,
  FileBarChart2,
  FolderGit2,
  LayoutDashboard,
  ListChecks,
  Menu,
  Microscope,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Target,
  User,
  X,
} from "lucide-react";
import { AmbientBackground } from "../components/AmbientBackground";
import { api } from "../services/api";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/repositories", label: "Repository Management", icon: FolderGit2 },
  { to: "/analysis", label: "Repository Analysis", icon: Microscope },
  { to: "/generator", label: "Task Generator", icon: Sparkles },
  { to: "/tasks", label: "Generated Tasks", icon: ListChecks },
  { to: "/solutions", label: "Reference Solutions", icon: Code2 },
  { to: "/validation", label: "Test & Validation", icon: ShieldCheck },
  { to: "/reports", label: "Validation Reports", icon: FileBarChart2 },
  { to: "/settings", label: "Settings", icon: Settings },
];

const ROUTE_TITLES: Record<string, string> = {
  "/": "Dashboard",
  "/repositories": "Repository Management",
  "/analysis": "Repository Analysis",
  "/generator": "Task Generator",
  "/tasks": "Generated Tasks",
  "/solutions": "Reference Solutions",
  "/validation": "Test & Validation",
  "/reports": "Validation Reports",
  "/settings": "Settings",
};

export const AppLayout: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<{
    repositories: Array<{ id: number; name: string; language: string | null }>;
    tasks: Array<{ id: number; task_code: string; title: string; status: string }>;
  } | null>(null);
  const [notifOpen, setNotifOpen] = useState(false);
  const [activities, setActivities] = useState<
    Array<{ id: number; title: string; details: string | null; status: string; created_at: string }>
  >([]);

  const baseRoute =
    location.pathname.startsWith("/tasks/") && location.pathname !== "/tasks"
      ? "/tasks"
      : location.pathname;
  const pageTitle = location.pathname.startsWith("/tasks/")
    ? "Task Package Details"
    : ROUTE_TITLES[baseRoute] || "Coding Task Factory";

  useEffect(() => {
    const timer = setTimeout(async () => {
      if (searchQuery.trim().length >= 2) {
        try {
          const res = await api.globalSearch(searchQuery.trim());
          setSearchResults(res);
        } catch {
          setSearchResults(null);
        }
      } else {
        setSearchResults(null);
      }
    }, 250);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  const toggleNotifications = async () => {
    const next = !notifOpen;
    setNotifOpen(next);
    if (next) {
      try {
        const stats = await api.getDashboardStats();
        setActivities(stats.recent_activities.slice(0, 6));
      } catch {
        // ignore
      }
    }
  };

  return (
    <div className="relative min-h-screen text-slate-100">
      <AmbientBackground />

      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Fixed Dark Glass Sidebar */}
      <aside
        className={`glass-panel fixed inset-y-0 left-0 z-40 flex w-72 flex-col border-r border-blue-500/20 transition-transform duration-300 lg:translate-x-0 ${
          sidebarOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-blue-500/15 px-5 py-5">
          <div className="flex items-center gap-3">
            <div className="relative flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 via-cyan-500 to-purple-600 shadow-lg shadow-blue-600/30">
              <Target className="h-5 w-5 text-white" />
            </div>
            <div>
              <div className="text-sm font-extrabold tracking-wider text-white">
                CODING TASK
              </div>
              <div className="text-[11px] font-semibold tracking-[0.22em] text-cyan-400">
                FACTORY
              </div>
            </div>
          </div>
          <button
            className="rounded-lg p-1.5 text-slate-400 hover:bg-white/5 hover:text-white lg:hidden"
            onClick={() => setSidebarOpen(false)}
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1.5 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `group relative flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-all duration-200 ${
                    isActive
                      ? "bg-blue-600/20 text-white shadow-[0_0_24px_rgba(37,99,235,0.28)] border border-blue-500/40"
                      : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-100 border border-transparent"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    {isActive && (
                      <span className="absolute left-0 top-2 bottom-2 w-1 rounded-r-full bg-gradient-to-b from-cyan-400 to-blue-500" />
                    )}
                    <Icon
                      className={`h-4 w-4 transition-colors ${
                        isActive ? "text-cyan-400" : "text-slate-400 group-hover:text-blue-400"
                      }`}
                    />
                    <span className="truncate">{item.label}</span>
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-blue-500/15 p-4">
          <div className="rounded-xl border border-blue-500/20 bg-blue-950/30 p-3 text-xs">
            <div className="flex items-center gap-2 font-semibold text-cyan-300">
              <Activity className="h-3.5 w-3.5" />
              <span>Task Validation Pipeline</span>
            </div>
            <p className="mt-1 text-slate-400">
              Deterministic & AI-assisted benchmark generator with isolated Docker verification.
            </p>
          </div>
        </div>
      </aside>

      {/* Main Content Wrapper */}
      <div className="relative z-10 flex min-h-screen flex-col lg:pl-72">
        {/* Glassmorphism Header */}
        <header className="glass-panel sticky top-0 z-20 flex items-center justify-between gap-4 border-b border-blue-500/15 px-4 py-3.5 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              className="rounded-lg border border-blue-500/25 bg-white/5 p-2 text-slate-300 hover:text-white lg:hidden"
              onClick={() => setSidebarOpen(true)}
              aria-label="Toggle navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <div className="flex items-center gap-1.5 text-xs text-slate-400">
                <span>Platform</span>
                <ChevronRight className="h-3.5 w-3.5 text-slate-600" />
                <span className="text-cyan-400">{pageTitle}</span>
              </div>
              <h1 className="text-lg font-bold tracking-tight text-white sm:text-xl">
                {pageTitle}
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Global Search */}
            <div className="relative hidden md:block">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search repos or task IDs..."
                className="w-64 rounded-xl border border-blue-500/20 bg-[#070B18]/80 py-2 pl-9 pr-3 text-sm text-slate-200 placeholder-slate-500 outline-none transition focus:border-cyan-400/50 focus:ring-2 focus:ring-blue-500/20"
              />
              {searchResults && (
                <div className="glass-panel absolute right-0 mt-2 w-80 rounded-xl p-2 shadow-2xl">
                  {searchResults.repositories.length === 0 && searchResults.tasks.length === 0 ? (
                    <div className="px-3 py-2 text-xs text-slate-400">No matches found.</div>
                  ) : (
                    <div className="space-y-2">
                      {searchResults.repositories.length > 0 && (
                        <div>
                          <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                            Repositories
                          </div>
                          {searchResults.repositories.map((r) => (
                            <button
                              key={r.id}
                              onClick={() => {
                                setSearchQuery("");
                                setSearchResults(null);
                                navigate(`/analysis?repo=${r.id}`);
                              }}
                              className="flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs hover:bg-blue-500/15"
                            >
                              <span className="truncate font-medium text-slate-200">{r.name}</span>
                              <span className="text-cyan-400">{r.language || "N/A"}</span>
                            </button>
                          ))}
                        </div>
                      )}
                      {searchResults.tasks.length > 0 && (
                        <div>
                          <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                            Tasks
                          </div>
                          {searchResults.tasks.map((t) => (
                            <button
                              key={t.id}
                              onClick={() => {
                                setSearchQuery("");
                                setSearchResults(null);
                                navigate(`/tasks/${t.id}`);
                              }}
                              className="flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs hover:bg-blue-500/15"
                            >
                              <span className="truncate text-slate-200">
                                <span className="mr-1.5 font-mono text-cyan-400">{t.task_code}</span>
                                {t.title}
                              </span>
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Notification Bell */}
            <div className="relative">
              <button
                onClick={toggleNotifications}
                className="relative rounded-xl border border-blue-500/20 bg-white/[0.04] p-2.5 text-slate-300 transition hover:border-cyan-400/40 hover:text-white"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-cyan-400" />
              </button>
              {notifOpen && (
                <div className="glass-panel absolute right-0 mt-2 w-80 rounded-xl p-3 shadow-2xl">
                  <div className="mb-2 flex items-center justify-between border-b border-blue-500/15 pb-2">
                    <span className="text-xs font-semibold text-white">Recent Platform Events</span>
                    <button
                      onClick={() => setNotifOpen(false)}
                      className="text-xs text-slate-400 hover:text-white"
                    >
                      Close
                    </button>
                  </div>
                  <div className="space-y-2 max-h-64 overflow-y-auto">
                    {activities.length === 0 ? (
                      <p className="text-xs text-slate-400">No recent events recorded.</p>
                    ) : (
                      activities.map((a) => (
                        <div key={a.id} className="rounded-lg bg-white/[0.03] p-2 text-xs">
                          <div className="font-medium text-slate-200">{a.title}</div>
                          {a.details && <div className="mt-0.5 text-slate-400">{a.details}</div>}
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* User Profile */}
            <div className="flex items-center gap-2.5 rounded-xl border border-blue-500/20 bg-white/[0.04] px-3 py-1.5">
              <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-blue-500 to-purple-600">
                <User className="h-4 w-4 text-white" />
              </div>
              <div className="hidden sm:block text-left">
                <div className="text-xs font-semibold text-white">Engineering Lead</div>
                <div className="text-[10px] text-cyan-400">Benchmark Studio</div>
              </div>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
};

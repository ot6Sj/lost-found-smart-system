import { useEffect, useState } from "react";
import { Home, Wrench, PlusCircle, Search, Layers, User, Shield, Sun, Moon } from "lucide-react";
import HomePage from "./pages/HomePage";
import VisionLab from "./pages/VisionLab";
import DeclarePage from "./pages/DeclarePage";
import SearchPage from "./pages/SearchPage";
import ObjectsPage from "./pages/ObjectsPage";
import ObjectDetailPage from "./pages/ObjectDetailPage";
import DashboardPage from "./pages/DashboardPage";
import AdminPage from "./pages/AdminPage";

const NAV_ITEMS = [
  { id: "home", label: "Board", icon: Home },
  { id: "search", label: "Find mine", icon: Search },
  { id: "declare", label: "Pin item", icon: PlusCircle },
  { id: "objects", label: "All items", icon: Layers },
  { id: "lab", label: "Workbench", icon: Wrench },
  { id: "dashboard", label: "My notes", icon: User },
  { id: "admin", label: "Admin", icon: Shield },
];

export default function App() {
  const [tab, setTab] = useState("home");
  const [detailId, setDetailId] = useState(null);
  const [theme, setTheme] = useState(() => {
    const saved = localStorage.getItem("lf_theme");
    return saved === "dark" ? "dark" : "light";
  });

  const isDark = theme === "dark";

  useEffect(() => {
    document.documentElement.classList.toggle("dark", isDark);
    localStorage.setItem("lf_theme", theme);
  }, [theme, isDark]);

  function toggleTheme() {
    setTheme((t) => (t === "dark" ? "light" : "dark"));
  }

  function openObject(id) {
    setDetailId(id);
    setTab("detail");
  }

  return (
    <div className="min-h-screen bg-paper dark:bg-paper-dark text-ink dark:text-ink-dark transition-colors duration-150">
      {/* Desktop Left Sidebar & Tablet Icon Rail */}
      <aside className="hidden md:flex flex-col fixed inset-y-0 left-0 z-20 border-r w-16 lg:w-60 bg-surface dark:bg-surface-dark border-kraft-line dark:border-[#443b31] transition-colors duration-150">
        <div className="h-16 px-3 lg:px-4 flex items-center gap-3 border-b border-kraft-line/80 dark:border-[#443b31]">
          <button
            type="button"
            onClick={() => setTab("home")}
            className="w-9 h-9 ui-ctrl bg-terracotta text-white font-display font-bold text-sm flex items-center justify-center shrink-0"
          >
            LF
          </button>
          <div className="hidden lg:block min-w-0">
            <div className="font-display font-bold text-sm truncate">Lost &amp; Found</div>
            <div className="font-hand text-base text-terracotta leading-none truncate">
              campus board
            </div>
          </div>
        </div>

        <nav className="flex-1 p-2 lg:p-3 space-y-1" aria-label="Main navigation">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = tab === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => setTab(id)}
                title={label}
                className={`w-full flex items-center justify-center lg:justify-start gap-3 px-2.5 lg:px-3 py-2.5 ui-ctrl text-sm font-medium transition-colors duration-150 ${
                  active
                    ? "bg-terracotta text-white"
                    : "text-ink/70 dark:text-ink-dark/70 hover:text-ink dark:hover:text-ink-dark hover:bg-kraft/40 dark:hover:bg-kraft-dark"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="hidden lg:inline truncate">{label}</span>
              </button>
            );
          })}
        </nav>

        {/* Light / Dark Mode Switch */}
        <div className="p-2 lg:p-3 border-t border-kraft-line/80 dark:border-[#443b31] space-y-2">
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={`Switch to ${isDark ? "light" : "dark"} mode`}
            className="w-full flex items-center justify-center lg:justify-between gap-2 px-2.5 lg:px-3 py-2 ui-ctrl border border-kraft-line dark:border-[#443b31] bg-paper dark:bg-paper-dark hover:border-terracotta text-xs font-semibold text-ink dark:text-ink-dark transition-colors"
          >
            <span className="inline-flex items-center gap-2">
              {isDark ? <Sun className="w-4 h-4 text-mustard" /> : <Moon className="w-4 h-4 text-terracotta" />}
              <span className="hidden lg:inline">{isDark ? "Warm paper" : "Evening lamp"}</span>
            </span>
            <span
              className={`hidden lg:inline-flex items-center w-8 h-4 rounded-full p-0.5 transition-colors ${
                isDark ? "bg-terracotta justify-end" : "bg-kraft-line justify-start"
              }`}
            >
              <span className="w-3 h-3 rounded-full bg-white" />
            </span>
          </button>

          <div className="hidden lg:block px-1 text-[11px] text-ink/55 dark:text-ink-dark/55">
            Visual resemblance, not certainty.
          </div>
        </div>
      </aside>

      {/* Mobile Top Bar */}
      <header className="md:hidden sticky top-0 z-20 h-14 px-4 flex items-center justify-between border-b bg-surface/95 dark:bg-surface-dark/95 backdrop-blur border-kraft-line dark:border-[#443b31]">
        <button type="button" onClick={() => setTab("home")} className="flex items-center gap-2">
          <span className="w-8 h-8 ui-ctrl bg-terracotta text-white font-display font-bold text-xs flex items-center justify-center">
            LF
          </span>
          <span className="font-display font-bold text-sm">Lost &amp; Found</span>
        </button>

        <button
          type="button"
          onClick={toggleTheme}
          aria-label={`Switch to ${isDark ? "light" : "dark"} mode`}
          className="inline-flex items-center gap-1.5 px-2.5 py-1.5 ui-ctrl border border-kraft-line dark:border-[#443b31] bg-paper dark:bg-paper-dark text-xs font-medium"
        >
          {isDark ? <Sun className="w-3.5 h-3.5 text-mustard" /> : <Moon className="w-3.5 h-3.5 text-terracotta" />}
          {isDark ? "Paper" : "Lamp"}
        </button>
      </header>

      {/* Main Content */}
      <main className="md:pl-16 lg:pl-60 pb-20 md:pb-10">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-10 py-7">
          {tab === "home" && <HomePage onNavigate={setTab} onOpenObject={openObject} />}
          {tab === "lab" && <VisionLab />}
          {tab === "declare" && <DeclarePage dark={isDark} onCreated={() => setTab("objects")} />}
          {tab === "search" && <SearchPage onOpenObject={openObject} />}
          {tab === "objects" && <ObjectsPage onOpenObject={openObject} />}
          {tab === "detail" && <ObjectDetailPage dark={isDark} objectId={detailId} onBack={() => setTab("objects")} />}
          {tab === "dashboard" && <DashboardPage onOpenObject={openObject} />}
          {tab === "admin" && <AdminPage />}
        </div>
      </main>

      {/* Mobile Bottom Tab Bar */}
      <nav
        aria-label="Mobile navigation"
        className="md:hidden fixed bottom-0 inset-x-0 z-30 border-t h-16 grid grid-cols-5 items-center px-2 bg-surface dark:bg-surface-dark border-kraft-line dark:border-[#443b31]"
      >
        {[
          { id: "home", label: "Board", icon: Home },
          { id: "search", label: "Find", icon: Search },
          { id: "declare", label: "Pin item", icon: PlusCircle, central: true },
          { id: "lab", label: "Bench", icon: Wrench },
          { id: "dashboard", label: "Notes", icon: User },
        ].map(({ id, label, icon: Icon, central }) => {
          const active = tab === id;
          if (central) {
            return (
              <button
                key={id}
                type="button"
                onClick={() => setTab(id)}
                className="flex flex-col items-center justify-center -mt-4"
              >
                <span className="w-12 h-12 rounded-full bg-terracotta text-white flex items-center justify-center border-2 border-paper dark:border-paper-dark">
                  <Icon className="w-5 h-5" />
                </span>
                <span className="text-[10px] font-medium mt-0.5 text-ink/80 dark:text-ink-dark/80">
                  {label}
                </span>
              </button>
            );
          }
          return (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`flex flex-col items-center justify-center gap-0.5 text-[10px] font-medium ${
                active ? "text-terracotta" : "text-ink/60 dark:text-ink-dark/60"
              }`}
            >
              <Icon className="w-5 h-5" />
              {label}
            </button>
          );
        })}
      </nav>
    </div>
  );
}

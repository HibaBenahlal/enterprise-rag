import {
  BarChart3,
  FileText,
  Gauge,
  LogOut,
  MessageSquareText,
  Search,
  Settings,
  Sparkles,
} from "lucide-react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

const LINKS = [
  { to: "/dashboard", label: "Tableau de bord", icon: Gauge },
  { to: "/documents", label: "Documents", icon: FileText },
  { to: "/assistant", label: "Assistant IA", icon: MessageSquareText },
  { to: "/search", label: "Explorateur de recherche", icon: Search },
  { to: "/evaluation", label: "Évaluation", icon: BarChart3 },
  { to: "/settings", label: "Paramètres", icon: Settings },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div className="flex min-h-screen">
      <aside className="hidden md:flex w-64 flex-col bg-navy-900 text-white shrink-0">
        <div className="px-5 py-6 border-b border-white/10">
          <div className="flex items-center gap-2">
            <Sparkles className="text-atlas-100" size={26} />
            <div>
              <div className="font-bold text-lg leading-tight">Atlas Knowledge AI</div>
              <div className="text-xs text-slate-300">Enterprise RAG • Atlas Technologies</div>
            </div>
          </div>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-1">
          {LINKS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition-colors ${
                  isActive ? "bg-atlas-600 text-white" : "text-slate-200 hover:bg-white/10"
                }`
              }
            >
              <Icon size={18} /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="px-4 py-4 border-t border-white/10 text-sm">
          <div className="font-medium truncate">{user?.full_name || user?.email}</div>
          <div className="text-xs text-slate-300 mb-3">{user?.role}</div>
          <button
            onClick={() => {
              logout();
              navigate("/login");
            }}
            className="flex items-center gap-2 text-slate-200 hover:text-white text-sm"
          >
            <LogOut size={16} /> Déconnexion
          </button>
        </div>
      </aside>
      <main className="flex-1 min-w-0">
        <div className="md:hidden bg-navy-900 text-white px-4 py-3 flex items-center gap-2">
          <Sparkles size={20} />
          <span className="font-bold">Atlas Knowledge AI</span>
        </div>
        <nav className="md:hidden flex overflow-x-auto gap-1 bg-navy-800 px-2 py-2">
          {LINKS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex items-center gap-1.5 whitespace-nowrap rounded-md px-2.5 py-1.5 text-xs ${
                  isActive ? "bg-atlas-600" : "text-slate-200"
                }`
              }
            >
              <Icon size={14} /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="p-4 sm:p-6 max-w-[1400px] mx-auto">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

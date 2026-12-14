import { Lock, Mail, Sparkles } from "lucide-react";
import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

const DEMO_ACCOUNTS = [
  { label: "Administrateur", email: "admin@atlas.ma", password: "Admin123!" },
  { label: "Employée", email: "employee@atlas.ma", password: "Employee123!" },
  { label: "Manager RH", email: "hr@atlas.ma", password: "HrManager123!" },
  { label: "Manager Finance", email: "finance@atlas.ma", password: "Finance123!" },
];

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("admin@atlas.ma");
  const [password, setPassword] = useState("Admin123!");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await login(email, password);
      navigate("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de connexion");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-navy-950 flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="text-center text-white mb-8">
          <Sparkles className="mx-auto mb-3 text-atlas-100" size={40} />
          <h1 className="text-3xl font-bold">Atlas Knowledge AI</h1>
          <p className="text-slate-300 mt-2">Recherche documentaire intelligente — Enterprise RAG</p>
        </div>
        <form onSubmit={submit} className="bg-white rounded-2xl shadow-xl p-6 space-y-4">
          <h2 className="text-lg font-semibold text-navy-900">Connexion</h2>
          {error && <div className="bg-red-50 border border-red-200 text-red-700 rounded-lg px-3 py-2 text-sm">{error}</div>}
          <label className="block">
            <span className="text-sm font-medium text-slate-600 flex items-center gap-1.5"><Mail size={14} /> Adresse e-mail</span>
            <input
              className="mt-1 w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-atlas-500"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium text-slate-600 flex items-center gap-1.5"><Lock size={14} /> Mot de passe</span>
            <input
              type="password"
              className="mt-1 w-full border border-slate-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-atlas-500"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          <button
            disabled={busy}
            className="w-full bg-atlas-600 hover:bg-atlas-700 disabled:opacity-60 text-white font-semibold rounded-lg py-2.5"
          >
            {busy ? "Connexion…" : "Se connecter"}
          </button>
          <div className="pt-2 border-t border-slate-100">
            <p className="text-xs text-slate-500 mb-2">Comptes de démonstration locale (fictifs) :</p>
            <div className="grid grid-cols-2 gap-2">
              {DEMO_ACCOUNTS.map((a) => (
                <button
                  key={a.email}
                  type="button"
                  onClick={() => {
                    setEmail(a.email);
                    setPassword(a.password);
                  }}
                  className="text-xs bg-atlas-50 hover:bg-atlas-100 border border-atlas-100 rounded-lg px-2 py-1.5 text-atlas-700"
                >
                  {a.label}
                </button>
              ))}
            </div>
          </div>
        </form>
        <p className="text-center text-xs text-slate-400 mt-4">
          Corpus de démonstration entièrement fictif — Atlas Technologies (Maroc).
        </p>
      </div>
    </div>
  );
}

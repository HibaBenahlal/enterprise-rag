import { Activity, Bot, Cpu, Database, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { useAuth } from "../hooks/useAuth";
import { Card, ErrorBox, PageTitle, Spinner } from "../components/ui";
import { fetchHealth } from "../services/api";
import { api } from "../services/api";
import type { DashboardStats } from "../types";

export default function Settings() {
  const { user } = useAuth();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [health, setHealth] = useState<string>("");
  const [ready, setReady] = useState<string>("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.get<DashboardStats>("/api/v1/dashboard/stats").then(setStats).catch((e) => setError(e.message));
    fetchHealth("/health")
      .then((r) => setHealth(JSON.stringify(r)))
      .catch(() => setHealth("injoignable"));
    fetchHealth("/ready")
      .then((r) => setReady(JSON.stringify(r)))
      .catch(() => setReady("injoignable"));
  }, []);

  const isAdmin = user?.role === "Admin";

  return (
    <div>
      <PageTitle title="Paramètres" subtitle="Informations sur les modèles utilisés et l'état réel des services (aucune valeur fictive)." />
      {error && (
        <div className="mb-4">
          <ErrorBox message={error} />
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-4 mb-4">
        <Card className="p-4">
          <h3 className="font-semibold text-navy-900 flex items-center gap-2 mb-3"><ShieldCheck className="text-atlas-600" size={18} /> Session et rôle</h3>
          {!user ? (
            <Spinner label="Chargement du profil…" />
          ) : (
            <dl className="text-sm space-y-2">
              <div className="flex justify-between"><dt className="text-slate-500">Utilisateur</dt><dd className="font-medium">{user.full_name || user.email}</dd></div>
              <div className="flex justify-between"><dt className="text-slate-500">E-mail</dt><dd>{user.email}</dd></div>
              <div className="flex justify-between"><dt className="text-slate-500">Rôle</dt><dd className="font-medium">{user.role}</dd></div>
              <div className="flex justify-between"><dt className="text-slate-500">Périmètre d'accès</dt><dd className="text-right">{perimeter(user.role)}</dd></div>
            </dl>
          )}
          {!isAdmin && (
            <p className="text-xs text-slate-500 mt-3">
              Seuls les administrateurs peuvent modifier la configuration serveur (.env) et accéder à tous les documents.
            </p>
          )}
        </Card>

        <Card className="p-4">
          <h3 className="font-semibold text-navy-900 flex items-center gap-2 mb-3"><Activity className="text-atlas-600" size={18} /> État des services</h3>
          <dl className="text-sm space-y-2">
            <div className="flex justify-between gap-4"><dt className="text-slate-500">GET /health</dt><dd className="truncate font-mono text-xs">{health || "…"}</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-slate-500">GET /ready (base)</dt><dd className="truncate font-mono text-xs">{ready || "…"}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Documents indexés</dt><dd className="font-medium">{stats ? `${stats.document_count} doc. • ${stats.chunk_count} chunks` : "…"}</dd></div>
          </dl>
        </Card>

        <Card className="p-4">
          <h3 className="font-semibold text-navy-900 flex items-center gap-2 mb-3"><Cpu className="text-atlas-600" size={18} /> Embeddings et recherche</h3>
          <dl className="text-sm space-y-2">
            <div className="flex justify-between gap-4"><dt className="text-slate-500">Backend embeddings</dt><dd className="font-mono text-xs text-right">{stats?.embedding_backend || "…"}</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-slate-500">Modèle cible (prod.)</dt><dd className="font-mono text-xs text-right">intfloat/multilingual-e5-base</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Préfixes E5</dt><dd className="font-mono text-xs">query: / passage:</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Reranker cible</dt><dd className="font-mono text-xs text-right">BAAI/bge-reranker-v2-m3</dd></div>
          </dl>
          <p className="text-xs text-slate-500 mt-3">
            En mode léger (hashing), les scores sont lexicaux : changez de modèle implique une <strong>réindexation complète</strong> des documents.
          </p>
        </Card>

        <Card className="p-4">
          <h3 className="font-semibold text-navy-900 flex items-center gap-2 mb-3"><Bot className="text-atlas-600" size={18} /> LLM et génération</h3>
          <dl className="text-sm space-y-2">
            <div className="flex justify-between"><dt className="text-slate-500">Fournisseur configuré</dt><dd className="font-mono text-xs">{stats?.llm_provider || "…"}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Alternatives</dt><dd className="font-mono text-xs text-right">Groq API / Ollama local</dd></div>
            <div className="flex justify-between gap-4"><dt className="text-slate-500">Base vectorielle</dt><dd className="font-mono text-xs text-right">{stats?.vector_store_backend || "…"}</dd></div>
            <div className="flex justify-between"><dt className="text-slate-500">Base relationnelle</dt><dd className="flex items-center gap-1"><Database size={14} /> PostgreSQL (Docker) / SQLite (dev)</dd></div>
          </dl>
          <p className="text-xs text-slate-500 mt-3">
            Sans clé API ni Ollama, l'assistant fonctionne en mode extractif explicite (extraits cités, aucun LLM simulé). Configurez{" "}
            <code className="bg-slate-100 px-1 rounded">LLM_PROVIDER</code> dans le fichier <code className="bg-slate-100 px-1 rounded">.env</code> du backend.
          </p>
        </Card>
      </div>

      <Card className="p-4">
        <h3 className="font-semibold text-navy-900 mb-2">Variables d'environnement principales (backend)</h3>
        <pre className="text-xs bg-slate-50 border border-slate-200 rounded-lg p-3 overflow-x-auto text-slate-700">{`DATABASE_URL=postgresql+psycopg://rag:***@postgres:5432/enterprise_rag
EMBEDDING_BACKEND=sentence_transformers   # ou hashing (mode léger)
EMBEDDING_MODEL=intfloat/multilingual-e5-base
VECTOR_STORE_BACKEND=auto                  # chroma | memory
RERANKER_ENABLED=true                      # BAAI/bge-reranker-v2-m3
LLM_PROVIDER=groq                          # groq | ollama | none
GROQ_API_KEY=***                           # jamais en dur dans le code`}</pre>
      </Card>
    </div>
  );
}

function perimeter(role: string): string {
  switch (role) {
    case "Admin":
      return "Tous départements, tous niveaux";
    case "HR Manager":
      return "RH + Administration, jusqu'à CONFIDENTIEL";
    case "Finance Manager":
      return "Finance + Administration, jusqu'à CONFIDENTIEL";
    default:
      return "Tous départements, PUBLIC/INTERNAL uniquement";
  }
}

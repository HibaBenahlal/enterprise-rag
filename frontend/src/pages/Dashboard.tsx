import { FileStack, Layers, MessagesSquare, Timer } from "lucide-react";
import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, ErrorBox, PageTitle, Spinner } from "../components/ui";
import { api } from "../services/api";
import type { DashboardStats } from "../types";

const COLORS = ["#1f5fa8", "#2f6fb2", "#5b9bd5", "#8fb8dd", "#3d7ab8", "#123a63"];
const DEPT_LABELS: Record<string, string> = {
  hr: "Ressources Humaines",
  finance: "Finance",
  it: "Informatique",
  legal: "Juridique",
  administration: "Administration",
  project_management: "Gestion de projets",
};

export default function Dashboard() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get<DashboardStats>("/api/v1/dashboard/stats").then(setStats).catch((e) => setError(e.message));
  }, []);

  if (error) return <ErrorBox message={error} />;
  if (!stats) return <Spinner label="Chargement des statistiques…" />;

  const deptData = Object.entries(stats.by_department).map(([name, value]) => ({
    name: DEPT_LABELS[name] || name,
    value,
  }));
  const statusData = Object.entries(stats.by_status).map(([name, value]) => ({ name, value }));

  const cards = [
    { label: "Documents", value: stats.document_count, icon: FileStack },
    { label: "Passages (chunks)", value: stats.chunk_count, icon: Layers },
    { label: "Questions posées", value: stats.question_count, icon: MessagesSquare },
    { label: "Temps moyen de réponse", value: `${stats.avg_response_time_ms.toFixed(0)} ms`, icon: Timer },
  ];

  return (
    <div>
      <PageTitle title="Tableau de bord" subtitle="Vue d'ensemble du corpus indexé et de l'activité de l'assistant (données réelles du backend)." />
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        {cards.map(({ label, value, icon: Icon }) => (
          <Card key={label} className="p-4 flex items-center gap-3">
            <div className="bg-atlas-50 text-atlas-600 rounded-lg p-2.5"><Icon size={22} /></div>
            <div>
              <div className="text-2xl font-bold text-navy-900">{value}</div>
              <div className="text-xs text-slate-500">{label}</div>
            </div>
          </Card>
        ))}
      </div>

      <div className="grid lg:grid-cols-2 gap-4 mb-6">
        <Card className="p-4">
          <h3 className="font-semibold text-navy-900 mb-2">Répartition par département</h3>
          {deptData.length === 0 ? (
            <p className="text-slate-500 text-sm py-8 text-center">Aucun document indexé.</p>
          ) : (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={deptData} dataKey="value" nameKey="name" outerRadius={90} label>
                  {deptData.map((_, i) => (
                    <Cell key={i} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          )}
        </Card>
        <Card className="p-4">
          <h3 className="font-semibold text-navy-900 mb-2">Statuts d'indexation</h3>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={statusData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis allowDecimals={false} />
              <Tooltip />
              <Bar dataKey="value" fill="#1f5fa8" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <Card className="p-4">
        <h3 className="font-semibold text-navy-900 mb-3">Activité récente</h3>
        {stats.recent_activity.length === 0 ? (
          <p className="text-slate-500 text-sm">Aucune activité récente.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {stats.recent_activity.map((a, i) => (
              <div key={i} className="py-2 flex items-center justify-between gap-4 text-sm">
                <span className="truncate">{a.label}</span>
                <span className="text-slate-500 shrink-0">
                  {a.status} • {new Date(a.created_at).toLocaleDateString("fr-FR")}
                </span>
              </div>
            ))}
          </div>
        )}
        <div className="mt-4 pt-3 border-t border-slate-100 text-xs text-slate-500">
          Embeddings : {stats.embedding_backend} ({stats.embedding_model}) • LLM : {stats.llm_provider || "none"} • Vecteurs :{" "}
          {stats.vector_store_backend}
        </div>
      </Card>
    </div>
  );
}

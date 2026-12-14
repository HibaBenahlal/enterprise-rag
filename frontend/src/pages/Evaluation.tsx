import { Play } from "lucide-react";
import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, ErrorBox, PageTitle, Spinner } from "../components/ui";
import { api } from "../services/api";

interface StrategyMetrics {
  level?: string;
  n_questions?: number;
  n_answerable?: number;
  n_unanswerable?: number;
  recall_at_1?: number;
  recall_at_3?: number;
  recall_at_5?: number;
  precision_at_5?: number;
  mrr?: number;
  ndcg_at_5?: number;
  latency_ms_mean?: number;
  latency_ms_p50?: number;
  latency_ms_p95?: number;
  unanswerable_correct_refusal_rate?: number | null;
}

interface RunOut {
  id: string;
  metrics: Record<string, StrategyMetrics>;
  created_at: string;
}

const LABELS: Record<string, string> = {
  semantic: "Sémantique",
  hybrid: "Hybride",
  hybrid_rerank: "Hybride + rerank",
};

export default function Evaluation() {
  const [current, setCurrent] = useState<RunOut | null>(null);
  const [history, setHistory] = useState<RunOut[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function loadHistory() {
    try {
      const rows = await api.get<RunOut[]>("/api/v1/evaluation/results");
      setHistory(rows);
      if (rows.length > 0) setCurrent(rows[0]);
    } catch {
      /* history optional */
    }
  }

  useEffect(() => {
    loadHistory();
  }, []);

  async function run() {
    setBusy(true);
    setError("");
    try {
      const res = await api.post<RunOut>("/api/v1/evaluation/run", {
        dataset_path: "data/evaluation/questions.json",
        strategies: ["semantic", "hybrid", "hybrid_rerank"],
      });
      setCurrent(res);
      loadHistory();
    } catch (e) {
      setError(
        e instanceof Error
          ? `${e.message} — vérifiez que le corpus est généré et indexé (scripts/generate_documents.py, generate_evaluation_dataset.py, seed_database.py).`
          : "Échec du benchmark"
      );
    } finally {
      setBusy(false);
    }
  }

  const chartData = current
    ? Object.entries(current.metrics).map(([strategy, m]) => ({
        name: LABELS[strategy] || strategy,
        "Recall@5": round(m.recall_at_5),
        "Précision@5": round(m.precision_at_5),
        MRR: round(m.mrr),
        "nDCG@5": round(m.ndcg_at_5),
      }))
    : [];

  return (
    <div>
      <PageTitle
        title="Évaluation"
        subtitle="Benchmark réel des trois stratégies sur le dataset de 100 questions (métriques au niveau document, questions sans réponse évaluées séparément)."
      />
      <div className="flex items-center gap-3 mb-4">
        <button
          onClick={run}
          disabled={busy}
          className="flex items-center gap-2 bg-atlas-600 hover:bg-atlas-700 disabled:opacity-60 text-white text-sm font-medium rounded-lg px-4 py-2.5"
        >
          <Play size={16} /> {busy ? "Benchmark en cours…" : "Lancer le benchmark"}
        </button>
        {current?.created_at && (
          <span className="text-xs text-slate-500">
            Dernier run : {new Date(current.created_at).toLocaleString("fr-FR")}
          </span>
        )}
      </div>

      {error && (
        <div className="mb-4">
          <ErrorBox message={error} />
        </div>
      )}

      {busy ? (
        <Spinner label="Évaluation des 100 questions sur les 3 stratégies…" />
      ) : !current ? (
        <Card className="p-6 text-sm text-slate-600">
          Aucun résultat pour le moment. Lancez le benchmark pour comparer recherche sémantique, hybride et hybride +
          reranking (Recall@k, Précision@5, MRR, nDCG@5, latences).
        </Card>
      ) : (
        <>
          <Card className="p-4 mb-4">
            <h3 className="font-semibold text-navy-900 mb-2">Comparaison des stratégies</h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis domain={[0, 1]} />
                <Tooltip />
                <Legend />
                <Bar dataKey="Recall@5" fill="#1f5fa8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Précision@5" fill="#5b9bd5" radius={[4, 4, 0, 0]} />
                <Bar dataKey="MRR" fill="#8fb8dd" radius={[4, 4, 0, 0]} />
                <Bar dataKey="nDCG@5" fill="#123a63" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>

          <Card className="p-4 mb-4 overflow-x-auto">
            <table className="w-full text-sm min-w-[760px]">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-200">
                  <th className="py-2 pr-3">Stratégie</th>
                  <th className="py-2 pr-3">Recall@1</th>
                  <th className="py-2 pr-3">Recall@3</th>
                  <th className="py-2 pr-3">Recall@5</th>
                  <th className="py-2 pr-3">Précision@5</th>
                  <th className="py-2 pr-3">MRR</th>
                  <th className="py-2 pr-3">nDCG@5</th>
                  <th className="py-2 pr-3">Latence moy.</th>
                  <th className="py-2 pr-3">P95</th>
                  <th className="py-2">Refus correct</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(current.metrics).map(([strategy, m]) => (
                  <tr key={strategy} className="border-b border-slate-100">
                    <td className="py-2 pr-3 font-medium">{LABELS[strategy] || strategy}</td>
                    <td className="py-2 pr-3">{fmt(m.recall_at_1)}</td>
                    <td className="py-2 pr-3">{fmt(m.recall_at_3)}</td>
                    <td className="py-2 pr-3 font-semibold">{fmt(m.recall_at_5)}</td>
                    <td className="py-2 pr-3">{fmt(m.precision_at_5)}</td>
                    <td className="py-2 pr-3">{fmt(m.mrr)}</td>
                    <td className="py-2 pr-3">{fmt(m.ndcg_at_5)}</td>
                    <td className="py-2 pr-3">{m.latency_ms_mean?.toFixed(0)} ms</td>
                    <td className="py-2 pr-3">{m.latency_ms_p95?.toFixed(0)} ms</td>
                    <td className="py-2">{m.unanswerable_correct_refusal_rate == null ? "n/a" : fmt(m.unanswerable_correct_refusal_rate)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="text-xs text-slate-400 mt-3">
              Niveau document • {current.metrics.semantic?.n_questions ?? "—"} questions ({current.metrics.semantic?.n_answerable ?? "—"} avec
              réponse, {current.metrics.semantic?.n_unanswerable ?? "—"} sans réponse). Résultats détaillés :{" "}
              <code>results/benchmark.json</code>, <code>benchmark.csv</code>, <code>evaluation_report.md</code>.
            </p>
          </Card>

          {history.length > 1 && (
            <Card className="p-4">
              <h3 className="font-semibold text-navy-900 mb-2">Historique des runs</h3>
              <div className="divide-y divide-slate-100 text-sm">
                {history.map((h) => (
                  <button key={h.id} onClick={() => setCurrent(h)} className="w-full text-left py-2 hover:bg-slate-50 flex justify-between">
                    <span>{new Date(h.created_at).toLocaleString("fr-FR")}</span>
                    <span className="text-slate-500">Recall@5 hybride+rerank : {fmt(h.metrics.hybrid_rerank?.recall_at_5)}</span>
                  </button>
                ))}
              </div>
            </Card>
          )}
        </>
      )}
    </div>
  );
}

function round(v?: number): number {
  return v == null ? 0 : Math.round(v * 1000) / 1000;
}
function fmt(v?: number | null): string {
  return v == null ? "—" : v.toFixed(3);
}

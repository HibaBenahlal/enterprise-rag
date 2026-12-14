import { GitCompare, Search } from "lucide-react";
import { FormEvent, useState } from "react";
import { Card, ErrorBox, PageTitle, Spinner } from "../components/ui";
import { api } from "../services/api";
import type { SearchHit, Strategy } from "../types";

const STRATEGIES: Array<{ value: Strategy; label: string; hint: string }> = [
  { value: "semantic", label: "Recherche sémantique", hint: "Embeddings multilingues uniquement" },
  { value: "hybrid", label: "Recherche hybride", hint: "Vectoriel + BM25 fusionnés (RRF)" },
  { value: "hybrid_rerank", label: "Hybride + reranking", hint: "Hybride puis réordonnancement cross-encoder" },
];

interface SearchResponse {
  query: string;
  strategy: string;
  results: SearchHit[];
  response_time_ms: number;
}

export default function SearchExplorer() {
  const [query, setQuery] = useState("congé annuel télétravail remboursement");
  const [strategy, setStrategy] = useState<Strategy>("hybrid_rerank");
  const [results, setResults] = useState<SearchHit[]>([]);
  const [timeMs, setTimeMs] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [comparison, setComparison] = useState<Record<Strategy, SearchResponse> | null>(null);

  async function run(e?: FormEvent) {
    e?.preventDefault();
    if (!query.trim()) return;
    setBusy(true);
    setError("");
    setComparison(null);
    try {
      const res = await api.post<SearchResponse>("/api/v1/search", { query, strategy, top_k: 5 });
      setResults(res.results);
      setTimeMs(res.response_time_ms);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de recherche");
    } finally {
      setBusy(false);
    }
  }

  async function compareAll() {
    if (!query.trim()) return;
    setBusy(true);
    setError("");
    try {
      const entries = await Promise.all(
        STRATEGIES.map(async (s) => [
          s.value,
          await api.post<SearchResponse>("/api/v1/search", { query, strategy: s.value, top_k: 5 }),
        ] as const)
      );
      const map = Object.fromEntries(entries) as Record<Strategy, SearchResponse>;
      setComparison(map);
      setResults(map[strategy].results);
      setTimeMs(map[strategy].response_time_ms);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erreur de comparaison");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageTitle
        title="Explorateur de recherche"
        subtitle="Recherche documentaire sans génération LLM : inspectez les passages, leurs scores et comparez les trois stratégies."
      />
      <Card className="p-4 mb-4">
        <form onSubmit={run} className="flex flex-col lg:flex-row gap-3">
          <div className="flex items-center gap-2 border border-slate-300 rounded-lg px-3 flex-1">
            <Search size={16} className="text-slate-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Votre requête…"
              className="py-2.5 text-sm flex-1 focus:outline-none"
            />
          </div>
          <div className="flex gap-2 flex-wrap">
            {STRATEGIES.map((s) => (
              <button
                key={s.value}
                type="button"
                title={s.hint}
                onClick={() => setStrategy(s.value)}
                className={`text-xs rounded-full px-3 py-2 border ${
                  strategy === s.value ? "bg-atlas-600 text-white border-atlas-600" : "border-slate-300 text-slate-600"
                }`}
              >
                {s.label}
              </button>
            ))}
          </div>
          <button disabled={busy} className="bg-atlas-600 hover:bg-atlas-700 disabled:opacity-60 text-white text-sm font-medium rounded-lg px-4 py-2">
            Rechercher
          </button>
          <button
            type="button"
            onClick={compareAll}
            disabled={busy}
            className="flex items-center gap-1.5 border border-atlas-600 text-atlas-700 hover:bg-atlas-50 disabled:opacity-60 text-sm rounded-lg px-4 py-2"
          >
            <GitCompare size={16} /> Comparer les 3 stratégies
          </button>
        </form>
        {error && (
          <div className="mt-3">
            <ErrorBox message={error} />
          </div>
        )}
      </Card>

      {comparison && (
        <div className="grid md:grid-cols-3 gap-4 mb-4">
          {STRATEGIES.map((s) => {
            const r = comparison[s.value];
            const top = r.results[0];
            return (
              <Card key={s.value} className="p-4">
                <div className="font-semibold text-navy-900 text-sm">{s.label}</div>
                <div className="text-xs text-slate-500 mt-1">
                  {r.results.length} passage(s) • {r.response_time_ms.toFixed(0)} ms
                </div>
                {top ? (
                  <div className="text-xs mt-2 text-slate-600">
                    Top : <span className="font-medium">{top.document_name}</span>
                    <div className="text-slate-500 truncate mt-0.5">{top.section_title || "—"}</div>
                  </div>
                ) : (
                  <div className="text-xs mt-2 text-slate-500">Aucun résultat.</div>
                )}
              </Card>
            );
          })}
        </div>
      )}

      {busy ? (
        <Spinner label="Recherche en cours…" />
      ) : results.length === 0 ? (
        <p className="text-slate-500 text-sm">Lancez une recherche pour afficher les passages récupérés et leurs scores.</p>
      ) : (
        <div>
          <p className="text-xs text-slate-500 mb-3">
            {results.length} résultat(s) en {timeMs?.toFixed(0)} ms — {STRATEGIES.find((s) => s.value === strategy)?.label}. Les scores sont des
            mesures de pertinence, pas des probabilités de véracité.
          </p>
          <div className="space-y-3">
            {results.map((h, i) => (
              <Card key={h.chunk_id} className="p-4">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
                  <div className="text-sm font-medium text-navy-900">
                    <span className="text-slate-400 mr-2">{i + 1}.</span>
                    {h.document_name}
                    <span className="text-slate-500 font-normal ml-2">
                      {h.section_title} {h.page_number ? `• page ${h.page_number}` : ""}
                    </span>
                  </div>
                  <span className="text-xs bg-atlas-50 text-atlas-700 border border-atlas-100 rounded-full px-2.5 py-0.5">
                    score {h.score.toFixed(3)}
                  </span>
                </div>
                <div className="h-1.5 bg-slate-100 rounded-full mb-2 overflow-hidden">
                  <div
                    className="h-full bg-atlas-500 rounded-full"
                    style={{ width: `${Math.max(4, Math.min(100, Math.abs(h.score) * 100))}%` }}
                  />
                </div>
                <p className="text-sm text-slate-700 leading-relaxed">{h.excerpt}</p>
                <div className="text-xs text-slate-400 mt-2">
                  {h.department} • {h.confidentiality_level} • méthode : {h.retrieval_method}
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

import { Download, Eye, RefreshCw, Search, Trash2, UploadCloud, X } from "lucide-react";
import { DragEvent, useCallback, useEffect, useRef, useState } from "react";
import { Card, ErrorBox, PageTitle, Spinner, StatusBadge } from "../components/ui";
import { api } from "../services/api";
import type { Chunk, DocumentItem } from "../types";

const DEPARTMENTS = [
  ["hr", "Ressources Humaines"],
  ["finance", "Finance"],
  ["it", "Informatique"],
  ["legal", "Juridique"],
  ["administration", "Administration"],
  ["project_management", "Gestion de projets"],
] as const;

const LEVELS = ["PUBLIC", "INTERNAL", "CONFIDENTIAL", "RESTRICTED"];

export default function Documents() {
  const [docs, setDocs] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [query, setQuery] = useState("");
  const [deptFilter, setDeptFilter] = useState("");
  const [dragOver, setDragOver] = useState(false);
  const [department, setDepartment] = useState("administration");
  const [level, setLevel] = useState("INTERNAL");
  const [preview, setPreview] = useState<DocumentItem | null>(null);
  const [chunks, setChunks] = useState<Chunk[]>([]);
  const fileRef = useRef<HTMLInputElement>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      setDocs(await api.get<DocumentItem[]>("/api/v1/documents"));
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur de chargement");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function upload(file: File) {
    setBusy(true);
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("department", department);
      form.append("confidentiality_level", level);
      await api.postForm("/api/v1/documents/upload", form);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Échec de l'import");
    } finally {
      setBusy(false);
    }
  }

  function onDrop(e: DragEvent) {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) upload(file);
  }

  async function act(id: string, action: "reindex" | "delete") {
    setBusy(true);
    try {
      if (action === "reindex") await api.post(`/api/v1/documents/${id}/reindex`, {});
      else if (window.confirm("Supprimer définitivement ce document (fichier, chunks, vecteurs) ?"))
        await api.delete(`/api/v1/documents/${id}`);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Action impossible");
    } finally {
      setBusy(false);
    }
  }

  async function openPreview(doc: DocumentItem) {
    setPreview(doc);
    setChunks([]);
    try {
      setChunks(await api.get<Chunk[]>(`/api/v1/documents/${doc.id}/chunks`));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Prévisualisation impossible");
    }
  }

  const filtered = docs.filter(
    (d) =>
      (!deptFilter || d.department === deptFilter) &&
      (!query || d.original_filename.toLowerCase().includes(query.toLowerCase()))
  );

  return (
    <div>
      <PageTitle title="Documents" subtitle="Importez des PDF, DOCX ou TXT : extraction, chunking, embeddings et indexation sont automatiques." />

      <Card className="p-4 mb-4">
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
          className={`border-2 border-dashed rounded-xl p-6 text-center transition-colors ${
            dragOver ? "border-atlas-500 bg-atlas-50" : "border-slate-300"
          }`}
        >
          <UploadCloud className="mx-auto text-atlas-600 mb-2" size={32} />
          <p className="text-sm text-slate-600 mb-3">
            Glissez-déposez un fichier ici, ou cliquez pour parcourir (PDF, DOCX, TXT — 10 Mo max).
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3">
            <select value={department} onChange={(e) => setDepartment(e.target.value)} className="border border-slate-300 rounded-lg px-2 py-1.5 text-sm">
              {DEPARTMENTS.map(([v, l]) => (
                <option key={v} value={v}>{l}</option>
              ))}
            </select>
            <select value={level} onChange={(e) => setLevel(e.target.value)} className="border border-slate-300 rounded-lg px-2 py-1.5 text-sm">
              {LEVELS.map((l) => (
                <option key={l} value={l}>{l}</option>
              ))}
            </select>
            <button
              onClick={() => fileRef.current?.click()}
              disabled={busy}
              className="bg-atlas-600 hover:bg-atlas-700 disabled:opacity-60 text-white text-sm font-medium rounded-lg px-4 py-2"
            >
              {busy ? "Traitement…" : "Importer un document"}
            </button>
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.docx,.txt"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) upload(f);
                e.target.value = "";
              }}
            />
          </div>
        </div>
      </Card>

      {error && (
        <div className="mb-4">
          <ErrorBox message={error} />
        </div>
      )}

      <Card className="p-4">
        <div className="flex flex-wrap gap-3 mb-4">
          <div className="flex items-center gap-2 border border-slate-300 rounded-lg px-2 flex-1 min-w-[220px]">
            <Search size={16} className="text-slate-400" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Rechercher un document…"
              className="py-2 text-sm flex-1 focus:outline-none"
            />
          </div>
          <select value={deptFilter} onChange={(e) => setDeptFilter(e.target.value)} className="border border-slate-300 rounded-lg px-2 py-2 text-sm">
            <option value="">Tous les départements</option>
            {DEPARTMENTS.map(([v, l]) => (
              <option key={v} value={v}>{l}</option>
            ))}
          </select>
        </div>

        {loading ? (
          <Spinner label="Chargement des documents…" />
        ) : filtered.length === 0 ? (
          <p className="text-slate-500 text-sm py-6 text-center">Aucun document visible pour votre rôle.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-left text-slate-500 border-b border-slate-200">
                  <th className="py-2 pr-3">Document</th>
                  <th className="py-2 pr-3">Département</th>
                  <th className="py-2 pr-3">Confidentialité</th>
                  <th className="py-2 pr-3">Chunks</th>
                  <th className="py-2 pr-3">Statut</th>
                  <th className="py-2">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filtered.map((d) => (
                  <tr key={d.id} className="border-b border-slate-100 hover:bg-slate-50">
                    <td className="py-2 pr-3">
                      <div className="font-medium text-navy-900">{d.original_filename}</div>
                      <div className="text-xs text-slate-500">
                        {d.file_type.toUpperCase()} • v{d.document_version}
                        {d.error_message && <span className="text-red-600"> — {d.error_message}</span>}
                      </div>
                    </td>
                    <td className="py-2 pr-3">{d.department}</td>
                    <td className="py-2 pr-3">{d.confidentiality_level}</td>
                    <td className="py-2 pr-3">{d.chunk_count}</td>
                    <td className="py-2 pr-3"><StatusBadge status={d.status} /></td>
                    <td className="py-2">
                      <div className="flex gap-1">
                        <button title="Prévisualiser les chunks" onClick={() => openPreview(d)} className="p-1.5 rounded hover:bg-slate-200 text-slate-600"><Eye size={16} /></button>
                        <button title="Télécharger" onClick={() => api.download(d.id, d.original_filename).catch((e) => setError(e.message))} className="p-1.5 rounded hover:bg-slate-200 text-slate-600"><Download size={16} /></button>
                        <button title="Réindexer" disabled={busy} onClick={() => act(d.id, "reindex")} className="p-1.5 rounded hover:bg-slate-200 text-slate-600 disabled:opacity-40"><RefreshCw size={16} /></button>
                        <button title="Supprimer" disabled={busy} onClick={() => act(d.id, "delete")} className="p-1.5 rounded hover:bg-red-100 text-red-600 disabled:opacity-40"><Trash2 size={16} /></button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {preview && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50" onClick={() => setPreview(null)}>
          <div className="bg-white rounded-xl max-w-3xl w-full max-h-[85vh] overflow-hidden flex flex-col" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200">
              <h3 className="font-semibold text-navy-900 truncate">{preview.original_filename}</h3>
              <button onClick={() => setPreview(null)} className="text-slate-500 hover:text-slate-800"><X size={20} /></button>
            </div>
            <div className="overflow-y-auto p-4 space-y-3">
              {chunks.length === 0 ? (
                <p className="text-slate-500 text-sm">Aucun chunk (document non indexé ou en échec).</p>
              ) : (
                chunks.map((c) => (
                  <div key={c.chunk_id} className="border border-slate-200 rounded-lg p-3 text-sm">
                    <div className="text-xs text-slate-500 mb-1">
                      #{c.chunk_index} {c.section_title && `• ${c.section_title}`} {c.page_number ? `• page ${c.page_number}` : ""}
                    </div>
                    <p className="whitespace-pre-wrap">{c.content}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

import { Bot, Copy, FileText, MessageSquarePlus, Send, ThumbsDown, ThumbsUp, Trash2, User } from "lucide-react";
import { FormEvent, useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { ErrorBox, PageTitle } from "../components/ui";
import { api } from "../services/api";
import type { ChatMessage, ConversationSummary, Strategy } from "../types";

const SUGGESTIONS = [
  "Combien de jours de congé annuel ai-je ?",
  "Quelles sont les règles du télétravail ?",
  "Quel est le plafond de remboursement d'hôtel en déplacement ?",
  "Quels sont les seuils de validation des achats en MAD ?",
  "Comment fonctionne la politique des mots de passe ?",
];

const STRATEGY_LABELS: Record<Strategy, string> = {
  semantic: "Sémantique",
  hybrid: "Hybride (BM25 + vecteurs)",
  hybrid_rerank: "Hybride + reranking",
};

interface AskResponse {
  answer: string;
  sources: ChatMessage["sources"];
  retrieval_method: string;
  response_time_ms: number;
  conversation_id: string;
  generation_mode: string;
  message_id: string;
}

export default function Assistant() {
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [strategy, setStrategy] = useState<Strategy>("hybrid_rerank");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [activeSource, setActiveSource] = useState<number | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadConversations = useCallback(async () => {
    try {
      setConversations(await api.get<ConversationSummary[]>("/api/v1/conversations"));
    } catch {
      /* conversations are optional context */
    }
  }, []);

  useEffect(() => {
    loadConversations();
  }, [loadConversations]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, busy]);

  async function openConversation(id: string) {
    setError("");
    try {
      const conv = await api.get<{ messages: ChatMessage[] }>(`/api/v1/conversations/${id}`);
      setConversationId(id);
      setMessages(conv.messages.map((m) => ({ ...m, sources: m.sources || [] })));
      setActiveSource(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Conversation introuvable");
    }
  }

  function newConversation() {
    setConversationId(null);
    setMessages([]);
    setActiveSource(null);
    setError("");
  }

  async function send(question: string) {
    const q = question.trim();
    if (!q || busy) return;
    setError("");
    setBusy(true);
    setMessages((prev) => [...prev, { id: `local-${Date.now()}`, role: "user", content: q }]);
    setInput("");
    try {
      const res = await api.post<AskResponse>("/api/v1/ask", {
        question: q,
        conversation_id: conversationId,
        strategy,
      });
      setConversationId(res.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          id: res.message_id,
          role: "assistant",
          content: res.answer,
          sources: res.sources,
          response_time_ms: res.response_time_ms,
          retrieval_method: res.retrieval_method,
          generation_mode: res.generation_mode,
        },
      ]);
      loadConversations();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur du service d'assistant");
      setMessages((prev) => prev.slice(0, -1));
    } finally {
      setBusy(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    send(input);
  }

  async function feedback(messageId: string, rating: number) {
    try {
      await api.post("/api/v1/feedback", { message_id: messageId, rating });
      setMessages((prev) => prev.map((m) => (m.id === messageId ? { ...m, feedback: rating } : m)));
    } catch {
      /* feedback is best-effort */
    }
  }

  const lastSources = [...messages].reverse().find((m) => m.role === "assistant")?.sources || [];

  return (
    <div>
      <PageTitle title="Assistant IA" subtitle="Posez une question en langage naturel : les réponses sont générées uniquement à partir de vos documents autorisés, avec citations vérifiables." />
      {error && (
        <div className="mb-4">
          <ErrorBox message={error} />
        </div>
      )}

      <div className="grid lg:grid-cols-[240px_1fr_320px] gap-4 items-start">
        {/* Conversations */}
        <div className="bg-white rounded-xl border border-slate-200 p-3">
          <button
            onClick={newConversation}
            className="w-full flex items-center justify-center gap-2 bg-atlas-600 hover:bg-atlas-700 text-white text-sm font-medium rounded-lg px-3 py-2 mb-3"
          >
            <MessageSquarePlus size={16} /> Nouvelle conversation
          </button>
          <div className="space-y-1 max-h-[420px] overflow-y-auto">
            {conversations.length === 0 && <p className="text-xs text-slate-500 px-1">Aucune conversation pour le moment.</p>}
            {conversations.map((c) => (
              <div key={c.id} className={`group flex items-center rounded-lg ${c.id === conversationId ? "bg-atlas-50" : ""}`}>
                <button onClick={() => openConversation(c.id)} className="flex-1 text-left px-2 py-2 min-w-0">
                  <div className="text-sm truncate font-medium text-navy-900">{c.title || "Conversation"}</div>
                  <div className="text-xs text-slate-500">{c.message_count} messages</div>
                </button>
                <button
                  title="Supprimer"
                  onClick={async () => {
                    await api.delete(`/api/v1/conversations/${c.id}`).catch(() => {});
                    if (c.id === conversationId) newConversation();
                    loadConversations();
                  }}
                  className="p-1.5 text-slate-400 hover:text-red-600 opacity-0 group-hover:opacity-100"
                >
                  <Trash2 size={14} />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Chat */}
        <div className="bg-white rounded-xl border border-slate-200 flex flex-col min-h-[560px]">
          <div className="flex flex-wrap items-center gap-2 px-4 py-3 border-b border-slate-100">
            <span className="text-sm font-medium text-slate-600">Stratégie de recherche :</span>
            {(Object.keys(STRATEGY_LABELS) as Strategy[]).map((s) => (
              <button
                key={s}
                onClick={() => setStrategy(s)}
                className={`text-xs rounded-full px-3 py-1.5 border ${
                  strategy === s
                    ? "bg-atlas-600 text-white border-atlas-600"
                    : "border-slate-300 text-slate-600 hover:bg-slate-50"
                }`}
              >
                {STRATEGY_LABELS[s]}
              </button>
            ))}
          </div>

          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && (
              <div className="text-center py-8">
                <Bot className="mx-auto text-atlas-500 mb-3" size={36} />
                <p className="text-slate-600 mb-4">Posez une question sur les documents d'Atlas Technologies.</p>
                <div className="flex flex-wrap justify-center gap-2">
                  {SUGGESTIONS.map((s) => (
                    <button
                      key={s}
                      onClick={() => send(s)}
                      className="text-xs bg-atlas-50 hover:bg-atlas-100 border border-atlas-100 text-atlas-700 rounded-full px-3 py-1.5"
                    >
                      {s}
                    </button>
                  ))}
                </div>
              </div>
            )}
            {messages.map((m) =>
              m.role === "user" ? (
                <div key={m.id} className="flex justify-end gap-2">
                  <div className="bg-navy-900 text-white rounded-2xl rounded-br-sm px-4 py-2.5 max-w-[80%] text-sm whitespace-pre-wrap">
                    {m.content}
                  </div>
                  <User className="text-slate-400 shrink-0 mt-1" size={18} />
                </div>
              ) : (
                <div key={m.id} className="flex gap-2">
                  <Bot className="text-atlas-600 shrink-0 mt-1" size={18} />
                  <div className="flex-1 min-w-0">
                    <div className="bg-slate-50 border border-slate-200 rounded-2xl rounded-bl-sm px-4 py-3">
                      <div className="markdown-body text-sm">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>{m.content}</ReactMarkdown>
                      </div>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 mt-1.5 text-xs text-slate-500">
                      {m.response_time_ms != null && <span>{m.response_time_ms.toFixed(0)} ms</span>}
                      {m.generation_mode && (
                        <span className="bg-slate-200 rounded-full px-2 py-0.5" title="Mode de génération réel utilisé par le backend">
                          {m.generation_mode === "extractive_fallback_no_llm"
                            ? "Sans LLM configuré : réponse extractive"
                            : m.generation_mode}
                        </span>
                      )}
                      <button
                        onClick={() => navigator.clipboard.writeText(m.content)}
                        className="flex items-center gap-1 hover:text-atlas-600"
                      >
                        <Copy size={12} /> Copier
                      </button>
                      <button
                        onClick={() => feedback(m.id, 1)}
                        className={`flex items-center gap-1 hover:text-emerald-600 ${m.feedback === 1 ? "text-emerald-600 font-semibold" : ""}`}
                      >
                        <ThumbsUp size={12} /> Utile
                      </button>
                      <button
                        onClick={() => feedback(m.id, -1)}
                        className={`flex items-center gap-1 hover:text-red-600 ${m.feedback === -1 ? "text-red-600 font-semibold" : ""}`}
                      >
                        <ThumbsDown size={12} /> Pas utile
                      </button>
                      {m.sources && m.sources.length > 0 && (
                        <span className="flex gap-1 ml-1">
                          {m.sources.map((s) => (
                            <button
                              key={s.citation_id}
                              onClick={() => setActiveSource(s.citation_id)}
                              className="bg-atlas-600 text-white rounded-full w-5 h-5 text-[11px] leading-5"
                              title={s.document_name}
                            >
                              {s.citation_id}
                            </button>
                          ))}
                        </span>
                      )}
                    </div>
                  </div>
                </div>
              )
            )}
            {busy && <p className="text-sm text-slate-500 italic">Recherche et génération en cours…</p>}
            <div ref={bottomRef} />
          </div>

          <form onSubmit={onSubmit} className="border-t border-slate-100 p-3 flex gap-2">
            <input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Posez votre question…"
              className="flex-1 border border-slate-300 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-atlas-500"
            />
            <button
              disabled={busy || !input.trim()}
              className="bg-atlas-600 hover:bg-atlas-700 disabled:opacity-50 text-white rounded-lg px-4 flex items-center gap-2 text-sm font-medium"
            >
              <Send size={16} /> Envoyer
            </button>
          </form>
        </div>

        {/* Sources panel */}
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h3 className="font-semibold text-navy-900 flex items-center gap-2 mb-3">
            <FileText size={18} className="text-atlas-600" /> Sources de la dernière réponse
          </h3>
          {lastSources.length === 0 ? (
            <p className="text-sm text-slate-500">Les extraits utilisés apparaîtront ici, avec document, section et page.</p>
          ) : (
            <div className="space-y-3 max-h-[520px] overflow-y-auto">
              {lastSources.map((s) => (
                <div
                  key={s.citation_id}
                  className={`border rounded-lg p-3 text-sm transition-colors ${
                    activeSource === s.citation_id ? "border-atlas-500 bg-atlas-50" : "border-slate-200"
                  }`}
                >
                  <div className="flex items-center gap-2 mb-1">
                    <span className="bg-atlas-600 text-white rounded-full w-5 h-5 text-center text-[11px] leading-5 shrink-0">
                      {s.citation_id}
                    </span>
                    <span className="font-medium text-navy-900 truncate">{s.document_name}</span>
                  </div>
                  <div className="text-xs text-slate-500 mb-1">
                    {s.section || "Sans section"} {s.page ? `• page ${s.page}` : ""}
                  </div>
                  <p className="text-slate-600 leading-relaxed">« {s.excerpt} »</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

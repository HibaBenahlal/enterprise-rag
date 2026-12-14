export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
}

export interface DocumentItem {
  id: string;
  filename: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  department: string;
  confidentiality_level: string;
  document_version: string;
  status: string;
  error_message: string;
  chunk_count: number;
  page_count: number;
  language: string;
  created_at: string;
}

export interface Chunk {
  chunk_id: string;
  document_id: string;
  document_name: string;
  content: string;
  page_number: number | null;
  section_title: string;
  paragraph_index: number;
  department: string;
  confidentiality_level: string;
  chunk_index: number;
}

export interface Source {
  citation_id: number;
  document_name: string;
  page: number | null;
  section: string;
  excerpt: string;
  chunk_id: string;
  document_id: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  response_time_ms?: number;
  retrieval_method?: string;
  generation_mode?: string;
  feedback?: number;
}

export interface ConversationSummary {
  id: string;
  title: string;
  message_count: number;
  created_at: string;
}

export interface DashboardStats {
  document_count: number;
  chunk_count: number;
  question_count: number;
  avg_response_time_ms: number;
  by_department: Record<string, number>;
  by_status: Record<string, number>;
  recent_activity: Array<{ type: string; label: string; status: string; created_at: string }>;
  embedding_model: string;
  embedding_backend: string;
  llm_provider: string;
  vector_store_backend: string;
}

export interface SearchHit {
  chunk_id: string;
  document_id: string;
  document_name: string;
  content: string;
  excerpt: string;
  page_number: number | null;
  section_title: string;
  department: string;
  confidentiality_level: string;
  score: number;
  retrieval_method: string;
}

export type Strategy = "semantic" | "hybrid" | "hybrid_rerank";

# Enterprise RAG — Plan de développement

Objectif : application RAG complète (ingestion PDF/DOCX/TXT → chunking → embeddings → ChromaDB/BM25/hybride+reranking → LLM Groq/Ollama → citations), FastAPI + PostgreSQL/SQLAlchemy/Alembic, frontend React/TypeScript/Tailwind, corpus fictif Atlas Technologies, évaluation, tests, Docker, CI, documentation.

## Phases
1. Initialisation + génération corpus (25 docs : 12 PDF, 8 DOCX, 5 TXT) — `scripts/generate_documents.py`
2. PostgreSQL/SQLite dev, modèles SQLAlchemy, Alembic, seed utilisateurs
3. Extraction (PyMuPDF/python-docx/TXT), nettoyage, chunking configurable, déduplication SHA-256, statuts
4. Embeddings (multilingual-e5-base, préfixes query:/passage:) + ChromaDB persistant cosine ; mode léger hashing pour machines sans GPU
5. Recherche sémantique
6. BM25 pur Python, RRF hybride, reranking Cross-Encoder (bge-reranker-v2-m3) avec fallback lexical
7. LangChain (prompts) + abstraction LLM Groq/Ollama, citations validées, refus si contexte insuffisant, historique + reformulation
8. API FastAPI complète, JWT, rôles/permissions appliqués à recherche/citations/téléchargement
9. Frontend React « Atlas Knowledge AI » : Login, Dashboard, Documents, Assistant, Search Explorer, Evaluation, Settings
10. Dataset évaluation ≥100 questions, script benchmark (Recall@k, Precision@5, MRR, nDCG@5, latences)
11. Docker/Compose, GitHub Actions, Pytest
12. Documentation (README EN + docs/01..16 FR) et validation finale

## Choix de robustesse
- Python local actuel : 3.14 ; Docker cible Python 3.11 pour les wheels lourds (torch/chromadb).
- Backend pleinement fonctionnel sans GPU ni clé API : embeddings/reranking/LLM lourds sont lazy-loadés et désactivables ; fallback explicite (mode léger) documenté, jamais présenté comme le modèle lourd.
- Base dev SQLite par défaut via `DATABASE_URL`, PostgreSQL en Docker.

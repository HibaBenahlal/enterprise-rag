# Enterprise RAG — Progression

- [x] Inspection du dossier (vide au départ)
- [x] PLAN.md créé
- [x] Phase 1 — Corpus documentaire (26 documents : 13 PDF / 8 DOCX / 5 TXT, 130 pages PDF)
- [x] Phase 2 — Base de données / modèles / migrations (10 tables, Alembic 001)
- [x] Phase 3 — Ingestion (extraction PyMuPDF/DOCX/TXT, nettoyage, chunking, SHA-256)
- [x] Phase 4 — Embeddings + ChromaDB (E5 cible prod ; hashing léger ; store memory repli)
- [x] Phase 5 — Recherche sémantique
- [x] Phase 6 — BM25 / Hybride RRF / Reranking (cross-encoder cible ; lexical léger)
- [x] Phase 7 — RAG / LLM / citations (Groq/Ollama/extractif explicite, validation, refus)
- [x] Phase 8 — API FastAPI / auth JWT / permissions par rôle
- [x] Phase 9 — Frontend React « Atlas Knowledge AI » (7 pages, build vérifié)
- [x] Phase 10 — Évaluation (100 questions, benchmark réel : hybride+rerank Recall@5 = 0,690 en mode léger)
- [x] Phase 11 — Docker / tests / CI (28 tests verts, Ruff vert, GitHub Actions)
- [x] Phase 12 — Documentation (README EN + docs/01..16 FR) + validation finale

## Journal de validation
- Tests : 28 passed (pytest, mode léger hors-ligne).
- Lint : `ruff check backend/app backend/tests scripts` → All checks passed.
- Frontend : `npm run build` OK (tsc + Vite) ; dev server + proxy API vérifiés en local.
- Corpus : 26 documents générés et indexés (267 chunks) dans la base SQLite de démo.
- Benchmark réel (mode léger) : results/benchmark.{json,csv} + evaluation_report.md.
- Smoke test HTTP réel : login, /health, /ready, dashboard (26 docs / 267 chunks), search, ask avec citation [1], refus propre sans sources, filtrage CONFIDENTIAL pour Employee.
- Docker : build vérifié (backend torch CPU-only 2,95 Go, frontend 74,7 Mo) ; `docker compose up` E2E vérifié — Postgres healthy, migrations Alembic OK, seed+indexation Chroma dans le conteneur, login/search/ask avec citations et refus OK, frontend nginx 200 + proxy API OK. Stack laissée en marche sur les ports 8000/5173.

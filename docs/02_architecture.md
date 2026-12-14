# 02 — Architecture

## Le concept en bref
Architecture modulaire en couches : API (routes) → services → ingestion/retrieval/rag → persistance (PostgreSQL + fichiers + vecteurs). Chaque couche a une responsabilité unique et testable.

## Le problème résolu
Sans séparation, la logique métier se retrouve dans `main.py`, impossible à tester ni à faire évoluer. Ici, `main.py` ne fait que brancher les routeurs.

## Rôle dans le projet
Permet de changer de modèle d'embeddings, de LLM ou de base vectorielle sans toucher aux routes HTTP.

## Fichiers concernés
- `backend/app/api/routes/*` : endpoints REST fins.
- `backend/app/services/` : logique métier (recherche, seed).
- `backend/app/ingestion/` : extraction, nettoyage, chunking, pipeline.
- `backend/app/retrieval/` : embeddings, vecteurs, BM25, RRF, reranker.
- `backend/app/rag/` : prompts, LLM, orchestration et validation des citations.
- `backend/app/models`, `schemas`, `repositories`, `core`, `database`.

## Fonctionnement
Flux `/ask` : route → `rag/service.answer_question` → `services/search_service.retrieve` (permissions incluses) → LLM → validation des citations → persistance conversation/messages/citations.

## Exemple concret
Pour changer de fournisseur LLM : `LLM_PROVIDER=ollama` dans `.env` — aucun code modifié dans les routes.

## Choix et alternatives
- Services plutôt que tout dans les routes : testabilité (les tests appellent `retrieve()` directement).
- Dépôt SQLAlchemy « léger » plutôt qu'un ORM mapper complet : suffisant pour ce périmètre, explicite et simple.

## Questions d'entretien
- **Comment changeriez-vous de base vectorielle ?** L'interface `get_vector_store()` (ChromaDB ou mémoire) isole l'implémentation.
- **Où sont appliquées les permissions ?** Côté backend, avant reranking et avant LLM (`search_service._accessible_chunks`), jamais seulement côté frontend.
- **Comment tester sans HTTP ?** Les services sont appelables avec une session SQLAlchemy en mémoire SQLite.

# 12 — API FastAPI

## Le concept en bref
FastAPI expose des endpoints REST typés (Pydantic v2), documentés automatiquement (Swagger `/docs`), avec codes HTTP appropriés et gestion d'erreurs centralisée.

## Le problème résolu
Sans contrat clair : réponses inconsistantes, erreurs HTML opaques, frontend qui devine les formats.

## Rôle dans le projet
Tout le frontend consomme cette API ; les permissions y sont appliquées côté serveur à chaque endpoint (documents, recherche, citations, téléchargements).

## Fichiers concernés
`backend/app/main.py` (lifespan, CORS, handler d'erreurs), `api/routes/{auth,documents,search,ask,conversations,dashboard,evaluation}.py`, `api/deps.py` (JWT, sérialiseurs), `schemas/schemas.py`.

## Endpoints principaux
- Auth : `POST /auth/login`, `GET /auth/me`
- Documents : upload/list/get/download/delete/reindex/chunks
- `POST /search` (sans LLM), `POST /ask` (réponse + sources + temps)
- Conversations CRUD, `GET /dashboard/stats`
- `POST /evaluation/run`, `GET /evaluation/results`
- `GET /health`, `GET /ready` (sonde base de données)

## Fonctionnement
Erreurs métier (`AppError` et filles) → JSON `{"detail": ...}` avec le bon statut (401/403/404/409/422/503). Lifespan moderne au démarrage ; tables créées en dev, migrations Alembic en production.

## Exemple concret
`POST /ask` renvoie `{answer, sources:[{citation_id, document_name, page, section, excerpt, chunk_id}], retrieval_method, response_time_ms, conversation_id, generation_mode}` — exactement ce qu'affiche le panneau Sources du frontend.

## Choix et alternatives
- FastAPI plutôt que Flask : validation Pydantic et OpenAPI natifs, async-ready.
- JWT bearer plutôt que sessions cookie : simple pour API + SPA, révocable par expiration courte en production.

## Questions d'entretien
- **409 vs 422 ?** 409 = doublon SHA-256 déjà présent ; 422 = format invalide / PDF scanné.
- **Où est vérifiée l'autorisation ?** `require_document_access` + matrices de rôles, sur chaque route sensible.
- **Tests ?** TestClient couvrant login, CRUD document, ask avec citations, refus (voir `backend/tests/test_api.py`).

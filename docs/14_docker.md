# 14 — Docker et DevOps

## Le concept en bref
Quatre services orchestrés : frontend (build Vite → nginx, proxy `/api`), backend (Python 3.11, uvicorn, migrations au démarrage), PostgreSQL, ChromaDB ; Ollama en profil optionnel.

## Le problème résolu
« Ça marche chez moi » : versions de Python, dépendances natives et ordre de démarrage rendent le projet non reproductible sans conteneurs.

## Rôle dans le projet
`docker compose up --build` donne l'application complète ; les volumes persistent la base, les vecteurs et le cache de modèles.

## Fichiers concernés
`docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile` + `nginx.conf`, `.dockerignore`, `.env.example`, `.github/workflows/ci.yml`.

## Fonctionnement
Healthchecks (Postgres `pg_isready`, backend `/health`, Chroma heartbeat), `depends_on: condition: service_healthy`, réseau interne, secrets uniquement par variables d'environnement (jamais committés). Démarrage démo documenté : générer le corpus, créer le dataset, seeder/indexer, benchmarker.

## Exemple concret
```powershell
docker compose up --build
docker compose exec backend python scripts/seed_database.py
docker compose exec backend python scripts/evaluate_rag.py
```

## Choix et alternatives
- Python 3.11 dans Docker (wheels torch/chromadb stables) alors que le poste Windows peut être en 3.14 : le mode léger local sert au développement rapide.
- Profil `ollama` désactivé par défaut : service lourd et optionnel.
- CI : lint Ruff + pytest (mode léger, sans clé API) + typecheck/build frontend sur chaque push.

## Questions d'entretien
- **Comment persistez-vous les données ?** Volumes nommés `pgdata`, `chromadata`, `modelcache`.
- **Pourquoi deux Chroma ?** Service distant fourni pour observation ; le backend utilise le client persistant embarqué (même format sur volume local) — à unifier en production via `chromadb.HttpClient`.
- **Build backend validé ?** Oui en local (`docker compose config` + build) — voir le rapport final pour le détail vérifié/non vérifié.

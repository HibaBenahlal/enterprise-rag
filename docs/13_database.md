# 13 — Base de données

## Le concept en bref
PostgreSQL (Docker) / SQLite (dev) via SQLAlchemy 2.0 : métadonnées documentaires et conversationnelles structurées et relationnelles, vecteurs délégués à ChromaDB.

## Le problème résolu
Il faut persister utilisateurs, documents, chunks, conversations, citations, jobs d'ingestion, feedback et runs d'évaluation — avec intégrité référentielle et requêtes analytiques (dashboard).

## Rôle dans le projet
Source de vérité des contenus et des métadonnées ; les vecteurs ne sont qu'un index dérivé (réhydratation systématique depuis SQL).

## Schéma (10 tables)
- `roles`, `users` (rôle FK, mot de passe haché PBKDF2)
- `documents` (sha256 unique par utilisateur, statut, département, confidentialité, version)
- `document_chunks` (contenu, page, section, index, métadonnées complètes)
- `conversations`, `messages`, `citations`, `feedback`
- `ingestion_jobs`, `evaluation_runs` (JSON de métriques)

## Fichiers concernés
`backend/app/models/models.py`, `database/{base,session}.py`, `alembic/` (migration initiale `001_initial`), `repositories/repositories.py`.

## Fonctionnement
Cascades `delete-orphan` documents→chunks/jobs et conversations→messages→citations ; index sur email, sha256, statuts, départements. Migrations Alembic rejouables (`alembic upgrade head` au démarrage du conteneur).

## Exemple concret
Supprimer un document supprime ses chunks SQL, purifie les vecteurs Chroma par `document_id` et retire le fichier — cohérence des trois stockages.

## Choix et alternatives
- SQLAlchemy plutôt qu'un accès SQL brut : modèles typés, migrations, transactionnel.
- SQLite en dev, PostgreSQL en Docker : même code, `DATABASE_URL` différent — la CI teste sur SQLite.

## Questions d'entretien
- **Migration ou create_all ?** Alembic en production ; `create_all` en secours dev uniquement.
- **Hachage des mots de passe ?** PBKDF2-HMAC-SHA256 (200 000 itérations), sel aléatoire par utilisateur.
- **Schéma de citation ?** Lien message→chunk avec extrait figé au moment de la réponse (traçabilité historique).

# 16 — Questions d'entretien (préparation)

## Vision d'ensemble
- **Le problème métier ?** Retrouver l'information interne dispersée, avec des réponses sourcées et respectant les droits d'accès.
- **Votre pipeline en une phrase ?** Ingestion structurée → chunking métadonné → double indexation (vectoriel + BM25) → recherche hybride rerankée et filtrée → génération grounded validée.

## RAG / IA
- **RAG vs fine-tuning ?** Le RAG met à jour les connaissances sans réentraînement et cite ses sources ; le fine-tuning fige les connaissances.
- **Pourquoi E5 multilingue ?** Corpus FR/EN ; préfixes `query:`/`passage:` obligatoires ; normalisation L2.
- **Bi-encoder vs cross-encoder ?** Vitesse/indexabilité vs précision interactionnelle — on combine les deux étages.
- **Comment luttez-vous contre les hallucinations ?** Contexte fermé, prompt strict, validation des citations, refus si insuffisant, permissions avant LLM.
- **Prompt injection ?** Les documents sont traités comme des données ; instructions du document ignorées par le prompt système.
- **Vos métriques ?** Recall@k/MRR/nDCG au niveau document sur 100 questions ; hybride+rerank 0,690 vs sémantique 0,612 en Recall@5 (mode léger).

## Backend / Data
- **Pourquoi FastAPI + Pydantic v2 ?** Typage des schémas, OpenAPI automatique, erreurs explicites (409 doublon, 422 format, 503 LLM).
- **Modélisation ?** 10 tables, FK/cascades, index sur sha256/statut/département ; SQL source de vérité, vecteurs dérivés.
- **Idempotence d'ingestion ?** SHA-256 anti-doublon + suppression préalable chunks/vecteurs par document avant réinsertion.
- **Auth ?** JWT HS256, mots de passe PBKDF2-SHA256 salés, matrice de rôles appliquée côté serveur partout.

## Système / qualité
- **Mode sans GPU ni clé API ?** Embeddings hashing + reranker lexical + génération extractive explicite : le système reste démontrable de bout en bout.
- **Tests ?** 28 tests pytest (extraction PDF/DOCX/TXT, chunking, BM25/RRF, permissions, citations, API complète, métriques) — tous verts en local.
- **Docker ?** Compose 4 services + profil Ollama, healthchecks, volumes persistants, migrations au démarrage.
- **Limites actuelles ?** Reranker lexical en mode léger (gain cross-encoder non mesuré ici), dataset synthétique, ingestion synchrone (à passer en jobs asynchrones en production).

## Démonstration orale (30 secondes)
« J'ai construit un assistant documentaire d'entreprise : on y dépose des PDF/DOCX/TXT, le système les découpe, les indexe en double recherche sémantique et lexicale, reranke, puis répond uniquement à partir des passages autorisés avec citations vérifiables. Je l'ai benchmarké sur 100 questions écrites indépendamment du moteur : l'hybride bat le sémantique seul, et les questions sans réponse sont détectées. Le tout tourne en Docker avec authentification JWT et permissions par rôle. »

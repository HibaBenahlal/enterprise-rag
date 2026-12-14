# 01 — Vue d'ensemble du projet

## Le concept en bref
Un RAG (Retrieval-Augmented Generation) combine une recherche documentaire et un LLM : on ne demande pas au modèle de « connaître » l'entreprise, on lui fournit les passages pertinents retrouvés dans les documents, et on lui impose de répondre uniquement à partir d'eux, avec citations.

## Le problème résolu
Dans une entreprise, l'information utile (congés, frais, achats, sécurité) est dispersée dans des dizaines de documents. Les employés perdent du temps, les réponses par e-mail sont incohérentes, et un LLM seul hallucinerait. Enterprise RAG apporte une source unique, sourcée et contrôlée par les droits d'accès.

## Rôle dans le projet
C'est le document de cadrage : périmètre, utilisateurs (Admin, Employee, HR/Finance Manager), corpus fictif Atlas Technologies (26 documents : 13 PDF, 8 DOCX, 5 TXT), et les 3 stratégies de recherche comparées objectivement.

## Fichiers concernés
`README.md`, `PLAN.md`, `PROGRESS.md`, `data/sample_documents/`, `scripts/corpus_data.py` (source structurée unique des faits du corpus).

## Fonctionnement
Upload → extraction → chunking → embeddings → index vectoriel + BM25 → recherche filtrée par rôle → génération grounded ou refus → citations persistées en base.

## Exemple concret
« Combien de jours de congé annuel ? » → le système retrouve la politique des congés, cite l'article exact, et refuse poliment si la réponse n'existe pas dans le corpus (ex. « recette du couscous »).

## Choix et alternatives
- RAG plutôt que fine-tuning : les documents changent souvent, le RAG se met à jour par réindexation.
- Corpus synthétique plutôt que réel : aucun document confidentiel n'est utilisé ; les faits sont fictifs mais cohérents (source structurée `FACTS`).

## Questions d'entretien
- **Pourquoi un RAG plutôt qu'un chatbot LLM direct ?** Pour ancrer les réponses dans des documents vérifiables, appliquer des permissions et éviter les hallucinations.
- **Comment savez-vous que le système fonctionne ?** Dataset de 100 questions avec vérité terrain indépendante du moteur, métriques Recall/MRR/nDCG — voir `docs/15_evaluation.md`.
- **Que se passe-t-il sans clé API ?** L'ingestion et la recherche restent fonctionnelles ; la génération bascule en mode extractif explicite (aucun LLM simulé).

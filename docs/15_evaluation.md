# 15 — Évaluation et benchmark

## Le concept en bref
On mesure la recherche contre une vérité terrain indépendante : 100 questions écrites depuis les faits sources du corpus (jamais générées par le moteur évalué), avec documents pertinents par question.

## Le problème résolu
Sans benchmark, on « ressent » la qualité ; avec, on compare les stratégies et on détecte les régressions.

## Rôle dans le projet
`scripts/evaluate_rag.py` compare sémantique / hybride / hybride+reranking et exporte `results/{benchmark.json,benchmark.csv,evaluation_report.md}`. La page Évaluation du frontend lance le même benchmark via l'API.

## Métriques (niveau DOCUMENT)
Recall@1/3/5, Précision@5, MRR, nDCG@5, latences moyenne/P50/P95 ; questions sans réponse évaluées séparément (taux de refus correct). Un chunk récupéré compte pour son document.

## Fichiers concernés
`data/evaluation/questions.json` (70 dev / 30 test final), `scripts/generate_evaluation_dataset.py`, `backend/app/evaluation/metrics.py`, `scripts/evaluate_rag.py`.

## Résultats réels mesurés (mode léger, cette machine)
| Stratégie | Recall@1 | Recall@5 | Précision@5 | MRR | nDCG@5 |
|---|---:|---:|---:|---:|---:|
| Sémantique | 0,261 | 0,612 | 0,167 | 0,486 | 0,477 |
| Hybride | 0,402 | 0,684 | 0,181 | 0,614 | 0,596 |
| Hybride+rerank | 0,388 | 0,690 | 0,181 | 0,612 | 0,591 |

Latences moyennes ≈ 17–21 ms. **Limites assumées** : embeddings hashing et reranker lexical en mode léger (le gain du cross-encoder réel reste à mesurer) ; dataset synthétique ; taux de refus des questions sans réponse faible en hybride (0,0 sur le garde-fou lexical — le LLM réel doit refuser via le prompt).

## Choix et alternatives
- Niveau document plutôt que passage : plus robuste aux frontières de chunks arbitraires ; le niveau passage peut être ajouté via `relevant_sections`.
- Pas de LLM-juge pour la génération dans le benchmark par défaut : non reproductible sans fournisseur ; la fidélité des réponses se mesure qualitativement sur les citations des tests.

## Questions d'entretien
- **Votre vérité terrain est-elle biaisée ?** Non : elle vient des faits `FACTS` du corpus, pas du moteur.
- **Pourquoi l'hybride gagne sur le sémantique ici ?** Les questions contiennent des références exactes (montants, articles) que BM25 capture.
- **Que manque-t-il pour la génération ?** Un benchmark de fidélité LLM (exactitude, pertinence des citations) dès qu'un fournisseur est configuré.

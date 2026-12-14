# Rapport d'évaluation RAG — Enterprise RAG

Métriques calculées au **niveau document** (un chunk récupéré compte pour son document),
sur le dataset `data/evaluation/questions.json`, hors LLM (recherche uniquement).
Les questions sans réponse sont évaluées séparément (`unanswerable_correct_refusal_rate`).

| Stratégie | Recall@1 | Recall@3 | Recall@5 | Précision@5 | MRR | nDCG@5 | Latence moy. (ms) | P50 (ms) | P95 (ms) | Refus correct (%) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| semantic | 0.261 | 0.508 | 0.612 | 0.167 | 0.486 | 0.477 | 16.7 | 15.6 | 26.7 | 0.200 |
| hybrid | 0.402 | 0.620 | 0.684 | 0.181 | 0.614 | 0.596 | 21.2 | 20.8 | 36.0 | 0.000 |
| hybrid_rerank | 0.388 | 0.614 | 0.690 | 0.181 | 0.612 | 0.591 | 21.2 | 21.9 | 29.2 | 0.000 |

Limites : dataset synthétique construit depuis les faits sources du corpus ;
évaluation de la recherche uniquement (la fidélité de génération LLM requiert un fournisseur configuré).
Rejouer : `python scripts/evaluate_rag.py`.

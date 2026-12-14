# 10 — Reranking (réordonnancement)

## Le concept en bref
Un cross-encoder évalue conjointement (question, passage) et produit un score de pertinence fine, là où le bi-encoder (embedding séparé) ne voit qu'une similarité approchée. On réordonne les 20 meilleurs candidats hybrides et on garde les 5 meilleurs.

## Le problème résolu
La première étape (rapide) sacrifie la précision ; le reranking coûte plus cher par paire mais retrouve l'ordre idéal parmi les candidats.

## Rôle dans le projet
Stratégie n°3 (défaut de `/ask`). Crucial : le filtrage par permissions est appliqué AVANT le reranker — un passage non autorisé ne peut ni être classé ni fuiter dans le contexte du LLM.

## Fichiers concernés
`backend/app/retrieval/reranker.py` (`CrossEncoderReranker` BAAI/bge-reranker-v2-m3, `LexicalReranker` de repli), `RERANKER_ENABLED/BACKEND/MODEL`.

## Fonctionnement
Prédiction par paires, tri décroissant, troncature à `FINAL_TOP_K`. Désactivable (`RERANKER_ENABLED=false`) pour les machines limitées ; le repli lexical actuel réordonne par recouvrement de tokens.

## Exemple concret
« Plafond hôtel » : l'hybride remonte 20 passages dont la politique de remboursement ; le cross-encoder place en tête celui qui donne « 650 MAD par nuit ».

## Choix et alternatives
- Cross-encoder plutôt que LLM-as-judge : rapide, local, déterministe ; le LLM-juge est lent et non reproductible.
- Limite honnête : en mode léger lexical, le Recall@5 du reranké (0,690) ne dépasse que marginalement l'hybride (0,684) — le gain du vrai cross-encoder se mesurera avec `RERANKER_BACKEND=cross_encoder`.

## Questions d'entretien
- **Bi-encoder vs cross-encoder ?** Indépendance (indexable, rapide) vs interaction complète (précis, coûteux).
- **Coût ?** ~20 paires par requête : quelques dizaines de ms en CPU pour bge-m3, acceptable.
- **Risque de fuite de données ?** Aucun document non autorisé n'entre dans les paires.

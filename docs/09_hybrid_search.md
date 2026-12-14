# 09 — Recherche hybride et RRF

## Le concept en bref
La Reciprocal Rank Fusion combine plusieurs classements sans exiger des scores comparables : chaque document reçoit Σ 1/(k + rang), k=60 par défaut. On fusionne le sémantique et BM25, dédupliqué.

## Le problème résolu
Fusionner un cosinus (0..1) et un score BM25 (0..+) par somme pondérée est fragile et demande un réglage par corpus ; le RRF ne dépend que des rangs.

## Rôle dans le projet
Stratégie n°2 du système et socle du reranking : candidats → RRF → top 20 → reranker → top 5. Chaque passage conserve sa méthode de récupération dans la réponse API.

## Fichiers concernés
`backend/app/retrieval/hybrid.py` (`reciprocal_rank_fusion`), `services/search_service.py` (`strategy="hybrid"`).

## Fonctionnement
Déduplication intra-liste, addition des contributions RRF, tri décroissant. Les permissions sont appliquées aux deux listes sources avant fusion.

## Exemple concret
Un passage rangé 1ᵉʳ en BM25 et 5ᵉ en sémantique obtient un score RRF supérieur à un passage 2ᵉ d'un seul système — les deux signaux comptent.

## Choix et alternatives
- RRF plutôt que somme normalisée : robuste, sans paramètres sensibles (k=60, standard de l'article original).
- Alternative : apprentissage d'un modèle de fusion (learning-to-rank) — meilleur mais exige des données annotées et un entraînement.

## Questions d'entretien
- **Pourquoi k=60 ?** Valeur de l'article RRF, amortit les rangs extrêmes.
- **Résultat mesuré ?** Mode léger : Recall@5 passe de 0,612 (sémantique) à 0,684 (hybride) sur 100 questions.
- **Et les doublons entre listes ?** Dédupliqués par chunk_id avant fusion.

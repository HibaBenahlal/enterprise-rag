# 07 — Recherche sémantique

## Le concept en bref
On vectorise la question (`query:`), on compare par cosinus à tous les passages autorisés, on retourne les plus proches sémantiquement.

## Le problème résolu
Trouver des passages par le sens quand les mots diffèrent : « repos annuel » doit retrouver « congé annuel ».

## Rôle dans le projet
Première des trois stratégies exposées dans l'Explorateur de recherche et le benchmark ; base de l'hybride.

## Fichiers concernés
`backend/app/services/search_service.py` (`semantic_ids`), `retrieval/embeddings.py`, `vectorstore.py`.

## Fonctionnement
Embedding de la requête → recherche vectorielle `top_k=20` restreinte aux chunks autorisés → réhydratation des métadonnées depuis la base. Si le store est vide (redémarrage sans persistance), repli : score direct sur les chunks autorisés.

## Exemple concret
Question : « budget repas en voyage » → la politique de remboursement (120 MAD) ressort même si la question ne reprend pas ses mots exacts.

## Choix et alternatives
- Cosinus sur vecteurs normalisés plutôt que produit scalaire brut : équivalent après normalisation.
- Limite : la sémantique seule manque les références exactes (nº d'article, montants, codes) — d'où BM25 et l'hybride.

## Questions d'entretien
- **Un score de 0,8 signifie-t-il 80 % de vérité ?** Non : c'est une similarité, pas une probabilité — l'UI le rappelle.
- **Comment gérez-vous les chunks non autorisés ?** Filtrage avant recherche sur l'ensemble autorisé.
- **Points faibles mesurés ?** En mode léger hashing, Recall@5 = 0,612 sur le benchmark (le mode E5 réel est attendu meilleur, cf. `docs/15`).

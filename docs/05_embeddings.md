# 05 — Embeddings

## Le concept en bref
Un embedding transforme un texte en vecteur dense : les textes au sens proche ont des vecteurs proches (cosinus élevé). Le modèle cible est `intfloat/multilingual-e5-base`, entraîné pour la recherche multilingue FR/EN.

## Le problème résolu
La recherche par mots-clés échoue sur les synonymes (« repos annuel » vs « congé ») et sur les questions en anglais interrogeant des documents français.

## Rôle dans le projet
Chaque passage est vectorisé à l'ingestion (préfixe `passage:`), chaque question à la recherche (préfixe `query:`), vecteurs normalisés, génération par batch.

## Fichiers concernés
`backend/app/retrieval/embeddings.py` (`SentenceTransformerEmbedder`, `HashEmbedder`, `get_embedder()` caché), config `EMBEDDING_BACKEND/MODEL/DIM/BATCH_SIZE`.

## Fonctionnement
Le modèle est chargé une seule fois (singleton paresseux en mémoire). En production : SentenceTransformers, normalisation L2, troncature sûre sous la limite E5 (512 tokens, préfixe inclus). En mode léger (`EMBEDDING_BACKEND=hashing`) : embedding déterministe par hachage de tokens+ngrammes — lexical, sans GPU ni torch.

## Exemple concret
« How many annual leave days? » retrouve la politique française des congés grâce à la sémantique multilingue du modèle E5 (en mode hashing, la correspondance reste lexicale — limite documentée).

## Choix et alternatives
- E5-base multilingue plutôt qu'un modèle anglais seul : le corpus est FR/EN.
- BGE/OpenAI embeddings possibles via l'interface, mais coût réseau et dépendance fournisseur ; E5 reste local et gratuit.
- **Changement de modèle = réindexation complète** : les espaces vectoriels ne sont pas comparables entre modèles.

## Questions d'entretien
- **Pourquoi les préfixes `query:`/`passage:` ?** E5 est entraîné ainsi ; sans préfixe, la qualité s'effondre.
- **Pourquoi normaliser ?** Pour que le produit scalaire égale le cosinus.
- **Que faire sur une machine sans GPU ?** Mode léger hashing + reranker lexical, résultats honnêtement dégradés (benchmark inclus).

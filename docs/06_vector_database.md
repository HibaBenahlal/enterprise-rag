# 06 — Base vectorielle (ChromaDB)

## Le concept en bref
Une base vectorielle stocke les embeddings avec leurs métadonnées et répond à des requêtes de plus proche voisin par cosinus, de façon persistante.

## Le problème résolu
Stocker des centaines de milliers de vecteurs en JSON maison ne passe pas à l'échelle ; il faut un index persistant, filtrable par métadonnées et fiable après redémarrage.

## Rôle dans le projet
ChromaDB (client persistant local, collection `enterprise_rag`, distance cosinus) est la cible production ; Persistance sur volume Docker. Une implémentation mémoire/JSON équivalente sert de repli léger (`VECTOR_STORE_BACKEND=memory|auto`).

## Fichiers concernés
`backend/app/retrieval/vectorstore.py` (`ChromaVectorStore`, `MemoryVectorStore`, `get_vector_store()`), `CHROMA_PERSIST_DIR`.

## Fonctionnement
Upsert par `chunk_id` (idempotent), métadata par chunk (document, département, confidentialité…), recherche filtrée par l'ensemble des chunk_ids autorisés pour l'utilisateur. La base SQL reste la source de vérité pour le contenu : les résultats vecteurs sont réhydratés depuis PostgreSQL/SQLite.

## Exemple concret
Après redémarrage du conteneur, les vecteurs Chroma persistent sur volume : la recherche repart sans réindexer. Après un changement de modèle d'embeddings, on supprime la collection et on réindexe.

## Choix et alternatives
- ChromaDB plutôt que pgvector : simple, local, sans extension PostgreSQL ; pgvector reste une excellente option si l'on veut unifier SQL+vecteurs.
- Client embarqué plutôt que service distant : le service `chromadb` du compose est fourni, mais le backend utilise le client persistant local — choix assumé et documenté.

## Questions d'entretien
- **Cosinus ou distance euclidienne ?** Cosinus : la norme ne porte pas d'information sémantique après normalisation.
- **Comment filtrez-vous par permissions ?** Ensemble de chunk_ids autorisés construit côté backend avant la requête vectorielle.
- **Persistance après redémarrage ?** Oui : tests d'ingestion/réindexation sans doublons + volume Docker dédié.

# 04 — Chunking (découpage)

## Le concept en bref
Découper chaque document en passages de taille comparable (~400 tokens, chevauchement 60) alignés sur la structure (sections → paragraphes → phrases), en conservant toutes les métadonnées.

## Le problème résolu
Un document entier ne tient pas dans le contexte utile d'un LLM et dilue la pertinence ; des chunks trop petits coupent les phrases et perdent le contexte.

## Rôle dans le projet
Chaque chunk devient une unité indexable et citable : `chunk_id`, `document_id`, page, section, département, confidentialité, version, index.

## Fichiers concernés
`backend/app/ingestion/chunker.py` (`chunk_sections`, `_pack`, `_split_long`), paramètres `CHUNK_SIZE_TOKENS` / `CHUNK_OVERLAP_TOKENS`.

## Fonctionnement
Conversion tokens → mots (facteur 0,75, conservateur pour FR/EN) ; empilement des paragraphes/phrases jusqu'à la limite, puis nouveau chunk avec reprise du dernier bout (overlap). Les très longs paragraphes sont découpés en fenêtres glissantes.

## Exemple concret
Un article de 900 mots donne 3 chunks d'environ 300 mots, chacun rattaché à « Article 4 », page 3 — la citation retrouvera exactement ce contexte.

## Choix et alternatives
- Récursif par structure plutôt que fenêtre aveugle : les titres restent cohérents, les tableaux ne sont pas coupés au milieu d'une phrase.
- 400/60 plutôt que 1000/0 : bon équilibre précision/contexte pour des politiques internes ; configurable par `.env`.

## Questions d'entretien
- **Pourquoi un overlap ?** Une phrase à cheval sur deux chunks reste complète dans au moins l'un d'eux.
- **Comment choisissez-vous la taille ?** Par la limite du modèle d'embeddings et par évaluation (ici 400 tokens ≈ limite raisonnable pour E5, tronqué aussi côté requêtes).
- **DOCX : vous inventez des pages ?** Non : `page_number=None`, on cite section + paragraphe.

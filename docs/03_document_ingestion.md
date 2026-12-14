# 03 — Ingestion documentaire

## Le concept en bref
Pipeline reproductible : upload → validation format/taille → hash SHA-256 anti-doublon → extraction → nettoyage → chunking → embeddings → indexation vectorielle + base → statuts `pending/processing/indexed/failed`.

## Le problème résolu
Sans pipeline rigoureux : doublons indexés deux fois, PDF scannés silencieux, métadonnées perdues, incohérence entre base SQL et vecteurs.

## Rôle dans le projet
C'est la porte d'entrée de toute connaissance : `POST /documents/upload` déclenche l'ingestion synchrone (échelle démo) et persiste un `IngestionJob`.

## Fichiers concernés
`backend/app/ingestion/extractors.py` (PyMuPDF, python-docx, TXT UTF-8), `cleaner.py`, `pipeline.py` ; route `api/routes/documents.py` ; scripts `seed_database.py` / `index_documents.py`.

## Fonctionnement
1. Extension et taille validées (10 Mo), hash SHA-256 calculé.
2. Doublon détecté dans le périmètre autorisé de l'utilisateur → HTTP 409.
3. Extraction structurée en sections (titres, pages PDF, jamais de pages inventées pour DOCX).
4. Nettoyage (pieds de page, espaces) en préservant les titres.
5. Chunks insérés en base, vecteurs upsertés, `status=indexed` — ou `failed` + message explicite (ex. PDF scanné : « OCR nécessaire »).
6. Réindexation idempotente : anciens chunks/vecteurs supprimés avant réinsertion.

## Exemple concret
Un PDF image sans texte lève `ScannedPdfError`, le document passe en `failed` avec le message « OCR nécessaire », et le reste du corpus n'est pas impacté.

## Choix et alternatives
- PyMuPDF plutôt que pdfplumber : rapide, extraction par page simple.
- Ingestion synchrone plutôt que file de jobs asynchrone : volontaire pour la démo ; en production, Celery/RQ avec le même pipeline.

## Questions d'entretien
- **Comment évitez-vous les doublons ?** SHA-256 + contrainte unique par utilisateur + suppression préalable en réindexation.
- **Que faites-vous des PDF scannés ?** Détection par seuil de caractères/page, message OCR explicite, statut `failed`.
- **Comment garantir la cohérence SQL ↔ vecteurs ?** Même `chunk_id` partout, suppression groupée par `document_id` avant réinsertion.

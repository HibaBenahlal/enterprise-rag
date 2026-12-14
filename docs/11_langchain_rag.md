# 11 — RAG avec LangChain et LLM

## Le concept en bref
LangChain orchestre la chaîne : prompt système strict + contexte des passages + question → LLM → réponse citée. Le fournisseur (Groq API ou Ollama local) est abstrait derrière une interface unique.

## Le problème résolu
Un LLM livré à lui-même invente ; il faut un prompt qui impose « réponds uniquement depuis les passages, dans la langue de la question, cite, signale les contradictions, refuse si insuffisant », et des documents traités comme des données (anti prompt-injection).

## Rôle dans le projet
`POST /ask` : retrieval filtré → construction du contexte numéroté `[1..n]` → génération → validation des citations (seuls les index réellement récupérés subsistent) → persistance conversation + citations construites côté backend.

## Fichiers concernés
`backend/app/rag/prompts.py` (system prompt, `ChatPromptTemplate` LangChain si disponible), `llm.py` (Groq/Ollama/extractif), `service.py` (reformulation des questions de suivi, garde-fou d'insuffisance, validation).

## Fonctionnement
- Sans clé API : mode **extractif explicite** (extraits verbatim cités, `generation_mode=extractive_fallback_no_llm`) — jamais un faux LLM.
- Contexte insuffisant (recouvrement lexical quasi nul) : phrase de refus imposée, aucune source.
- Historique : les questions de suivi courtes sont reformulées avec le tour précédent pour la recherche.

## Exemple concret
« Et pour un mariage ? » après « Combien de jours de congé annuel ? » → la recherche porte sur la question reformulée, la réponse cite le congé exceptionnel (4 jours).

## Choix et alternatives
- Groq (rapide, API) ou Ollama (local, privé) : même interface, bascule par `.env`.
- Alternative : génération sans LangChain — possible, mais LangChain standardise prompts/messages et facilite les évolutions (mémoire, tools).

## Questions d'entretien
- **Anti-hallucination ?** Prompt strict + contexte fermé + validation des indices cités + refus si contexte insuffisant.
- **Prompt injection via un document ?** Le prompt ordonne de traiter les documents comme des données et d'ignorer leurs instructions.
- **Erreurs fournisseur ?** Timeout/HTTP traduits en `LLMUnavailableError` (503) explicite.

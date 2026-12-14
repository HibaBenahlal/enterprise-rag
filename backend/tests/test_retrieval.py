"""BM25, RRF, semantic/hybrid/rerank search, permissions, citations, LLM errors."""
import pytest
from app.core.exceptions import LLMUnavailableError
from app.rag.llm import ExtractiveFallback, GroqLLM, OllamaLLM, get_llm
from app.rag.service import answer_question, validate_citations
from app.retrieval.bm25 import BM25Index
from app.retrieval.hybrid import reciprocal_rank_fusion
from app.services.search_service import retrieve

from tests.helpers import make_txt_document

CONGES = """# Congés annuels
Les salariés disposent de 22 jours de congé annuel. La demande est déposée quinze jours avant le départ dans AtlasTime.
# Congés exceptionnels
Le mariage ouvre droit à 4 jours de congé exceptionnel. Le décès du conjoint ouvre droit à 5 jours.
"""

FINANCE = """# Remboursement des frais
Les frais de repas en déplacement sont remboursés à hauteur de 120 MAD par jour sur facture.
L'hébergement est plafonné à 650 MAD par nuit.
"""


@pytest.fixture()
def seeded(db, tmp_path):
    doc_hr = make_txt_document(db, tmp_path, "conges.txt", CONGES, department="hr")
    doc_fin = make_txt_document(
        db, tmp_path, "finance.txt", FINANCE,
        department="finance", confidentiality="CONFIDENTIAL",
    )
    assert doc_hr.status == doc_fin.status == "indexed"
    return doc_hr, doc_fin


def test_bm25_ranks_relevant_first():
    idx = BM25Index()
    idx.build(["Le congé annuel est de 22 jours ouvrables par an.",
               "Les remboursements de repas exigent une facture.",
               "Le télétravail requiert une convention signée."])
    hits = idx.search("congé annuel jours", top_k=2)
    assert hits and hits[0][0] == 0


def test_rrf_fusion_and_dedup():
    fused = reciprocal_rank_fusion([["a", "b", "c"], ["b", "a", "d"]], k=60)
    ids = [cid for cid, _ in fused]
    assert ids[:2] == ["a", "b"] or ids[:2] == ["b", "a"]
    assert len(ids) == 4  # deduplicated union


def test_semantic_search(seeded, db):
    hits = retrieve(db, "Admin", "combien de jours de congé annuel ?", strategy="semantic", final_top_k=3)
    assert hits
    assert "22 jours" in hits[0]["content"]


def test_hybrid_and_rerank_strategies(seeded, db):
    for strategy in ("hybrid", "hybrid_rerank"):
        hits = retrieve(db, "Admin", "plafond hébergement nuit déplacement", strategy=strategy, final_top_k=3)
        assert hits, strategy
        assert "650 MAD" in " ".join(h["content"] for h in hits)


def test_permissions_block_confidential_finance_for_employee(seeded, db):
    hits = retrieve(db, "Employee", "remboursement repas 120 MAD facture", strategy="hybrid_rerank", final_top_k=5)
    assert all(h["department"] != "finance" for h in hits)
    admin_hits = retrieve(db, "Admin", "remboursement repas 120 MAD facture", strategy="hybrid_rerank", final_top_k=5)
    assert any(h["department"] == "finance" for h in admin_hits)


def test_permissions_hr_manager_cannot_see_finance_confidential(seeded, db):
    hits = retrieve(db, "HR Manager", "remboursement repas 120 MAD", strategy="hybrid", final_top_k=5)
    assert all(h["department"] != "finance" for h in hits)


def test_citation_validation():
    assert validate_citations("Réponse [1] et [9] fin", {1, 2}) == "Réponse [1] et  fin"


def test_ask_grounded_with_valid_sources(seeded, db):
    result = answer_question(db, "Admin", "Combien de jours de congé exceptionnel pour un mariage ?", strategy="hybrid_rerank")
    assert result["sources"], result
    # Regression guard: a grounded answer must NOT be the refusal sentence,
    # and must carry a valid citation marker pointing at a retrieved chunk.
    assert "pas trouvé suffisamment d'informations" not in result["answer"]
    assert "[1]" in result["answer"]
    assert "4 jours" in " ".join(s["excerpt"] for s in result["sources"])
    assert result["generation_mode"] in ("extractive_fallback_no_llm", "groq", "ollama")
    assert all(s["chunk_id"] for s in result["sources"])


def test_unanswerable_question_refused(seeded, db):
    result = answer_question(db, "Admin", "Quelle est la recette du couscous du restaurant ?", strategy="hybrid_rerank")
    assert result["generation_mode"] == "no_answer"
    assert "pas trouvé suffisamment d'informations" in result["answer"]


def test_llm_error_handling():
    with pytest.raises(LLMUnavailableError):
        GroqLLM("", "model")
    with pytest.raises(LLMUnavailableError):
        OllamaLLM("http://127.0.0.1:1", "llama3.1", timeout=1.0).complete([{"role": "user", "content": "x"}])
    # No provider configured -> explicit extractive fallback (not a simulated LLM answer)
    assert isinstance(get_llm(), ExtractiveFallback)

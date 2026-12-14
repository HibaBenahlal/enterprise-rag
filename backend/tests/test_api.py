"""FastAPI integration: auth, documents CRUD, search, ask, conversations, dashboard."""
import pytest

CONGES = """# Congés annuels
Les salariés disposent de 22 jours de congé annuel. La demande est déposée quinze jours avant le départ.
# Congés exceptionnels
Le mariage ouvre droit à 4 jours de congé exceptionnel rémunérés.
"""


@pytest.fixture()
def uploaded(client, admin_headers):
    data = {"file": ("politique_conges.txt", CONGES.encode("utf-8"), "text/plain")}
    r = client.post("/api/v1/documents/upload", files=data, headers=admin_headers,
                    data={"department": "hr", "confidentiality_level": "INTERNAL"})
    assert r.status_code == 201, r.text
    return r.json()


def test_health_and_ready(client):
    assert client.get("/health").status_code == 200
    assert client.get("/ready").status_code == 200


def test_login_me_and_bad_credentials(client):
    assert client.post("/api/v1/auth/login", json={"email": "admin@atlas.ma", "password": "wrong"}).status_code == 403
    r = client.post("/api/v1/auth/login", json={"email": "admin@atlas.ma", "password": "Admin123!"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200 and me.json()["role"] == "Admin"
    assert client.get("/api/v1/auth/me").status_code == 403


def test_document_lifecycle(client, uploaded, admin_headers, employee_headers):
    doc_id = uploaded["id"]
    assert uploaded["status"] == "indexed" and uploaded["chunk_count"] >= 1
    listing = client.get("/api/v1/documents", headers=employee_headers)
    assert any(d["id"] == doc_id for d in listing.json())
    chunks = client.get(f"/api/v1/documents/{doc_id}/chunks", headers=admin_headers)
    assert chunks.status_code == 200 and len(chunks.json()) == uploaded["chunk_count"]

    reindexed = client.post(f"/api/v1/documents/{doc_id}/reindex", headers=admin_headers)
    assert reindexed.status_code == 200 and reindexed.json()["chunk_count"] == uploaded["chunk_count"]

    dl = client.get(f"/api/v1/documents/{doc_id}/download", headers=admin_headers)
    assert dl.status_code == 200 and b"22 jours" in dl.content

    deleted = client.delete(f"/api/v1/documents/{doc_id}", headers=admin_headers)
    assert deleted.status_code == 200
    assert client.get(f"/api/v1/documents/{doc_id}", headers=admin_headers).status_code == 404


def test_search_endpoint_strategies(client, uploaded, admin_headers):
    for strategy in ("semantic", "hybrid", "hybrid_rerank"):
        r = client.post("/api/v1/search", headers=admin_headers,
                        json={"query": "jours de congé annuel", "strategy": strategy, "top_k": 3})
        assert r.status_code == 200, r.text
        assert r.json()["results"], strategy
        assert r.json()["response_time_ms"] >= 0


def test_ask_citations_and_conversation_history(client, uploaded, employee_headers):
    r = client.post("/api/v1/ask", headers=employee_headers,
                    json={"question": "Combien de jours de congé annuel ?"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["sources"], body
    assert body["sources"][0]["document_name"] == "politique_conges.txt"
    assert body["sources"][0]["chunk_id"]
    assert "22" in body["answer"] or "22" in body["sources"][0]["excerpt"]

    # Follow-up in the same conversation (history reformulation)
    r2 = client.post("/api/v1/ask", headers=employee_headers,
                     json={"question": "Et pour un mariage ?", "conversation_id": body["conversation_id"]})
    assert r2.status_code == 200, r2.text
    assert r2.json()["sources"], r2.json()

    conv = client.get(f"/api/v1/conversations/{body['conversation_id']}", headers=employee_headers)
    assert conv.status_code == 200
    roles = [m["role"] for m in conv.json()["messages"]]
    assert roles == ["user", "assistant", "user", "assistant"]
    assert conv.json()["messages"][1]["citations"]


def test_dashboard_stats_real_counts(client, uploaded, admin_headers):
    r = client.get("/api/v1/dashboard/stats", headers=admin_headers)
    assert r.status_code == 200
    stats = r.json()
    assert stats["document_count"] >= 1
    assert stats["chunk_count"] >= 1
    assert stats["by_department"].get("hr", 0) >= 1


def test_unanswerable_ask(client, uploaded, admin_headers):
    r = client.post("/api/v1/ask", headers=admin_headers,
                    json={"question": "Quelle est la capitale de l'Australie ?"})
    assert r.status_code == 200
    assert "pas trouvé suffisamment d'informations" in r.json()["answer"]
    assert r.json()["sources"] == []


def test_evaluation_endpoint(client, uploaded, admin_headers, tmp_path):
    import json as _json

    dataset = tmp_path / "q.json"
    dataset.write_text(_json.dumps([{
        "question_id": "q001",
        "question": "Combien de jours de congé annuel ?",
        "expected_answer": "22 jours",
        "relevant_document_ids": ["politique_conges.txt"],
        "relevant_sections": [],
        "supporting_excerpts": ["22 jours de congé annuel"],
        "question_type": "factual_simple",
        "answerable": True,
        "user_role": "Admin",
    }, {
        "question_id": "q002",
        "question": "Recette du couscous royal ?",
        "expected_answer": "",
        "relevant_document_ids": [],
        "relevant_sections": [],
        "supporting_excerpts": [],
        "question_type": "unanswerable",
        "answerable": False,
        "user_role": "Admin",
    }], ensure_ascii=False), encoding="utf-8")
    r = client.post("/api/v1/evaluation/run", headers=admin_headers,
                    json={"dataset_path": str(dataset), "strategies": ["hybrid_rerank"]})
    assert r.status_code == 200, r.text
    m = r.json()["metrics"]["hybrid_rerank"]
    assert m["level"] == "document" and m["n_answerable"] == 1
    results = client.get("/api/v1/evaluation/results", headers=admin_headers)
    assert results.status_code == 200 and len(results.json()) >= 1


def test_metrics_unit():
    from app.evaluation.metrics import evaluate_rankings, ndcg_at_k, recall_at_k

    assert recall_at_k(["d1", "d2"], {"d1"}, 1) == 1.0
    assert ndcg_at_k(["d2", "d1"], {"d1"}, 5) > 0
    out = evaluate_rankings([{
        "ranked_doc_ids": ["d1"], "relevant_doc_ids": ["d1"],
        "latency_ms": 10.0, "answerable": True, "correctly_refused": False,
    }])
    assert out["recall_at_1"] == 1.0 and out["mrr"] == 1.0

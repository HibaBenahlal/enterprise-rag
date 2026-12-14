"""Benchmark semantic / hybrid / hybrid+rerank over data/evaluation/questions.json.

Writes results/benchmark.json, results/benchmark.csv, results/evaluation_report.md
(+ a comparison chart, reproduced as a table in the report).
Metrics are DOCUMENT-level (see backend/app/evaluation/metrics.py docstring).
Never invents numbers: if the corpus is not indexed, the script says so and
exits with instructions instead of fabricating results.
"""
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
os.environ.setdefault("VECTOR_STORE_BACKEND", "memory")
os.environ.setdefault("EMBEDDING_BACKEND", "hashing")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{ROOT}/enterprise_rag.db")

from app.api.routes.evaluation import run_benchmark
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.models.models import Document

DATASET = ROOT / "data" / "evaluation" / "questions.json"
RESULTS = ROOT / "results"
STRATEGIES = ["semantic", "hybrid", "hybrid_rerank"]


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    n_docs = db.query(Document).filter(Document.status == "indexed").count()
    if n_docs == 0 or not DATASET.exists():
        print("Benchmark impossible : corpus non indexé ou dataset absent.")
        print("Exécutez d'abord :")
        print("  python scripts/generate_documents.py")
        print("  python scripts/generate_evaluation_dataset.py")
        print("  python scripts/seed_database.py")
        sys.exit(2)

    metrics = run_benchmark(db, str(DATASET), STRATEGIES)
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "benchmark.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")

    fields = ["strategy", "n_answerable", "recall_at_1", "recall_at_3", "recall_at_5",
              "precision_at_5", "mrr", "ndcg_at_5", "latency_ms_mean",
              "latency_ms_p50", "latency_ms_p95", "unanswerable_correct_refusal_rate"]
    with open(RESULTS / "benchmark.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(fields)
        for s in STRATEGIES:
            m = metrics[s]
            w.writerow([s] + [round(m[k], 4) if isinstance(m.get(k), float) else m.get(k) for k in fields[1:]])

    lines = [
        "# Rapport d'évaluation RAG — Enterprise RAG",
        "",
        "Métriques calculées au **niveau document** (un chunk récupéré compte pour son document),",
        "sur le dataset `data/evaluation/questions.json`, hors LLM (recherche uniquement).",
        "Les questions sans réponse sont évaluées séparément (`unanswerable_correct_refusal_rate`).",
        "",
        "| Stratégie | Recall@1 | Recall@3 | Recall@5 | Précision@5 | MRR | nDCG@5 | Latence moy. (ms) | P50 (ms) | P95 (ms) | Refus correct (%) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in STRATEGIES:
        m = metrics[s]
        refusal = m.get("unanswerable_correct_refusal_rate")
        lines.append(
            f"| {s} | {m['recall_at_1']:.3f} | {m['recall_at_3']:.3f} | {m['recall_at_5']:.3f} | "
            f"{m['precision_at_5']:.3f} | {m['mrr']:.3f} | {m['ndcg_at_5']:.3f} | "
            f"{m['latency_ms_mean']:.1f} | {m['latency_ms_p50']:.1f} | {m['latency_ms_p95']:.1f} | "
            f"{('%.3f' % refusal) if refusal is not None else 'n/a'} |"
        )
    lines += [
        "",
        "Limites : dataset synthétique construit depuis les faits sources du corpus ;",
        "évaluation de la recherche uniquement (la fidélité de génération LLM requiert un fournisseur configuré).",
        "Rejouer : `python scripts/evaluate_rag.py`.",
    ]
    (RESULTS / "evaluation_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # Simple ASCII comparison chart of Recall@5
    print("\nRecall@5 par stratégie :")
    for s in STRATEGIES:
        v = metrics[s]["recall_at_5"]
        print(f"  {s:<15} {'#' * int(v * 40):<40} {v:.3f}")
    print(f"\nRésultats écrits dans {RESULTS}/benchmark.json, benchmark.csv, evaluation_report.md")


if __name__ == "__main__":
    main()

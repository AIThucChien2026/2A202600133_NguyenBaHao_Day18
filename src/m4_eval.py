"""Module 4: RAGAS Evaluation — 4 metrics + failure analysis."""

import os, sys, json
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import TEST_SET_PATH, GEMINI_API_KEY, MODEL_LLM


@dataclass
class EvalResult:
    question: str
    answer: str
    contexts: list[str]
    ground_truth: str
    faithfulness: float
    answer_relevancy: float
    context_precision: float
    context_recall: float


def load_test_set(path: str = TEST_SET_PATH) -> list[dict]:
    """Load test set from JSON. (Đã implement sẵn)"""
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def evaluate_ragas(
    questions: list[str],
    answers: list[str],
    contexts: list[list[str]],
    ground_truths: list[str],
) -> dict:
    """Run RAGAS evaluation."""
    from ragas import evaluate
    from ragas.metrics import (
        faithfulness,
        answer_relevancy,
        context_precision,
        context_recall,
    )
    from datasets import Dataset

    dataset_dict = {
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths,
    }
    dataset = Dataset.from_dict(dataset_dict)

    # Configure RAGAS to use Gemini
    from langchain_google_genai import (
        ChatGoogleGenerativeAI,
        GoogleGenerativeAIEmbeddings,
    )

    llm = ChatGoogleGenerativeAI(
        model=MODEL_LLM, google_api_key=GEMINI_API_KEY, temperature=0, max_retries=10
    )
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/gemini-embedding-001", google_api_key=GEMINI_API_KEY
    )

    # Run evaluation
    metrics = [faithfulness, answer_relevancy, context_precision, context_recall]
    for m in metrics:
        m.llm = llm
        if hasattr(m, "embeddings"):
            m.embeddings = embeddings

    from ragas.run_config import RunConfig

    run_config = RunConfig(timeout=600, max_retries=20, max_wait=90, max_workers=1)

    result = evaluate(dataset, metrics=metrics, run_config=run_config)

    df = result.to_pandas()
    per_question = []
    for _, row in df.iterrows():
        # Handle both old and new RAGAS column names
        q = row.get("user_input", row.get("question", ""))
        a = row.get("response", row.get("answer", ""))
        c = row.get("retrieved_contexts", row.get("contexts", []))
        gt = row.get("reference", row.get("ground_truth", ""))
        
        per_question.append(
            EvalResult(
                question=q,
                answer=a,
                contexts=c,
                ground_truth=gt,
                faithfulness=float(row["faithfulness"]),
                answer_relevancy=float(row["answer_relevancy"]),
                context_precision=float(row["context_precision"]),
                context_recall=float(row["context_recall"]),
            )
        )

    return {
        "faithfulness": float(df["faithfulness"].mean()),
        "answer_relevancy": float(df["answer_relevancy"].mean()),
        "context_precision": float(df["context_precision"].mean()),
        "context_recall": float(df["context_recall"].mean()),
        "per_question": per_question,
    }


def failure_analysis(eval_results: list[EvalResult], bottom_n: int = 10) -> list[dict]:
    """Analyze bottom-N worst questions using Diagnostic Tree."""
    if not eval_results:
        return []

    analysis = []
    for res in eval_results:
        avg_score = (
            res.faithfulness
            + res.answer_relevancy
            + res.context_precision
            + res.context_recall
        ) / 4

        # Identify worst metric
        metrics = {
            "faithfulness": res.faithfulness,
            "answer_relevancy": res.answer_relevancy,
            "context_precision": res.context_precision,
            "context_recall": res.context_recall,
        }
        worst_metric = min(metrics, key=metrics.get)

        # Map to diagnosis
        diagnosis = "Unknown"
        suggested_fix = "N/A"

        if worst_metric == "faithfulness" and res.faithfulness < 0.85:
            diagnosis = "LLM hallucinating"
            suggested_fix = (
                "Tighten prompt, lower temperature, or provide better chunks"
            )
        elif worst_metric == "context_recall" and res.context_recall < 0.75:
            diagnosis = "Missing relevant chunks"
            suggested_fix = "Improve chunking strategy or add BM25 search"
        elif worst_metric == "context_precision" and res.context_precision < 0.75:
            diagnosis = "Too many irrelevant chunks"
            suggested_fix = "Add reranking or metadata filters"
        elif worst_metric == "answer_relevancy" and res.answer_relevancy < 0.80:
            diagnosis = "Answer doesn't match question"
            suggested_fix = "Improve prompt template or LLM model"

        analysis.append(
            {
                "question": res.question,
                "avg_score": avg_score,
                "worst_metric": worst_metric,
                "score": metrics[worst_metric],
                "diagnosis": diagnosis,
                "suggested_fix": suggested_fix,
            }
        )

    # Sort by avg_score ascending
    analysis.sort(key=lambda x: x["avg_score"])
    return analysis[:bottom_n]


def save_report(results: dict, failures: list[dict], path: str = "ragas_report.json"):
    """Save evaluation report to JSON. (Đã implement sẵn)"""
    report = {
        "aggregate": {k: v for k, v in results.items() if k != "per_question"},
        "num_questions": len(results.get("per_question", [])),
        "failures": failures,
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"Report saved to {path}")


if __name__ == "__main__":
    test_set = load_test_set()
    print(f"Loaded {len(test_set)} test questions")
    print("Run pipeline.py first to generate answers, then call evaluate_ragas().")

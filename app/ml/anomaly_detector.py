"""
Anomaly detection using statistical heuristics + Isolation Forest.
The LLM is NOT used here — results are deterministic and reproducible.
"""
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import LabelEncoder
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.transaction_repo import TransactionRepository
from app.schemas.llm import AnomalyResult
from app.core.logging import get_logger

logger = get_logger(__name__)

CONTAMINATION = 0.05  # expected fraction of anomalies


async def run_anomaly_detection(db: AsyncSession) -> list[AnomalyResult]:
    """
    1. Pull all expense transactions from DB.
    2. Featurize: amount, day_of_week, category (encoded).
    3. Fit Isolation Forest and return flagged anomalies with explanations.
    """
    repo = TransactionRepository(db)
    transactions = await repo.get_all_for_anomaly()

    if len(transactions) < 5:
        return []

    amounts = np.array([t.amount for t in transactions], dtype=float)
    day_of_week = np.array([t.transaction_date.weekday() for t in transactions], dtype=float)

    categories = [t.category or "Unknown" for t in transactions]
    le = LabelEncoder()
    cat_encoded = le.fit_transform(categories).astype(float)

    X = np.column_stack([amounts, day_of_week, cat_encoded])

    clf = IsolationForest(contamination=CONTAMINATION, random_state=42)
    clf.fit(X)
    scores = clf.score_samples(X)  # more negative = more anomalous
    predictions = clf.predict(X)  # -1 = anomaly, 1 = normal

    mean_amount = np.mean(amounts)
    std_amount = np.std(amounts)

    results: list[AnomalyResult] = []
    for i, tx in enumerate(transactions):
        is_anomaly = predictions[i] == -1
        score = float(scores[i])

        reason = _build_reason(tx.amount, mean_amount, std_amount, tx.category, is_anomaly)

        results.append(
            AnomalyResult(
                transaction_id=tx.id,
                amount=tx.amount,
                merchant=tx.merchant,
                category=tx.category,
                anomaly_score=round(score, 4),
                is_anomaly=is_anomaly,
                reason=reason,
            )
        )

    anomalies = [r for r in results if r.is_anomaly]
    logger.info("anomaly_detection_complete", total=len(results), flagged=len(anomalies))
    return anomalies


def _build_reason(
    amount: float,
    mean: float,
    std: float,
    category: str | None,
    is_anomaly: bool,
) -> str:
    if not is_anomaly:
        return "Normal transaction within expected range."

    reasons = []
    if std > 0:
        z = (amount - mean) / std
        if z > 2:
            reasons.append(f"Amount ${amount:.2f} is {z:.1f}σ above mean (${mean:.2f})")
        elif z < -2:
            reasons.append(f"Amount ${amount:.2f} is {abs(z):.1f}σ below mean")

    if not reasons:
        reasons.append(f"Unusual pattern detected for category '{category or 'Unknown'}'")

    return "; ".join(reasons)

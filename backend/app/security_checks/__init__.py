"""Security check engine.

Each check lives in its own module and returns typed results defined in
`app.schemas`. The orchestrator (services.scanner) combines them into a report.
"""

from app.security_checks.network import FetchResult, fetch
from app.security_checks.score_calculator import STATUS_POINTS, calculate_score, rating_for_score

__all__ = [
    "FetchResult",
    "fetch",
    "STATUS_POINTS",
    "calculate_score",
    "rating_for_score",
]

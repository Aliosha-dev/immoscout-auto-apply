import logging
from dataclasses import dataclass

from .config import Criteria
from .telegram_listener import Listing

logger = logging.getLogger(__name__)


@dataclass
class EvaluationResult:
    passed: bool
    reasons: list[str]


def evaluate_listing(listing: Listing, criteria: Criteria) -> EvaluationResult:
    """Evaluate a listing against configured criteria. Returns pass/fail with reasons."""
    reasons: list[str] = []

    if listing.price > criteria.max_price:
        reasons.append(
            f"Price too high: {listing.price:.0f}€ > {criteria.max_price:.0f}€"
        )

    if listing.size < criteria.min_size:
        reasons.append(
            f"Too small: {listing.size:.0f}m² < {criteria.min_size:.0f}m²"
        )

    if listing.rooms is not None and listing.rooms < criteria.min_rooms:
        reasons.append(
            f"Too few rooms: {listing.rooms} < {criteria.min_rooms}"
        )

    passed = len(reasons) == 0

    if passed:
        logger.info(
            "Listing PASSED: %s (%.0f€, %.0fm²)",
            listing.title[:50],
            listing.price,
            listing.size,
        )
    else:
        logger.info(
            "Listing REJECTED: %s — %s",
            listing.title[:50],
            "; ".join(reasons),
        )

    return EvaluationResult(passed=passed, reasons=reasons)

"""Analyst review-budget and deterministic review-window entities."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from soc_triage.domain._validation import require_aware_utc, require_text
from soc_triage.domain.errors import DomainValidationError


@dataclass(frozen=True, slots=True, kw_only=True)
class ReviewBudget:
    """Maximum analyst reviews allowed within a fixed-duration window."""

    max_reviews: int
    window_duration: timedelta
    name: str = "default"

    def __post_init__(self) -> None:
        if isinstance(self.max_reviews, bool) or not isinstance(self.max_reviews, int):
            raise DomainValidationError("max_reviews must be an integer")
        if self.max_reviews < 0:
            raise DomainValidationError("max_reviews must be non-negative")
        if not isinstance(self.window_duration, timedelta) or self.window_duration <= timedelta(0):
            raise DomainValidationError("window_duration must be positive")
        object.__setattr__(self, "name", require_text(self.name, "name"))

    def remaining(self, used_reviews: int) -> int:
        """Return remaining capacity while rejecting inconsistent usage."""
        if isinstance(used_reviews, bool) or not isinstance(used_reviews, int):
            raise DomainValidationError("used_reviews must be an integer")
        if not 0 <= used_reviews <= self.max_reviews:
            raise DomainValidationError("used_reviews must be within the configured budget")
        return self.max_reviews - used_reviews

    def window_for(
        self,
        timestamp: datetime,
        *,
        anchor: datetime = datetime(1970, 1, 1, tzinfo=UTC),
    ) -> ReviewWindow:
        """Return the deterministic half-open window containing a timestamp."""
        timestamp_utc = require_aware_utc(timestamp, "timestamp")
        anchor_utc = require_aware_utc(anchor, "anchor")
        elapsed = timestamp_utc - anchor_utc
        window_index = elapsed // self.window_duration
        start_at = anchor_utc + window_index * self.window_duration
        return ReviewWindow(start_at=start_at, budget=self)


@dataclass(frozen=True, slots=True, kw_only=True)
class ReviewWindow:
    """Concrete half-open interval governed by a review budget."""

    start_at: datetime
    budget: ReviewBudget

    def __post_init__(self) -> None:
        object.__setattr__(self, "start_at", require_aware_utc(self.start_at, "start_at"))
        if not isinstance(self.budget, ReviewBudget):
            raise DomainValidationError("budget must be a ReviewBudget")

    @property
    def end_at(self) -> datetime:
        return self.start_at + self.budget.window_duration

    @property
    def window_id(self) -> str:
        return f"{self.budget.name}:{self.start_at.isoformat()}:{self.end_at.isoformat()}"

    def contains(self, timestamp: datetime) -> bool:
        timestamp_utc = require_aware_utc(timestamp, "timestamp")
        return self.start_at <= timestamp_utc < self.end_at

"""Safety-oriented selective policy based on uncertainty and expected utility."""

from __future__ import annotations

from enum import StrEnum

import polars as pl

SELECTIVE_STATE_COLUMN = "__selective_state"


class SelectiveState(StrEnum):
    """Pre-budget disposition for a scored alert."""

    REVIEW_CANDIDATE = "review_candidate"
    ESCALATE_UNCERTAIN = "escalate_uncertain"
    ESCALATE_OOD = "escalate_ood"
    DEFER_CONFIDENT_LOW_UTILITY = "defer_confident_low_utility"


def apply_selective_policy(
    frame: pl.DataFrame,
    *,
    confidence_column: str,
    expected_utility_column: str,
) -> pl.DataFrame:
    """Retain positive-utility alerts, escalate ambiguity, and defer only safe candidates."""
    required = {confidence_column, expected_utility_column}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"selective-policy columns missing: {', '.join(missing)}")
    if frame.schema[confidence_column] != pl.Boolean:
        raise ValueError("confidence_column must be Boolean")
    if frame[confidence_column].null_count():
        raise ValueError("confidence_column must not contain null values")
    invalid_utility = frame.select(
        (
            pl.col(expected_utility_column).is_null()
            | pl.col(expected_utility_column).cast(pl.Float64).is_nan()
            | pl.col(expected_utility_column).cast(pl.Float64).is_infinite()
        ).sum()
    ).item()
    if int(invalid_utility) > 0:
        raise ValueError(f"{expected_utility_column} must contain finite non-null values")

    return frame.with_columns(
        pl.when(~pl.col(confidence_column))
        .then(pl.lit(SelectiveState.ESCALATE_UNCERTAIN.value))
        .when(pl.col(expected_utility_column) > 0.0)
        .then(pl.lit(SelectiveState.REVIEW_CANDIDATE.value))
        .otherwise(pl.lit(SelectiveState.DEFER_CONFIDENT_LOW_UTILITY.value))
        .alias(SELECTIVE_STATE_COLUMN)
    )


def apply_ood_override(
    frame: pl.DataFrame,
    *,
    ood_flag_column: str,
    original_state_column: str,
) -> pl.DataFrame:
    """Escalate OOD alerts while preserving the entropy-only state as audit evidence."""
    required = {ood_flag_column, original_state_column}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"OOD override columns missing: {', '.join(missing)}")
    if frame.schema[ood_flag_column] != pl.Boolean:
        raise ValueError("ood_flag_column must be Boolean")
    if frame[ood_flag_column].null_count():
        raise ValueError("ood_flag_column must not contain null values")
    return frame.with_columns(
        pl.when(pl.col(ood_flag_column))
        .then(pl.lit(SelectiveState.ESCALATE_OOD.value))
        .otherwise(pl.col(original_state_column))
        .alias(SELECTIVE_STATE_COLUMN)
    )

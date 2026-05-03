from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from math import sqrt
from typing import Iterable, Sequence


@dataclass(frozen=True)
class FeatureConfig:
    lags: tuple[int, ...] = (1, 7, 14, 28)
    rolling_windows: tuple[int, ...] = (7, 14, 28)
    include_trend: bool = True


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values)


def _std(values: Sequence[float]) -> float:
    # Population std; stable enough for feature scaling.
    mu = _mean(values)
    return sqrt(sum((v - mu) ** 2 for v in values) / len(values))


def feature_names(config: FeatureConfig = FeatureConfig()) -> list[str]:
    names: list[str] = [
        "dow",
        "month",
        "weekofyear",
    ]
    if config.include_trend:
        names.append("days_since_start")

    for lag in config.lags:
        names.append(f"lag_{lag}")

    for window in config.rolling_windows:
        names.append(f"roll_mean_{window}")
        names.append(f"roll_std_{window}")

    return names


def build_supervised_dataset(
    dates: Sequence[date],
    y: Sequence[float],
    *,
    config: FeatureConfig = FeatureConfig(),
) -> tuple[list[list[float]], list[float], list[date], list[str]]:
    """Build a supervised learning dataset from a daily time series.

    Assumptions:
    - `dates` and `y` are aligned and sorted ascending by date.
    - `y[i]` is the observed demand for `dates[i]`.

    Leakage safety:
    - All lag and rolling window features are computed from *prior* observations only
      (i.e., values strictly before the prediction date).

    Returns:
    - X: list of feature vectors
    - y_target: list of targets aligned to X
    - target_dates: dates for each row in X
    - names: feature names for the columns in X
    """
    if len(dates) != len(y):
        raise ValueError("dates and y must have same length")
    if not dates:
        return [], [], [], feature_names(config)

    max_lookback = 0
    if config.lags:
        max_lookback = max(max_lookback, max(config.lags))
    if config.rolling_windows:
        max_lookback = max(max_lookback, max(config.rolling_windows))

    names = feature_names(config)
    X: list[list[float]] = []
    y_target: list[float] = []
    target_dates: list[date] = []

    for i in range(len(dates)):
        if i < max_lookback:
            continue

        d = dates[i]
        row: list[float] = [
            float(d.weekday()),
            float(d.month),
            float(d.isocalendar().week),
        ]
        if config.include_trend:
            row.append(float(i))

        # Lags use prior values only.
        for lag in config.lags:
            row.append(float(y[i - lag]))

        # Rolling windows are shifted: window values are y[i-window:i]
        for window in config.rolling_windows:
            window_values = [float(v) for v in y[i - window : i]]
            row.append(_mean(window_values))
            row.append(_std(window_values))

        X.append(row)
        y_target.append(float(y[i]))
        target_dates.append(d)

    return X, y_target, target_dates, names


def build_supervised_from_records(
    records: Iterable[tuple[date, float]],
    *,
    config: FeatureConfig = FeatureConfig(),
) -> tuple[list[list[float]], list[float], list[date], list[str]]:
    """Convenience wrapper when you already have `(date, value)` tuples."""
    sorted_records = sorted(records, key=lambda r: r[0])
    dates = [d for d, _ in sorted_records]
    y = [v for _, v in sorted_records]
    return build_supervised_dataset(dates, y, config=config)

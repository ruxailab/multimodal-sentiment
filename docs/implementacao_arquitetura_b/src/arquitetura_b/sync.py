from __future__ import annotations

from collections.abc import Iterable
from typing import Any


def _timestamp(item: Any) -> float:
    if isinstance(item, dict):
        for key in ("timestamp", "start", "window_start"):
            if key in item and item[key] is not None:
                return float(item[key])
        raise KeyError("Item dict sem chave de timestamp/start/window_start")
    for attr in ("timestamp", "start", "window_start"):
        if hasattr(item, attr):
            value = getattr(item, attr)
            if value is not None:
                return float(value)
    raise AttributeError("Item sem atributo de timestamp")


def build_windows(duration: float, window_seconds: float) -> list[tuple[float, float]]:
    if window_seconds <= 0:
        raise ValueError("window_seconds deve ser > 0")
    if duration <= 0:
        return [(0.0, window_seconds)]
    windows: list[tuple[float, float]] = []
    start = 0.0
    while start < duration - 1e-9:
        end = min(start + window_seconds, duration)
        windows.append((round(start, 3), round(end, 3)))
        start += window_seconds
    return windows


def assign_to_windows(items: Iterable[Any], windows: list[tuple[float, float]]) -> list[list[Any]]:
    buckets: list[list[Any]] = [[] for _ in windows]
    for item in items:
        ts = _timestamp(item)
        for idx, (start, end) in enumerate(windows):
            # Janela [start, end), exceto última que inclui end.
            last = idx == len(windows) - 1
            if (start <= ts < end) or (last and start <= ts <= end):
                buckets[idx].append(item)
                break
    return buckets


def mean(values: Iterable[float | int | None]) -> float | None:
    nums = [float(v) for v in values if v is not None]
    if not nums:
        return None
    return sum(nums) / len(nums)

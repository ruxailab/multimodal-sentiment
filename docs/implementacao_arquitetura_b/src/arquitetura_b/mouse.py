from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .config import MouseConfig
from .models import MouseFeature
from .sync import build_windows


def _angle_deg(vx1: float, vy1: float, vx2: float, vy2: float) -> float | None:
    n1 = math.hypot(vx1, vy1)
    n2 = math.hypot(vx2, vy2)
    if n1 <= 1e-9 or n2 <= 1e-9:
        return None
    cos_a = max(-1.0, min(1.0, (vx1 * vx2 + vy1 * vy2) / (n1 * n2)))
    return math.degrees(math.acos(cos_a))


def _load_events(path: Path) -> tuple[float | None, list[dict[str, Any]]]:
    session_started_at: float | None = None
    events: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if row.get("source") == "meta":
                started = row.get("sessionStartedAt")
                if started is not None:
                    session_started_at = float(started)
                continue
            if "ts" not in row:
                continue
            events.append(row)
    return session_started_at, events


def _relative_seconds(ts_ms: float, t0_ms: float) -> float:
    return max(0.0, (float(ts_ms) - float(t0_ms)) / 1000.0)


def _is_move(event: dict[str, Any]) -> bool:
    if event.get("source") == "input" and event.get("action") == "move":
        return True
    if event.get("source") == "browser" and event.get("kind") == "mousemove":
        return True
    return False


def _is_click(event: dict[str, Any]) -> bool:
    if event.get("source") == "browser" and event.get("kind") == "click":
        return True
    if event.get("source") == "input" and event.get("action") == "down":
        return True
    return False


def _is_wheel(event: dict[str, Any]) -> bool:
    return event.get("source") == "input" and event.get("action") == "wheel"


def _xy(event: dict[str, Any]) -> tuple[float, float] | None:
    if "x" not in event or "y" not in event:
        return None
    try:
        return float(event["x"]), float(event["y"])
    except (TypeError, ValueError):
        return None


def extract_mouse_features(
    source: str | Path,
    config: MouseConfig | None = None,
    *,
    window_seconds: float | None = None,
    duration: float | None = None,
) -> list[MouseFeature]:
    """Extrai features de mouse tracking a partir de .ndjson (RUXAILAB browserTracking).

    Timestamps são normalizados em segundos relativos a `sessionStartedAt`.
    Agrega por janelas alinhadas à fusão (padrão 5 s).
    """
    cfg = config or MouseConfig()
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"Arquivo de mouse tracking não encontrado: {path}")

    win_s = window_seconds if window_seconds is not None else cfg.window_seconds
    if win_s is None or win_s <= 0:
        win_s = 5.0

    t0, events = _load_events(path)
    if not events:
        return []
    if t0 is None:
        t0 = float(events[0]["ts"])

    # Prefer input.move (mais denso) e browser.click; wheel para scroll.
    # Deduplica browser.mousemove vs input.move no mesmo instante aproximado
    # usando apenas input.move para cinemática quando disponível.
    normalized: list[dict[str, Any]] = []
    for ev in events:
        t = _relative_seconds(ev["ts"], t0)
        kind = None
        if _is_wheel(ev):
            kind = "wheel"
        elif ev.get("source") == "input" and ev.get("action") == "move":
            kind = "move"
        elif ev.get("source") == "browser" and ev.get("kind") == "click":
            kind = "click"
        elif ev.get("source") == "input" and ev.get("action") == "down":
            # Fallback se não houver browser.click correspondente.
            kind = "click_down"
        elif ev.get("source") == "browser" and ev.get("kind") == "mousemove":
            kind = "mousemove_browser"
        else:
            continue
        xy = _xy(ev)
        normalized.append({"t": t, "kind": kind, "x": None if xy is None else xy[0], "y": None if xy is None else xy[1], "raw": ev})

    if not normalized:
        return []

    # Se há input.move, ignora browser.mousemove na cinemática (menos ruído duplicado).
    has_input_move = any(e["kind"] == "move" for e in normalized)
    if has_input_move:
        normalized = [e for e in normalized if e["kind"] != "mousemove_browser"]
    else:
        for e in normalized:
            if e["kind"] == "mousemove_browser":
                e["kind"] = "move"

    # Clique: preferir browser.click; se só houver down, conta down.
    has_browser_click = any(e["kind"] == "click" for e in normalized)
    if has_browser_click:
        normalized = [e for e in normalized if e["kind"] != "click_down"]
    else:
        for e in normalized:
            if e["kind"] == "click_down":
                e["kind"] = "click"

    max_t = normalized[-1]["t"]
    # Cobertura só até o último evento de mouse. Se o vídeo for mais longo,
    # as janelas posteriores ficam sem modalidade mouse (available=False).
    _ = duration  # reservado para sync futuro; não estende além de max_t
    windows = build_windows(max_t if max_t > 0 else win_s, win_s)

    features: list[MouseFeature] = []
    for idx, (start, end) in enumerate(windows):
        last = idx == len(windows) - 1
        bucket = [
            e
            for e in normalized
            if (start <= e["t"] < end) or (last and start <= e["t"] <= end)
        ]
        features.append(_aggregate_window(bucket, start=start, end=end, cfg=cfg))
    return features


def _aggregate_window(
    events: list[dict[str, Any]],
    *,
    start: float,
    end: float,
    cfg: MouseConfig,
) -> MouseFeature:
    duration = max(1e-6, end - start)
    if not events:
        return MouseFeature(
            timestamp=start,
            window_end=end,
            pause_ratio=1.0,
            idle_ratio=1.0,
            activity_rate_hz=0.0,
            raw={"empty": True},
        )

    move_count = sum(1 for e in events if e["kind"] == "move")
    click_count = sum(1 for e in events if e["kind"] == "click")
    wheel_count = sum(1 for e in events if e["kind"] == "wheel")
    event_count = len(events)

    moves = [e for e in events if e["kind"] == "move" and e["x"] is not None and e["y"] is not None]
    path_length = 0.0
    speeds: list[float] = []
    accels: list[float] = []
    direction_changes = 0
    prev_vec: tuple[float, float] | None = None
    prev_speed: float | None = None
    move_intervals: list[float] = []

    for i in range(1, len(moves)):
        dt = moves[i]["t"] - moves[i - 1]["t"]
        if dt <= 0:
            continue
        dx = moves[i]["x"] - moves[i - 1]["x"]
        dy = moves[i]["y"] - moves[i - 1]["y"]
        dist = math.hypot(dx, dy)
        if dist < cfg.min_move_px:
            continue
        path_length += dist
        speed = dist / dt
        speeds.append(speed)
        move_intervals.append(dt)
        if prev_speed is not None and dt > 0:
            accels.append((speed - prev_speed) / dt)
        prev_speed = speed
        ang = _angle_deg(prev_vec[0], prev_vec[1], dx, dy) if prev_vec is not None else None
        if ang is not None and ang >= cfg.direction_change_degrees:
            direction_changes += 1
        prev_vec = (dx, dy)

    # Pausas: gaps entre qualquer evento na janela, incluindo bordas.
    times = [start] + [e["t"] for e in events] + [end]
    hesitation = 0
    contemplation = 0
    pause_time = 0.0
    for i in range(1, len(times)):
        gap = times[i] - times[i - 1]
        if gap >= cfg.idle_gap_seconds:
            pause_time += gap
        if cfg.hesitation_pause_min <= gap <= cfg.hesitation_pause_max:
            hesitation += 1
        elif cfg.contemplation_pause_min < gap <= cfg.contemplation_pause_max:
            contemplation += 1

    # Pausas antes de clique: gap desde o evento anterior até o clique.
    pauses_before_click = 0
    for i, e in enumerate(events):
        if e["kind"] != "click":
            continue
        prev_t = events[i - 1]["t"] if i > 0 else start
        if (e["t"] - prev_t) >= cfg.pause_before_click_seconds:
            pauses_before_click += 1

    idle_ratio = pause_time / duration
    mean_speed = (sum(speeds) / len(speeds)) if speeds else None
    mean_accel = (sum(accels) / len(accels)) if accels else None
    interval_std = None
    if len(move_intervals) >= 2:
        mu = sum(move_intervals) / len(move_intervals)
        interval_std = math.sqrt(sum((x - mu) ** 2 for x in move_intervals) / len(move_intervals))

    return MouseFeature(
        timestamp=start,
        window_end=end,
        move_count=move_count,
        click_count=click_count,
        wheel_count=wheel_count,
        event_count=event_count,
        path_length_px=path_length if moves else None,
        mean_speed_px_s=mean_speed,
        mean_accel_px_s2=mean_accel,
        direction_changes=direction_changes,
        pause_ratio=min(1.0, pause_time / duration),
        idle_ratio=min(1.0, idle_ratio),
        hesitation_pauses=hesitation,
        contemplation_pauses=contemplation,
        pauses_before_click=pauses_before_click,
        activity_rate_hz=event_count / duration,
        inter_move_interval_std=interval_std,
        raw={
            "n_moves_kinematic": len(moves),
            "window_seconds": duration,
        },
    )

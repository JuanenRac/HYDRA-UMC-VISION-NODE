# =============================================================================
# HYDRA-UMC-VISION-NODE - src/hydra_umc_vision_node/detections_board.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The detections of the last frame, ready to be read: `GET /detections` answers `{"detections": [{"label", "confidence", "age_ms"}]}`.

The consumers that only need to know WHAT is in front of the camera and HOW OLD that knowledge is (the safety zones, the visual servoing, a person that
walks into the cell) read this short answer instead of the whole `DetectionFrame` of the pipeline contract, which also carries the boxes and the identity of
the model. The board keeps the detections of the newest frame only, with the instant that frame was captured, and every read says how old each detection
is (`age_ms`, from the capture to the read). Detections older than `maxAgeMs` are not listed: a reader never sees the past as the present.

The route is OFF as shipped: with no `detectionsRoute` block in the `loopback` block of the simulation file (or with `enabled` false) `GET /detections` answers
404 like any route that does not exist.

The route never passes a lack of knowledge off as an empty cell: with no usable frame yet, or only a frame older than `maxAgeMs`, it answers 503 with
`state` "never" or "stale", and `200 {"detections": []}` means a fresh frame showed nothing. A frame stamped more than FUTURE_TOLERANCE_S ahead of this
clock is refused. Frames of a configured (simulated) source do not reach the board unless `acceptSimulated` is true, and every 200 answer names the source
and the evidence in the headers `X-Detections-Source` and `X-Detections-Evidence`. Written and tested in simulation with the detector of the loopback pipeline; no camera and no Hailo accelerator.
"""
from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

DEFAULT_MAX_AGE_MS = 2000
MAX_AGE_MS_LIMIT = 60_000
MAX_LISTED = 64
FUTURE_TOLERANCE_S = 1.0
KEYS = {"enabled", "maxAgeMs", "acceptSimulated"}


class DetectionsRouteError(ValueError):
    """The configuration of the detections route cannot be used."""


@dataclass(frozen=True)
class DetectionsRouteSettings:
    enabled: bool = False
    max_age_ms: int = DEFAULT_MAX_AGE_MS
    accept_simulated: bool = False

    def describe(self) -> dict[str, Any]:
        return {"enabled": self.enabled, "maxAgeMs": self.max_age_ms, "acceptSimulated": self.accept_simulated}


def parse_detections_route(config: object) -> DetectionsRouteSettings | None:
    """The optional `detectionsRoute` block. None when absent; `enabled` is false unless the block says true."""
    if config is None:
        return None
    if not isinstance(config, dict) or set(config) - KEYS:
        raise DetectionsRouteError(f"loopback.detectionsRoute is an object with the keys {sorted(KEYS)}")
    enabled = config.get("enabled", False)
    if not isinstance(enabled, bool):
        raise DetectionsRouteError("loopback.detectionsRoute.enabled must be true or false")
    age = config.get("maxAgeMs", DEFAULT_MAX_AGE_MS)
    if isinstance(age, bool) or not isinstance(age, int) or not 1 <= age <= MAX_AGE_MS_LIMIT:
        raise DetectionsRouteError(f"loopback.detectionsRoute.maxAgeMs must be an integer from 1 to {MAX_AGE_MS_LIMIT}")
    simulated = config.get("acceptSimulated", False)
    if not isinstance(simulated, bool):
        raise DetectionsRouteError("loopback.detectionsRoute.acceptSimulated must be true or false")
    return DetectionsRouteSettings(enabled, age, simulated)


class DetectionsBoard:
    """The detections of the newest frame. `record` is called by the pipeline for each frame it publishes, `read` by the route."""

    def __init__(self, max_age_ms: int = DEFAULT_MAX_AGE_MS, wall_clock: Callable[[], float] = time.time, accept_simulated: bool = False) -> None:
        self._max_age_ms = max_age_ms
        self._wall_clock = wall_clock
        self.accept_simulated = accept_simulated
        self._lock = threading.Lock()
        self._captured_at: float | None = None
        self._items: list[tuple[str, float]] = []
        self._source = ""
        self._simulated = True

    def record(self, detections: list[dict[str, Any]], captured_at: float, source: str = "", simulated: bool = False) -> None:
        """Keep the detections (`label`, `score` of the items of a `DetectionFrame`) of a frame captured at `captured_at` (epoch seconds), if it is newer.

        A frame stamped ahead of this clock cannot be dated: it is refused and what was kept is dropped, so that nothing stays on as if just taken."""
        items = [(str(item["label"]), float(item["score"])) for item in detections[:MAX_LISTED]]
        limit = self._wall_clock() + FUTURE_TOLERANCE_S
        with self._lock:
            if self._captured_at is not None and self._captured_at > limit:  # this clock was set back: the kept frame is from the future
                self._captured_at, self._items = None, []
            if not captured_at <= limit:
                self._captured_at, self._items = None, []
                return
            if self._captured_at is not None and captured_at < self._captured_at:
                return
            self._captured_at = captured_at
            self._items = items
            self._source = source
            self._simulated = simulated

    def read(self) -> tuple[str, dict[str, list[dict[str, Any]]], dict[str, str]]:
        """(state, body, headers). State is "ok" for a fresh frame, "stale" for one older than the limit and "never" when no usable frame is held."""
        with self._lock:
            captured_at, items, source, simulated = self._captured_at, list(self._items), self._source, self._simulated
        empty: dict[str, list[dict[str, Any]]] = {"detections": []}
        now = self._wall_clock()
        if captured_at is None or captured_at > now + FUTURE_TOLERANCE_S:
            return "never", empty, {}
        age_ms = max(0, int(round((now - captured_at) * 1000)))
        if age_ms > self._max_age_ms:
            return "stale", empty, {}
        ordered = sorted(items, key=lambda item: (-item[1], item[0]))
        body = {"detections": [{"label": label, "confidence": round(max(0.0, min(1.0, score)), 4), "age_ms": age_ms} for label, score in ordered]}
        headers = {"X-Detections-Evidence": "simulated" if simulated else "stream"}
        if re.fullmatch(r"[A-Za-z0-9_.:-]{1,64}", source):
            headers["X-Detections-Source"] = source
        return "ok", body, headers

    def snapshot(self) -> dict[str, list[dict[str, Any]]]:
        """The detections of the newest frame that are not older than the limit, strongest first, each with its age in milliseconds."""
        return self.read()[1]

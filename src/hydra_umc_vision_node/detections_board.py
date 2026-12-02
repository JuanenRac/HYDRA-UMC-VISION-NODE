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
404 like any route that does not exist. Written and tested in simulation with the detector of the loopback pipeline; no camera and no Hailo accelerator.
"""
from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

DEFAULT_MAX_AGE_MS = 2000
MAX_AGE_MS_LIMIT = 60_000
MAX_LISTED = 64
KEYS = {"enabled", "maxAgeMs"}


class DetectionsRouteError(ValueError):
    """The configuration of the detections route cannot be used."""


@dataclass(frozen=True)
class DetectionsRouteSettings:
    enabled: bool = False
    max_age_ms: int = DEFAULT_MAX_AGE_MS

    def describe(self) -> dict[str, Any]:
        return {"enabled": self.enabled, "maxAgeMs": self.max_age_ms}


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
    return DetectionsRouteSettings(enabled, age)


class DetectionsBoard:
    """The detections of the newest frame. `record` is called by the pipeline for each frame it publishes, `snapshot` by the route."""

    def __init__(self, max_age_ms: int = DEFAULT_MAX_AGE_MS, wall_clock: Callable[[], float] = time.time) -> None:
        self._max_age_ms = max_age_ms
        self._wall_clock = wall_clock
        self._lock = threading.Lock()
        self._captured_at: float | None = None
        self._items: list[tuple[str, float]] = []

    def record(self, detections: list[dict[str, Any]], captured_at: float) -> None:
        """Keep the detections (`label`, `score` of the items of a `DetectionFrame`) of a frame captured at `captured_at` (epoch seconds), if it is newer."""
        items = [(str(item["label"]), float(item["score"])) for item in detections[:MAX_LISTED]]
        with self._lock:
            if self._captured_at is not None and captured_at < self._captured_at:
                return
            self._captured_at = captured_at
            self._items = items

    def snapshot(self) -> dict[str, list[dict[str, Any]]]:
        """What the route answers: the detections of the newest frame that are not older than the limit, strongest first, each with its age in milliseconds."""
        with self._lock:
            captured_at, items = self._captured_at, list(self._items)
        if captured_at is None:
            return {"detections": []}
        age_ms = max(0, int(round((self._wall_clock() - captured_at) * 1000)))
        if age_ms > self._max_age_ms:
            return {"detections": []}
        ordered = sorted(items, key=lambda item: (-item[1], item[0]))
        return {"detections": [{"label": label, "confidence": round(max(0.0, min(1.0, score)), 4), "age_ms": age_ms} for label, score in ordered]}

# =============================================================================
# HYDRA-UMC-VISION-NODE - src/hydra_umc_vision_node/cell_people.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Where the people the camera sees are, in meters, in the frame of the safety zones: `GET /cell-people`, the `CellPositions` contract of the SDK.

The observer of HYDRA-UMC-SAFETY-ZONES reads it as its feed. The answer says what the camera sees (`observedAt`, `calibration_version`, `objects`) or why it
cannot see (`error`), never both, and the zones stay INHIBITED on an error.

**This is a simulation.** Every answer says `"evidence": "simulator"` and there is no setting that changes it: no real camera, no person detector and no
calibration of a real installation has been used. It is not a certified safety function and replaces no physical emergency stop, light curtain or scanner.

The model: one camera that looks straight down at a flat floor from a known height. The `calibration` block says where it is in the frame of the zones, how it is
turned, its intrinsics, and one or more *reference marks* on the floor that the detector must see where the calibration puts them. Without them an empty list
would mean nothing: a covered, dark or moved camera sees no people either.

It fails closed. No calibration, an expired one, no picture, an old or repeated picture, a reference mark that is not seen or is somewhere else, a detection
that may be a person but is not sure, a person cut by the edge of the picture, a full list of detections (some may be missing) or too many people: each of
these is an `error`, never an empty cell. After any of them, several good pictures in a row are needed before the cell counts as seen again, and a person stays
reported for a while after the last picture that showed them.

A box seen from above does not say how high its centre is, so a person is reported as an upright column: it covers every place where somebody up to
`personHeightM` tall who fills that box could be standing, plus `marginM`, as a stack of spheres from the floor to that height.
"""
from __future__ import annotations

import math
import re
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timezone
from typing import Any

from .contract import iso_utc
from hydra_umc_vision_node.finite import is_finite

EVIDENCE = "simulator"
FUTURE_TOLERANCE_S = 0.25
MAX_PEOPLE = 16
MAX_RADIUS_M = 10.0
MAX_RANGE_M = 500.0
MAX_WITNESSES = 8
EDGE_PX = 1.0
_NAME = re.compile(r"[A-Za-z0-9_.:-]{1,64}")
_KEYS = {"enabled", "maxAgeMs", "holdMs", "minGoodLooks", "personLabel", "minConfidence", "ignoreBelow", "personHeightM", "marginM", "watchArea", "calibration"}
_CALIBRATION_KEYS = {"version", "calibratedOn", "maxAgeDays", "camera", "position", "yawDeg", "witnesses"}
_CAMERA_KEYS = {"fx", "fy", "cx", "cy", "width", "height"}
_POSITION_KEYS = {"x", "y", "floorZ", "heightM"}
_WITNESS_KEYS = {"label", "x", "y", "toleranceM"}

Circle = tuple[float, float, float]  # x, y, radius, in meters in the frame of the zones


class CellPeopleError(ValueError):
    """The `cellPeople` configuration cannot be used."""


@dataclass(frozen=True)
class Witness:
    label: str
    x: float
    y: float
    tolerance_m: float


@dataclass(frozen=True)
class CellCalibration:
    version: str
    calibrated_on: date
    max_age_days: int
    fx: float
    fy: float
    cx: float
    cy: float
    width: int
    height: int
    x: float
    y: float
    floor_z: float
    height_m: float
    yaw_deg: float
    witnesses: tuple[Witness, ...]

    def to_cell(self, u: float, v: float) -> tuple[float, float]:
        """The point of the floor under the pixel (u, v) of the picture the calibration was made on."""
        right = (u - self.cx) * self.height_m / self.fx
        up = -(v - self.cy) * self.height_m / self.fy  # the rows of a picture grow downwards
        turn = math.radians(self.yaw_deg)
        return self.x + math.cos(turn) * right - math.sin(turn) * up, self.y + math.sin(turn) * right + math.cos(turn) * up

    def to_pixel(self, x: float, y: float, above_floor_m: float = 0.0) -> tuple[float, float]:
        """The pixel where a point of the cell appears."""
        turn = math.radians(self.yaw_deg)
        dx, dy = x - self.x, y - self.y
        right = math.cos(turn) * dx + math.sin(turn) * dy
        up = -math.sin(turn) * dx + math.cos(turn) * dy
        depth = self.height_m - above_floor_m
        return self.cx + right * self.fx / depth, self.cy - up * self.fy / depth

    def expired(self, today: date) -> bool:
        age = (today - self.calibrated_on).days
        return age < -1 or age > self.max_age_days  # a day ahead is the local date east of UTC


@dataclass(frozen=True)
class CellPeopleSettings:
    enabled: bool = False
    max_age_ms: int = 500
    hold_ms: int = 1000
    min_good_looks: int = 3
    person_label: str = "person"
    min_confidence: float = 0.8
    ignore_below: float = 0.1
    person_height_m: float = 2.0
    margin_m: float = 0.3
    watch_area: tuple[float, float, float, float] | None = None
    calibration: CellCalibration | None = None

    def describe(self) -> dict[str, Any]:
        return {"enabled": self.enabled, "evidence": EVIDENCE, "maxAgeMs": self.max_age_ms, "holdMs": self.hold_ms, "minGoodLooks": self.min_good_looks,
                "personLabel": self.person_label, "minConfidence": self.min_confidence, "ignoreBelow": self.ignore_below,
                "personHeightM": self.person_height_m, "marginM": self.margin_m, "calibration": self.calibration.version if self.calibration else None}


def _number(block: dict, key: str, low: float, high: float, label: str, default: float | None = None) -> float:
    value = block.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not is_finite(value) or not low <= value <= high:
        raise CellPeopleError(f"{label}.{key} must be a number from {low:g} to {high:g}")
    return float(value)


def _whole(block: dict, key: str, low: int, high: int, label: str, default: int | None = None) -> int:
    value = block.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise CellPeopleError(f"{label}.{key} must be an integer from {low} to {high}")
    return value


def _name(block: dict, key: str, label: str, default: str | None = None) -> str:
    value = block.get(key, default)
    if not isinstance(value, str) or not _NAME.fullmatch(value):
        raise CellPeopleError(f"{label}.{key} is 1 to 64 characters of letters, digits and _ . : -")
    return value


def _object(value: object, keys: set[str], label: str) -> dict:
    if not isinstance(value, dict) or set(value) - keys:
        raise CellPeopleError(f"{label} is an object with the keys {sorted(keys)}")
    return value


def _parse_calibration(config: object, person_label: str) -> CellCalibration:
    """Nothing of the geometry has a default: a figure nobody measured is not a calibration."""
    label = "cellPeople.calibration"
    block = _object(config, _CALIBRATION_KEYS, label)
    try:
        calibrated_on = datetime.strptime(str(block.get("calibratedOn")), "%Y-%m-%d").date()
    except ValueError:
        raise CellPeopleError(f"{label}.calibratedOn must be a date (YYYY-MM-DD)") from None
    camera = _object(block.get("camera"), _CAMERA_KEYS, f"{label}.camera")
    width = _whole(camera, "width", 16, 65535, f"{label}.camera")
    height = _whole(camera, "height", 16, 65535, f"{label}.camera")
    position = _object(block.get("position"), _POSITION_KEYS, f"{label}.position")
    raw = block.get("witnesses")
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_WITNESSES:
        raise CellPeopleError(f"{label}.witnesses is a list of 1 to {MAX_WITNESSES} reference marks: without one, a covered camera would read as an empty cell")
    witnesses = []
    for item in raw:
        mark = _object(item, _WITNESS_KEYS, f"{label}.witnesses[]")
        name = _name(mark, "label", f"{label}.witnesses[]")
        if name == person_label:
            raise CellPeopleError(f"{label}.witnesses[].label must not be the label of a person")
        witnesses.append(Witness(name, _number(mark, "x", -MAX_RANGE_M, MAX_RANGE_M, f"{label}.witnesses[]"),
                                 _number(mark, "y", -MAX_RANGE_M, MAX_RANGE_M, f"{label}.witnesses[]"),
                                 _number(mark, "toleranceM", 0.01, 0.5, f"{label}.witnesses[]")))
    return CellCalibration(
        version=_name(block, "version", label),
        calibrated_on=calibrated_on,
        max_age_days=_whole(block, "maxAgeDays", 1, 3650, label),
        fx=_number(camera, "fx", 1, 100000, f"{label}.camera"),
        fy=_number(camera, "fy", 1, 100000, f"{label}.camera"),
        cx=_number(camera, "cx", 0, width, f"{label}.camera"),
        cy=_number(camera, "cy", 0, height, f"{label}.camera"),
        width=width,
        height=height,
        x=_number(position, "x", -MAX_RANGE_M, MAX_RANGE_M, f"{label}.position"),
        y=_number(position, "y", -MAX_RANGE_M, MAX_RANGE_M, f"{label}.position"),
        floor_z=_number(position, "floorZ", -MAX_RANGE_M, MAX_RANGE_M, f"{label}.position"),
        height_m=_number(position, "heightM", 0.5, 50, f"{label}.position"),
        yaw_deg=_number(block, "yawDeg", -360, 360, label),
        witnesses=tuple(witnesses),
    )


def parse_cell_people(config: object) -> CellPeopleSettings | None:
    """The optional `cellPeople` block. None when absent; `enabled` is false unless the block says true. An enabled block needs `watchArea`; without
    `calibration` it is accepted and every answer is an error that says so."""
    if config is None:
        return None
    block = _object(config, _KEYS, "cellPeople")
    enabled = block.get("enabled", False)
    if not isinstance(enabled, bool):
        raise CellPeopleError("cellPeople.enabled must be true or false")
    person = _name(block, "personLabel", "cellPeople", "person")
    min_confidence = _number(block, "minConfidence", 0.5, 1, "cellPeople", 0.8)
    height = _number(block, "personHeightM", 1.0, 2.5, "cellPeople", 2.0)
    calibration = _parse_calibration(block["calibration"], person) if block.get("calibration") is not None else None
    area = None
    if block.get("watchArea") is not None:
        raw = _object(block["watchArea"], {"min", "max"}, "cellPeople.watchArea")
        corners = []
        for key in ("min", "max"):
            corner = _object(raw.get(key), {"x", "y"}, f"cellPeople.watchArea.{key}")
            corners += [_number(corner, axis, -MAX_RANGE_M, MAX_RANGE_M, f"cellPeople.watchArea.{key}") for axis in ("x", "y")]
        if not (corners[0] < corners[2] and corners[1] < corners[3]):
            raise CellPeopleError("cellPeople.watchArea.min must be below its max in x and y")
        area = (corners[0], corners[1], corners[2], corners[3])
    if enabled and area is None:
        raise CellPeopleError("cellPeople.watchArea is needed: the part of the floor, covering every zone, that the camera has to see whole")
    if calibration is not None:
        if calibration.height_m < height + 0.2:
            raise CellPeopleError("cellPeople.calibration.position.heightM must be at least 0.2 m above personHeightM")
        if area is not None:
            x0, y0, x1, y1 = area
            for x, y in ((x0, y0), (x0, y1), (x1, y0), (x1, y1)):
                u, v = calibration.to_pixel(x, y, height)  # at head height the camera sees the smallest part of the floor
                if not (0 <= u <= calibration.width and 0 <= v <= calibration.height):
                    raise CellPeopleError(f"cellPeople.watchArea is not all in view: the corner ({x:g}, {y:g}) at {height:g} m is outside the picture")
    return CellPeopleSettings(
        enabled=enabled,
        max_age_ms=_whole(block, "maxAgeMs", 50, 5000, "cellPeople", 500),
        hold_ms=_whole(block, "holdMs", 0, 10000, "cellPeople", 1000),
        min_good_looks=_whole(block, "minGoodLooks", 1, 100, "cellPeople", 3),
        person_label=person,
        min_confidence=min_confidence,
        ignore_below=_number(block, "ignoreBelow", 0, 0.5, "cellPeople", 0.1),
        person_height_m=height,
        margin_m=_number(block, "marginM", 0.2, 2, "cellPeople", 0.3),
        watch_area=area,
        calibration=calibration,
    )


# ------------------------------------------------------------------------------------------------------------- one picture


def look(detections: list[dict[str, Any]], width: int, height: int, settings: CellPeopleSettings, truncated: bool = False) -> tuple[str, list[Circle]]:
    """What one picture says: why it cannot be trusted (empty when it can) and where the people in it are. The people are kept even when it cannot."""
    calibration = settings.calibration
    if calibration is None:
        return "the camera has no calibration for the cell", []
    if width <= 0 or height <= 0 or abs(width * calibration.height - height * calibration.width) > 0.01 * height * calibration.width:
        return "the picture does not have the shape the calibration was made for", []
    sx, sy = calibration.width / width, calibration.height / height
    problem = "the list of detections is full: some may be missing" if truncated else ""
    people: list[Circle] = []
    marks: set[Witness] = set()
    for item in detections:
        try:
            label, score, box = item["label"], float(item["score"]), item["box"]
            x0, y0, x1, y1 = (float(box[key]) for key in ("x_min", "y_min", "x_max", "y_max"))
            if not (0 <= score <= 1 and 0 <= x0 <= x1 <= width and 0 <= y0 <= y1 <= height):
                raise ValueError
        except (KeyError, TypeError, ValueError, OverflowError):
            problem = problem or "the detector gave a detection that cannot be read"
            continue
        centre = ((x0 + x1) / 2 * sx, (y0 + y1) / 2 * sy)
        floor_x, floor_y = calibration.to_cell(*centre)
        if label == settings.person_label:
            if score < settings.ignore_below:
                continue
            if score < settings.min_confidence:
                problem = problem or f"something may be a person (confidence {score:.2f})"
            if x0 < EDGE_PX or y0 < EDGE_PX or x1 > width - EDGE_PX or y1 > height - EDGE_PX:
                problem = problem or "a person is cut by the edge of the picture"
            footprint = math.hypot((x1 - x0) / 2 * sx * calibration.height_m / calibration.fx, (y1 - y0) / 2 * sy * calibration.height_m / calibration.fy)
            # where the same box would be if its centre were at head height instead of on the floor: both places, and all between, are covered
            nearer = (calibration.height_m - settings.person_height_m) / calibration.height_m
            offset_x, offset_y = floor_x - calibration.x, floor_y - calibration.y
            radius = math.hypot(offset_x, offset_y) * (1 - nearer) / 2 + footprint + settings.margin_m
            people.append((calibration.x + offset_x * (1 + nearer) / 2, calibration.y + offset_y * (1 + nearer) / 2, radius))
        elif score >= settings.min_confidence:
            marks.update(mark for mark in calibration.witnesses
                         if mark.label == label and math.hypot(floor_x - mark.x, floor_y - mark.y) <= mark.tolerance_m)
    missing = sorted(mark.label for mark in calibration.witnesses if mark not in marks)
    if missing:
        problem = problem or f"the reference mark {missing[0]} is not where the calibration puts it (view covered, dark, or camera moved)"
    return problem, people


def merge(circles: list[Circle]) -> list[Circle]:
    """Circles that touch become the one circle that holds both: the result covers at least what the input covered."""
    result: list[Circle] = []
    for circle in circles:
        x, y, r = circle
        again = True
        while again:
            again = False
            for index, (ox, oy, other) in enumerate(result):
                distance = math.hypot(x - ox, y - oy)
                if distance > r + other:
                    continue
                if distance + r <= other:
                    x, y, r = ox, oy, other
                elif distance + other > r:
                    whole = (distance + r + other) / 2
                    share = (whole - r) / distance
                    x, y, r = x + (ox - x) * share, y + (oy - y) * share, whole
                del result[index]
                again = True
                break
        result.append((x, y, r))
    return result


def column(number: int, circle: Circle, floor_z: float, height_m: float) -> list[dict[str, Any]]:
    """The spheres that cover the upright cylinder of `circle` from the floor to `height_m`."""
    x, y, r = circle
    steps = max(1, math.ceil(height_m / r))
    gap = height_m / steps
    sphere = math.hypot(r, gap / 2)  # so that the spheres leave no hollow between two of them at the edge of the cylinder
    return [{"id": f"person-{number}-{index}", "position": {"x": round(x, 4), "y": round(y, 4), "z": round(floor_z + index * gap, 4)},
             "radiusM": round(math.ceil(sphere * 1000) / 1000, 3)} for index in range(steps + 1)]


# ------------------------------------------------------------------------------------------------------------------- board


class CellPeopleBoard:
    """The last pictures. `record` is called by the pipeline for each frame, `snapshot` by the route."""

    def __init__(self, settings: CellPeopleSettings, wall_clock: Callable[[], float] = time.time) -> None:
        self.settings = settings
        self._wall_clock = wall_clock
        self._lock = threading.Lock()
        self._newest: float | None = None
        self._problem = ""
        self._good = 0
        self._held: deque[tuple[float, list[Circle]]] = deque(maxlen=1024)

    def record(self, detections: list[dict[str, Any]], captured_at: float, width: int, height: int, truncated: bool = False) -> None:
        """A picture of `width` x `height` pixels captured at `captured_at` (epoch seconds). One that is not newer than the last is ignored,
        so a camera that repeats its last picture grows old."""
        if not is_finite(captured_at) or captured_at - self._wall_clock() > FUTURE_TOLERANCE_S:
            with self._lock:
                self._problem, self._good = "a picture is dated in the future", 0
            return
        problem, people = look(detections, width, height, self.settings, truncated)
        with self._lock:
            if self._newest is not None and captured_at <= self._newest:
                return
            gap = self._newest is None or (captured_at - self._newest) * 1000 > self.settings.max_age_ms
            self._newest, self._problem = captured_at, problem
            self._good = 0 if problem else 1 if gap else self._good + 1
            self._held.append((captured_at, people))
            while self._held and (captured_at - self._held[0][0]) * 1000 > self.settings.hold_ms:
                self._held.popleft()

    def snapshot(self) -> dict[str, Any]:
        """What the route answers (`CellPositions`)."""
        now = self._wall_clock()
        with self._lock:
            newest, problem, good = self._newest, self._problem, self._good
            circles = [circle for _, people in self._held for circle in people]
        calibration = self.settings.calibration

        def blind(reason: str) -> dict[str, Any]:
            return {"schema_version": "1.0", "evidence": EVIDENCE, "error": reason[:200]}

        if calibration is None:
            return blind("the camera has no calibration for the cell")
        if calibration.expired(datetime.fromtimestamp(now, tz=timezone.utc).date()):
            return blind(f"the calibration {calibration.version} has expired or is dated in the future")
        if problem:
            return blind(problem)
        if newest is None:
            return blind("no picture has been received from the camera")
        age_ms = (now - newest) * 1000
        if age_ms > self.settings.max_age_ms:
            return blind(f"the last picture of the camera is {age_ms / 1000:.1f}s old")
        if age_ms < -FUTURE_TOLERANCE_S * 1000:
            return blind("the last picture is dated in the future")
        if good < self.settings.min_good_looks:
            return blind(f"waiting for {self.settings.min_good_looks} good pictures in a row ({good} so far)")
        people = merge(circles)
        if len(people) > MAX_PEOPLE or any(r > MAX_RADIUS_M - 1 for _, _, r in people):
            return blind("too many people, or too close together, to place them")
        objects = [sphere for number, circle in enumerate(people, 1) for sphere in column(number, circle, calibration.floor_z, self.settings.person_height_m)]
        return {"schema_version": "1.0", "evidence": EVIDENCE, "observedAt": iso_utc(newest), "calibration_version": calibration.version, "objects": objects}

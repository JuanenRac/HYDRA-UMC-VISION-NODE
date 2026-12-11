# =============================================================================
# HYDRA-UMC-VISION-NODE - tests/test_cell_people.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The positions of people for the safety zones, with a simulated detector: it says the cell is seen only when it is, and otherwise says why not."""
from __future__ import annotations

import importlib.util
import json
import math
import random
import sys
import threading
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytest

from hydra_umc_vision_node import cell_people
from hydra_umc_vision_node.api import VisionNodeServer
from hydra_umc_vision_node.cell_people import CellPeopleBoard, CellPeopleError, column, look, merge, parse_cell_people
from hydra_umc_vision_node.loopback import LoopbackError, parse_loopback_config, run_loopback
from hydra_umc_vision_node.sources import Frame
from hydra_umc_vision_node.vision_sim import parse_vision_config

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location("cell_people_sim", ROOT / "tools" / "cell_people_sim.py")
assert _SPEC is not None and _SPEC.loader is not None
sim = importlib.util.module_from_spec(_SPEC)
sys.modules["cell_people_sim"] = sim
_SPEC.loader.exec_module(sim)

NOW = datetime.now(timezone.utc).timestamp()


class Clock:
    def __init__(self) -> None:
        self.now = NOW

    def __call__(self) -> float:
        return self.now


def board(**kwargs: Any) -> tuple[CellPeopleBoard, Clock]:
    clock = Clock()
    return CellPeopleBoard(sim.settings(**kwargs), wall_clock=clock), clock


def show(target: CellPeopleBoard, clock: Clock, detections: list, times: int = 3, **kwargs: Any) -> dict:
    for _ in range(times):
        clock.now += 0.1
        target.record(detections, clock.now, 640, 480, **kwargs)
    return target.snapshot()


def test_a_clear_view_gives_an_empty_cell_only_after_several_good_pictures() -> None:
    target, clock = board()
    assert "no picture" in target.snapshot()["error"]
    assert "waiting for 3" in show(target, clock, [sim.mark()], times=2)["error"]
    answer = show(target, clock, [sim.mark()], times=1)
    assert answer["objects"] == [] and answer["evidence"] == "simulator" and answer["calibration_version"] == "sim-cal-1"
    assert "error" not in answer


@pytest.mark.parametrize("detections, reason", [
    (lambda: [], "reference mark"),
    (lambda: [sim.mark(shift_px=60)], "reference mark"),
    (lambda: [{**sim.mark(), "score": 0.4}], "reference mark"),
    (lambda: [sim.mark(), sim.person_at(2.2, 1.0, score=0.5)], "may be a person"),
    (lambda: [sim.mark(), sim.seen("person", 630, 240, 20)], "edge"),
    (lambda: [sim.mark(), {"label": "person"}], "cannot be read"),
    (lambda: [sim.mark(), {**sim.person_at(1, 1), "score": float("nan")}], "cannot be read"),
], ids=["covered", "moved", "faint-mark", "doubtful", "edge", "garbled", "nan"])
def test_a_picture_that_cannot_be_trusted_is_an_error_never_an_empty_cell(detections, reason) -> None:
    target, clock = board()
    assert show(target, clock, [sim.mark()])["objects"] == []
    answer = show(target, clock, detections(), times=1)
    assert reason in answer["error"] and "objects" not in answer and "observedAt" not in answer
    assert "waiting" in show(target, clock, [sim.mark()], times=1)["error"]  # one good picture does not undo it


def test_a_full_list_of_detections_may_have_lost_somebody() -> None:
    target, clock = board()
    assert "full" in show(target, clock, [sim.mark()], truncated=True)["error"]


def test_a_camera_that_stops_or_repeats_its_picture_grows_old() -> None:
    target, clock = board()
    show(target, clock, [sim.mark()])
    captured = clock.now
    for _ in range(10):
        clock.now += 0.1
        target.record([sim.mark()], captured, 640, 480)  # the same picture again
    assert "old" in target.snapshot()["error"]
    assert "waiting" in show(target, clock, [sim.mark()], times=1)["error"]  # after the gap it starts again


def test_a_picture_from_the_future_and_a_picture_of_another_shape_are_refused() -> None:
    target, clock = board()
    show(target, clock, [sim.mark()])
    target.record([sim.mark()], clock.now + 5, 640, 480)
    assert "future" in target.snapshot()["error"]
    clock.now += 0.1
    target.record([sim.mark()], clock.now, 640, 640)
    assert "shape" in target.snapshot()["error"]


@pytest.mark.parametrize("kwargs, reason", [({"calibrated": False}, "no calibration"), ({"calibrated_days_ago": 31}, "expired"), ({"calibrated_days_ago": -5}, "future")])
def test_without_a_calibration_in_date_nothing_is_seen(kwargs, reason) -> None:
    target, clock = board(**kwargs)
    assert reason in show(target, clock, [sim.mark()])["error"]


def test_a_person_stays_reported_for_a_while_after_the_last_picture_that_showed_them() -> None:
    target, clock = board()
    assert show(target, clock, [sim.mark(), sim.person_at(0.4, 1.0)])["objects"]
    assert show(target, clock, [sim.mark()], times=5)["objects"]
    assert show(target, clock, [sim.mark()], times=12)["objects"] == []


def _covered(spheres: list[dict], x: float, y: float, z: float) -> bool:
    return any(math.dist((x, y, z), (s["position"]["x"], s["position"]["y"], s["position"]["z"])) <= s["radiusM"] + 1e-3 for s in spheres)


def test_the_column_covers_the_person_wherever_the_centre_of_the_box_is_in_height() -> None:
    """Seeded: for a box anywhere in the picture and a centre at any height up to the height of a person, the place is inside the spheres."""
    settings = sim.settings()
    calibration = settings.calibration
    assert calibration is not None
    random.seed(35)
    for _ in range(200):
        u, v = random.uniform(30, 610), random.uniform(30, 450)
        problem, people = look([sim.mark(), sim.seen("person", u, v, 20)], 640, 480, settings)
        assert not problem
        spheres = column(1, people[0], calibration.floor_z, settings.person_height_m)
        floor_x, floor_y = calibration.to_cell(u, v)
        height = random.uniform(0, settings.person_height_m)
        nearer = (calibration.height_m - height) / calibration.height_m
        x, y = calibration.x + (floor_x - calibration.x) * nearer, calibration.y + (floor_y - calibration.y) * nearer
        angle, reach = random.uniform(0, 2 * math.pi), random.uniform(0, settings.margin_m)
        assert _covered(spheres, x + reach * math.cos(angle), y + reach * math.sin(angle), random.uniform(0, settings.person_height_m))


def test_merged_circles_cover_everything_the_circles_covered() -> None:
    random.seed(35)
    for _ in range(100):
        circles = [(random.uniform(0, 3), random.uniform(0, 3), random.uniform(0.2, 0.8)) for _ in range(6)]
        merged = merge(circles)
        for x, y, r in circles:
            assert any(math.hypot(x - mx, y - my) + r <= mr + 1e-9 for mx, my, mr in merged)


def test_too_many_people_to_place_is_an_error(monkeypatch) -> None:
    monkeypatch.setattr(cell_people, "MAX_PEOPLE", 1)
    target, clock = board()
    apart = [sim.seen("person", 60, 60, 5), sim.seen("person", 580, 420, 5)]
    assert "too many" in show(target, clock, [sim.mark(), *apart])["error"]


def test_the_calibration_turns_pixels_into_meters_both_ways() -> None:
    calibration = sim.settings().calibration
    assert calibration is not None
    assert calibration.to_cell(320, 240) == pytest.approx((1.0, 1.0))
    assert calibration.to_cell(620, 240) == pytest.approx((4.5, 1.0))  # right of the picture is +x without a turn
    assert calibration.to_cell(320, 540) == pytest.approx((1.0, -2.5))  # down in the picture is -y
    for point in ((0.0, 0.0), (2.0, 0.5), (1.3, 1.9)):
        assert calibration.to_cell(*calibration.to_pixel(*point)) == pytest.approx(point)


def _broken(path: str, value: Any) -> dict:
    config = sim.cell_config()
    target: Any = config
    *parents, last = path.split(".")
    for key in parents:
        target = target[int(key)] if key.isdigit() else target[key]
    if value is None:
        del target[last]
    else:
        target[last] = value
    return config


@pytest.mark.parametrize("config", [
    "yes",
    {"enabled": "yes"},
    {"unknown": 1},
    {"enabled": True},
    _broken("watchArea", {"min": {"x": 0, "y": 0}, "max": {"x": 9, "y": 2}}),
    _broken("watchArea", {"min": {"x": 2, "y": 0}, "max": {"x": 0, "y": 2}}),
    _broken("minConfidence", 0.1),
    _broken("marginM", 0),
    _broken("maxAgeMs", 60000),
    _broken("calibration.witnesses", []),
    _broken("calibration.witnesses.0.label", "person"),
    _broken("calibration.witnesses.0.toleranceM", 3),
    _broken("calibration.position.heightM", 2.1),
    _broken("calibration.camera.fx", None),
    _broken("calibration.yawDeg", None),
    _broken("calibration.calibratedOn", "last week"),
])
def test_a_configuration_that_cannot_be_trusted_is_refused(config) -> None:
    with pytest.raises(CellPeopleError):
        parse_cell_people(config)


def test_it_is_off_as_shipped() -> None:
    assert parse_cell_people(None) is None
    assert parse_cell_people({}).enabled is False  # type: ignore[union-attr]
    example = json.loads((ROOT / "docs" / "examples" / "cell-people-sim.example.json").read_text(encoding="utf-8"))
    parsed = parse_loopback_config(example["loopback"])
    assert parsed is not None and parsed.enabled is False and parsed.cell_people_on is False
    with pytest.raises(LoopbackError):
        parse_loopback_config({"cellPeople": {"enabled": True}})


def _get(url: str) -> tuple[int, dict]:
    try:
        with urllib.request.urlopen(url, timeout=10) as answer:
            return answer.status, json.loads(answer.read())
    except urllib.error.HTTPError as error:
        return error.code, {}


@pytest.mark.parametrize("enabled", [False, True])
def test_the_route_exists_only_when_it_is_switched_on(tmp_path, enabled) -> None:
    vision = parse_vision_config({"loopback": {"cellPeople": {**sim.cell_config(), "enabled": enabled}}}, tmp_path)
    server = VisionNodeServer(("127.0.0.1", 0), tmp_path, vision=vision)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        status, answer = _get(f"http://127.0.0.1:{server.server_address[1]}/cell-people")
        assert status == (200 if enabled else 404)
        if enabled:
            assert answer["evidence"] == "simulator" and "no picture" in answer["error"]
    finally:
        server.shutdown()
        server.server_close()


def test_the_pipeline_feeds_the_board_and_a_detector_without_the_mark_stays_blind() -> None:
    config = parse_loopback_config({"enabled": True, "detector": {"label": "person"}, "cellPeople": sim.cell_config()})
    assert config is not None and config.cell_people is not None
    clock = Clock()
    target = CellPeopleBoard(config.cell_people, wall_clock=clock)
    frames = [(Frame(i, 64, 48, 1, bytes(64 * 48)), f"f{i}", NOW - 0.3 + i / 10, None) for i in range(3)]
    run_loopback(iter(frames), config, "cam0", 3, people=target)
    assert "reference mark" in target.snapshot()["error"]


def test_every_scenario_of_the_simulator_gives_what_it_says() -> None:
    for name, (detections, age, verdict) in sim.SCENARIOS.items():
        target = sim.board_for(name)
        clock = Clock()
        target._wall_clock = clock
        for _ in range(5):
            clock.now += 0.1
            if detections is not None:
                target.record(detections(), clock.now - age, 640, 480)
        answer = target.snapshot()
        assert ("error" in answer) == (verdict == "inhibited"), (name, answer)


def test_the_answers_follow_the_contract_of_the_sdk_when_it_is_next_to_this_repository() -> None:
    schema_file = ROOT.parent / "HYDRA-UMC-SDK" / "contracts" / "json-schema" / "v1" / "cell-positions.schema.json"
    jsonschema = pytest.importorskip("jsonschema")
    if not schema_file.is_file():
        pytest.skip("the SDK with the CellPositions contract is not next to this repository")
    validator = jsonschema.Draft202012Validator(json.loads(schema_file.read_text(encoding="utf-8")))
    target, clock = board()
    answers = [target.snapshot(), show(target, clock, [sim.mark()]), show(target, clock, [sim.mark(), sim.person_at(0.4, 1.0)])]
    assert answers[-1]["objects"]
    for answer in answers:
        validator.validate(answer)


@pytest.mark.skipif(not (ROOT.parent / "HYDRA-UMC-SAFETY-ZONES" / "src" / "hydra_umc_safety_zones" / "observer.py").is_file()
                    or "--accept-simulated-feed" not in (ROOT.parent / "HYDRA-UMC-SAFETY-ZONES" / "src" / "hydra_umc_safety_zones" / "observer.py").read_text(encoding="utf-8"),
                    reason="HYDRA-UMC-SAFETY-ZONES with the bench switch is not next to this repository")
def test_the_whole_chain_with_the_safety_zones_next_to_this_repository(capsys) -> None:
    assert sim.check(ROOT.parent / "HYDRA-UMC-SAFETY-ZONES", seconds=3.0) == 0, capsys.readouterr().out

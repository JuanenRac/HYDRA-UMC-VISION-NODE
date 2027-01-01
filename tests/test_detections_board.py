# =============================================================================
# HYDRA-UMC-VISION-NODE - tests/test_detections_board.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from hydra_umc_vision_node.api import VisionNodeServer
from hydra_umc_vision_node.detections_board import DetectionsBoard, DetectionsRouteError, parse_detections_route
from hydra_umc_vision_node.loopback import LoopbackError, parse_loopback_config
from hydra_umc_vision_node.vision_sim import parse_vision_config


class Clock:
    def __init__(self, now: float) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def _item(label: str, score: float) -> dict[str, Any]:
    return {"class_id": 0, "label": label, "score": score, "box": {"x_min": 0.0, "y_min": 0.0, "x_max": 1.0, "y_max": 1.0}}


def test_nothing_is_listed_before_the_first_frame() -> None:
    assert DetectionsBoard(wall_clock=Clock(100.0)).snapshot() == {"detections": []}


def test_each_detection_carries_its_label_confidence_and_age_strongest_first() -> None:
    clock = Clock(100.25)
    board = DetectionsBoard(wall_clock=clock)
    board.record([_item("box", 0.5), _item("person", 0.9), _item("cup", 0.5)], 100.0)
    assert board.snapshot() == {"detections": [
        {"label": "person", "confidence": 0.9, "age_ms": 250},
        {"label": "box", "confidence": 0.5, "age_ms": 250},
        {"label": "cup", "confidence": 0.5, "age_ms": 250},
    ]}
    clock.now = 100.5
    assert {d["age_ms"] for d in board.snapshot()["detections"]} == {500}


def test_a_detection_older_than_the_limit_is_not_listed() -> None:
    clock = Clock(100.0)
    board = DetectionsBoard(max_age_ms=1000, wall_clock=clock)
    board.record([_item("person", 0.9)], 100.0)
    clock.now = 101.0
    assert len(board.snapshot()["detections"]) == 1  # exactly at the limit is still listed
    clock.now = 101.001
    assert board.snapshot() == {"detections": []}


def test_only_the_newest_frame_is_kept_and_an_older_one_never_replaces_it() -> None:
    board = DetectionsBoard(wall_clock=Clock(10.0))
    board.record([_item("a", 0.5)], 9.0)
    board.record([_item("b", 0.6)], 9.5)
    board.record([_item("late", 0.99)], 9.2)  # captured before the one that is kept: ignored
    assert [d["label"] for d in board.snapshot()["detections"]] == ["b"]
    board.record([], 9.8)  # an empty frame is the newest knowledge: nothing is in front of the camera
    assert board.snapshot() == {"detections": []}


def test_the_age_is_never_negative_and_the_confidence_stays_between_0_and_1() -> None:
    board = DetectionsBoard(wall_clock=Clock(5.0))
    board.record([_item("x", 1.7), _item("y", -0.2)], 6.0)  # a camera clock ahead of this one
    assert board.snapshot() == {"detections": [{"label": "x", "confidence": 1.0, "age_ms": 0}, {"label": "y", "confidence": 0.0, "age_ms": 0}]}


def test_the_board_lists_at_most_64_detections() -> None:
    board = DetectionsBoard(wall_clock=Clock(1.0))
    board.record([_item(f"d{i}", 0.5) for i in range(200)], 1.0)
    assert len(board.snapshot()["detections"]) == 64


@pytest.mark.parametrize("block", [[], "on", {"enabled": 1}, {"maxAgeMs": 0}, {"maxAgeMs": 60001}, {"maxAgeMs": 1.5}, {"maxAgeMs": True}, {"other": 1}])
def test_a_bad_block_is_refused(block: object) -> None:
    with pytest.raises(DetectionsRouteError):
        parse_detections_route(block)


def test_the_block_is_off_unless_it_says_true_and_is_read_inside_the_loopback_block() -> None:
    assert parse_detections_route(None) is None
    assert parse_detections_route({}) is not None and parse_detections_route({}).enabled is False  # type: ignore[union-attr]
    config = parse_loopback_config({"enabled": True, "detectionsRoute": {"enabled": True, "maxAgeMs": 500}})
    assert config is not None and config.detections_route_on and config.describe()["detectionsRoute"] == {"enabled": True, "maxAgeMs": 500, "acceptSimulated": False}
    assert not parse_loopback_config({"enabled": True}).detections_route_on  # type: ignore[union-attr]
    with pytest.raises(LoopbackError, match="maxAgeMs"):
        parse_loopback_config({"enabled": True, "detectionsRoute": {"maxAgeMs": 0}})


# ------------------------------------------------------------------------------------------------------ the route

CONFIG: dict[str, Any] = {
    "host": {"devices": ["cpu"]},
    "models": [{"name": "cpu-small", "format": "onnx", "inputWidth": 320, "inputHeight": 320, "precision": "fp32", "device": "cpu"}],
    "sources": [{"name": "cam0", "kind": "synthetic", "width": 16, "height": 8, "channels": 3, "seed": 3, "frames": 20}],
    "loopback": {"enabled": True, "detector": {"threshold": 100, "cell": 4}, "detectionsRoute": {"enabled": True, "maxAgeMs": 60000, "acceptSimulated": True}},
}


def _call(url: str, body: object = None) -> tuple[int, dict]:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def _serving(tmp_path: Path, config: dict) -> Iterator[str]:
    server = VisionNodeServer(("127.0.0.1", 0), tmp_path, vision=parse_vision_config(config, tmp_path))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()
    thread.join(timeout=2)


def test_the_route_answers_what_the_last_run_of_the_pipeline_found(tmp_path: Path) -> None:
    for url in _serving(tmp_path, CONFIG):
        assert _call(url + "/detections") == (503, {"error": "no frame has been seen yet", "state": "never"})
        status, result = _call(url + "/loopback/run", {"source": "cam0", "frames": 3})
        assert status == 200
        last = result["messages"][-1]["detections"]["detections"]
        status, answer = _call(url + "/detections")
        assert status == 200 and set(answer) == {"detections"}
        assert len(answer["detections"]) == len(last)
        for item in answer["detections"]:
            assert set(item) == {"label", "confidence", "age_ms"} and item["label"] == "bright"
            assert 0.0 <= item["confidence"] <= 1.0 and isinstance(item["age_ms"], int) and 0 <= item["age_ms"] <= 60000


def test_as_shipped_the_route_does_not_exist(tmp_path: Path) -> None:
    for config in ({**CONFIG, "loopback": {"enabled": True, "detector": {"threshold": 100, "cell": 4}}},
                   {**CONFIG, "loopback": {"enabled": True, "detectionsRoute": {"enabled": False}}},
                   {k: v for k, v in CONFIG.items() if k != "loopback"}):
        for url in _serving(tmp_path, config):
            assert _call(url + "/detections")[0] == 404

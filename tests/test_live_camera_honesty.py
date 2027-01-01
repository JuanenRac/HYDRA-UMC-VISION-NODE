# =============================================================================
# HYDRA-UMC-VISION-NODE - tests/test_live_camera_honesty.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What the node says about the camera, the detections and the model must be true: simulated data is not served as the camera's, no data is not an empty
cell, a frame from the future does not stay, the model is asked for with its token and asked again, and a stream that stops or wants a token is answered."""
from __future__ import annotations

import json
import struct
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from hydra_umc_vision_node import hardware
from hydra_umc_vision_node.api import VisionNodeServer
from hydra_umc_vision_node.detections_board import DetectionsBoard
from hydra_umc_vision_node.latency import LatencyRecorder
from hydra_umc_vision_node.loopback import DetectorSettings, LoopbackConfig, StreamerSettings, StreamUnavailable, parse_loopback_config, read_stream, run_loopback
from hydra_umc_vision_node.registry_gate import parse_registry_config, resolve_model
from hydra_umc_vision_node.sources import Frame
from hydra_umc_vision_node.vision_sim import parse_vision_config

ENTRY = {"name": "yolo", "version": "1.0.0", "sha256": "a" * 64, "hailo_arch": "hailo8"}
ITEM = {"class_id": 0, "label": "person", "score": 0.9, "box": {"x_min": 0.0, "y_min": 0.0, "x_max": 1.0, "y_max": 1.0}}


@contextmanager
def _http(handler: type[BaseHTTPRequestHandler]) -> Iterator[int]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


@contextmanager
def _node(tmp_path: Path, config: dict) -> Iterator[tuple[str, VisionNodeServer]]:
    server = VisionNodeServer(("127.0.0.1", 0), tmp_path, vision=parse_vision_config(config, tmp_path))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}", server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _call(url: str, body: object = None) -> tuple[int, dict, Any]:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read()), response.headers
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read()), error.headers


def _vision(route: dict, streamer: dict | None = None) -> dict:
    loopback: dict[str, Any] = {"enabled": True, "detector": {"threshold": 100, "cell": 4}, "detectionsRoute": route}
    if streamer is not None:
        loopback["streamer"] = streamer
    return {
        "host": {"devices": ["cpu"]},
        "models": [{"name": "cpu-small", "format": "onnx", "inputWidth": 320, "inputHeight": 320, "precision": "fp32", "device": "cpu"}],
        "sources": [{"name": "cam0", "kind": "synthetic", "width": 16, "height": 8, "channels": 3, "seed": 3, "frames": 20}],
        "loopback": loopback,
    }


# ------------------------------------------------------------------------------------------- what GET /detections may claim


def test_a_simulated_source_is_not_served_as_what_the_camera_sees(tmp_path: Path) -> None:
    with _node(tmp_path, _vision({"enabled": True, "maxAgeMs": 60000})) as (url, _server):
        assert _call(url + "/loopback/run", {"source": "cam0", "frames": 2})[0] == 200
        status, answer, _ = _call(url + "/detections")
        assert status == 503 and answer["state"] == "never"


def test_when_simulation_is_accepted_the_answer_names_the_source_and_the_evidence(tmp_path: Path) -> None:
    with _node(tmp_path, _vision({"enabled": True, "maxAgeMs": 60000, "acceptSimulated": True})) as (url, _server):
        assert _call(url + "/loopback/run", {"source": "cam0", "frames": 2})[0] == 200
        status, _answer, headers = _call(url + "/detections")
        assert status == 200 and headers["X-Detections-Source"] == "cam0" and headers["X-Detections-Evidence"] == "simulated"


def test_never_seen_stale_and_empty_are_three_different_answers() -> None:
    now = [100.0]
    board = DetectionsBoard(max_age_ms=1000, wall_clock=lambda: now[0])
    assert board.read()[0] == "never"
    board.record([], 100.0, "streamer")
    state, body, headers = board.read()
    assert (state, body, headers["X-Detections-Evidence"]) == ("ok", {"detections": []}, "stream")
    now[0] = 102.0
    assert board.read()[0] == "stale"


def test_a_frame_from_the_future_does_not_stay_on_the_board() -> None:
    now = [100.0]
    board = DetectionsBoard(wall_clock=lambda: now[0])
    board.record([ITEM], 99.5)
    board.record([ITEM], 3700.0)  # a camera clock one hour ahead
    assert board.read()[0] == "never"
    board.record([], 100.0)
    assert board.read()[0] == "ok" and board.snapshot() == {"detections": []}
    board.record([ITEM], 100.5)
    now[0] = 50.0  # the clock of the node is set back
    assert board.read()[0] == "never"
    board.record([ITEM], 50.0)
    assert board.read()[0] == "ok"


# ------------------------------------------------------------------------------------------------------------------- latency


def test_the_latency_of_a_frame_that_arrives_late_counts_its_age() -> None:
    now = [1000.0]
    recorder = LatencyRecorder(clock=lambda: now[0])
    frame = Frame(0, 4, 4, 1, bytes(16))
    run_loopback(iter([(frame, "f0", 498.0, None)]), LoopbackConfig(True, DetectorSettings(), None), "cam0", 1, recorder, clock=lambda: 50.0, wall_clock=lambda: 500.0)
    now[0] = 1007.0
    snapshot = recorder.snapshot()
    assert snapshot["cameras"]["loopback-cam0"]["total"]["maxMs"] == pytest.approx(2000.0)
    assert snapshot["lastRecordedAgoMs"] == {"loopback-cam0": 7000}


# ------------------------------------------------------------------------------------------------------------------ registry


class _Registry(BaseHTTPRequestHandler):
    answer: dict = {}
    wanted: str | None = None
    asked: list[str | None] = []

    def log_message(self, *args: object) -> None:
        pass

    def do_GET(self) -> None:  # noqa: N802
        cls = type(self)
        cls.asked.append(self.headers.get("Authorization"))
        refused = cls.wanted is not None and self.headers.get("Authorization") != cls.wanted
        body = json.dumps({"error": "a token is needed"} if refused else cls.answer).encode()
        self.send_response(401 if refused else 200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _registry_class(answer: dict | None = None, wanted: str | None = None) -> type[_Registry]:
    return type("Registry", (_Registry,), {"answer": answer or {"isReady": True, "entry": ENTRY}, "wanted": wanted, "asked": []})


def _registry_config(port: int, **more: Any) -> Any:
    return parse_registry_config({"enabled": True, "url": f"http://127.0.0.1:{port}", "modelName": "yolo", "targetArch": "hailo8", **more})


def test_the_registry_is_asked_with_the_token_of_the_file(tmp_path: Path) -> None:
    token = tmp_path / "token.txt"
    token.write_text("registry-token-0123456789\n", encoding="utf-8-sig")
    handler = _registry_class(wanted="Bearer registry-token-0123456789")
    with _http(handler) as port:
        assert resolve_model(_registry_config(port, tokenFile=str(token))).state == "ready"
        refused = resolve_model(_registry_config(port))
        assert refused.state == "unauthorized" and not refused.ready and "registry-token" not in json.dumps(refused.describe())
        assert resolve_model(_registry_config(port, tokenFile=str(tmp_path / "missing"))).state == "unauthorized"


@pytest.mark.parametrize("entry", [None, {**ENTRY, "name": "other"}, {**ENTRY, "hailo_arch": "hailo8l"}, {**ENTRY, "hailo_arch": "what"}])
def test_ready_for_another_model_or_another_chip_is_not_ready(entry: dict | None) -> None:
    with _http(_registry_class({"isReady": True, "entry": entry})) as port:
        result = resolve_model(_registry_config(port))
        assert result.state == "invalid_answer" and result.ready is False


def test_a_ready_answer_expires_and_is_asked_again_without_anyone_calling_resolve(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import hydra_umc_vision_node.api as api

    monkeypatch.setattr(api, "camera_available", lambda: True)
    monkeypatch.setattr(api, "accelerator_available", lambda: True)
    handler = _registry_class()
    now = [10.0]
    with _http(handler) as port:
        config = {"host": {"devices": ["cpu"]}, "registry": {"enabled": True, "url": f"http://127.0.0.1:{port}", "modelName": "yolo", "targetArch": "hailo8", "refreshSeconds": 30}}
        with _node(tmp_path, config) as (url, server):
            server.gate_clock = lambda: now[0]
            assert _call(url + "/models/resolve", {})[1]["state"] == "ready"
            handler.answer = {"isReady": False, "outcome": "CHECKSUM_MISMATCH", "entry": ENTRY}
            now[0] = 39.0
            status = _call(url + "/pipeline-status")[1]
            assert status["mode"] == "full" and status["modelGate"]["ageSeconds"] == 29 and len(handler.asked) == 1
            now[0] = 40.0
            status = _call(url + "/pipeline-status")[1]
            assert status["mode"] == "degraded_model_not_ready" and status["modelGate"]["ageSeconds"] == 0


def test_the_pipeline_status_command_asks_the_registry_too(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    import hydra_umc_vision_node.main as node

    monkeypatch.setattr(node, "camera_available", lambda: True)
    monkeypatch.setattr(node, "accelerator_available", lambda: True)
    with _http(_registry_class({"isReady": False, "entry": ENTRY})) as port:
        path = tmp_path / "sim.json"
        path.write_text(json.dumps({"host": {"devices": ["cpu"]}, "registry": {"enabled": True, "url": f"http://127.0.0.1:{port}", "modelName": "yolo", "targetArch": "hailo8"}}), encoding="utf-8")
        try:
            assert node.main(["pipeline-status", "--vision-sim", str(path)]) == 1
        finally:
            hardware.configure_hardware(None)
    assert json.loads(capsys.readouterr().out)["mode"] == "degraded_model_not_ready"


@pytest.mark.parametrize("value", [0, 3601, 1.5, True, "30"])
def test_a_bad_refresh_period_is_refused(value: object) -> None:
    with pytest.raises(ValueError, match="refreshSeconds"):
        _registry_config(8095, refreshSeconds=value)


# -------------------------------------------------------------------------------------------------------------------- camera


def _fake_ioctl(monkeypatch: pytest.MonkeyPatch, capabilities: int, device_caps: int, fail: bool = False) -> None:
    import sys
    import types

    def ioctl(handle: int, request: int, buffer: bytearray) -> int:
        assert request == 0x80685600 and len(buffer) == 104
        if fail:
            raise OSError("not a Video4Linux device")
        struct.pack_into("=II", buffer, 84, capabilities, device_caps)
        return 0

    monkeypatch.setitem(sys.modules, "fcntl", types.SimpleNamespace(ioctl=ioctl))
    monkeypatch.setattr(hardware.os, "O_NONBLOCK", getattr(hardware.os, "O_NONBLOCK", 0), raising=False)


@pytest.mark.parametrize("capabilities, device_caps, camera", [
    (0x00000001, 0, True),
    (0x00001000, 0, True),
    (0x80000001, 0x04000000, False),  # the device can capture, this node of it cannot
    (0x80000000, 0x00000001, True),
    (0x00004000 | 0x00008000, 0, False),  # a codec
])
def test_only_a_node_that_captures_video_is_a_camera(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capabilities: int, device_caps: int, camera: bool) -> None:
    node = tmp_path / "video0"
    node.write_bytes(b"")
    monkeypatch.setattr(hardware, "_usable_node", lambda path: True)
    _fake_ioctl(monkeypatch, capabilities, device_caps)
    hardware.configure_hardware(hardware.HardwareConfig(camera_patterns=(str(node),)))
    try:
        assert hardware.camera_available() is camera
    finally:
        hardware.configure_hardware(None)


def test_a_node_that_cannot_be_asked_is_not_a_camera(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    node = tmp_path / "video0"
    node.write_bytes(b"")
    _fake_ioctl(monkeypatch, 1, 0, fail=True)
    assert hardware._captures_video(str(node)) is False
    assert hardware._captures_video(str(tmp_path / "missing")) is False


# -------------------------------------------------------------------------------------------------------------------- stream


class _Stream(BaseHTTPRequestHandler):
    wanted: str | None = None
    part = b""
    release = threading.Event()

    def log_message(self, *args: object) -> None:
        pass

    def do_GET(self) -> None:  # noqa: N802
        if self.wanted is not None and self.headers.get("Authorization") != self.wanted:
            self.send_response(401)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.end_headers()
        self.wfile.write(self.part)
        self.wfile.flush()
        self.release.wait(5)


def _part(payload: bytes, announced: int | None = None, stamp: str = "1000") -> bytes:
    length = len(payload) if announced is None else announced
    return f"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: {length}\r\nX-Capture-Ts: {stamp}\r\n\r\n".encode() + payload + b"\r\n"


def _stream_class(part: bytes, wanted: str | None = None) -> type[_Stream]:
    return type("Stream", (_Stream,), {"part": part, "wanted": wanted, "release": threading.Event()})


def _streamer(port: int, **more: Any) -> StreamerSettings:
    config = parse_loopback_config({"enabled": True, "streamer": {"url": f"http://127.0.0.1:{port}/stream", "timeoutSeconds": 1, **more}})
    assert config is not None and config.streamer is not None
    return config.streamer


@pytest.mark.parametrize("part", [
    _part(b"x" * 100, announced=4096),  # half a picture, then silence
    b"--frame\r\nContent-Type: image/jpeg\r\n",  # half the headers, then silence
    _part(b"x" * 10, stamp="9" * 19),  # a capture instant that is not a time
])
def test_a_stream_that_stops_or_talks_nonsense_is_unavailable_and_never_a_crash(part: bytes) -> None:
    handler = _stream_class(part)
    with _http(handler) as port:
        try:
            with pytest.raises(StreamUnavailable):
                list(read_stream(_streamer(port), 1))
        finally:
            handler.release.set()


def test_the_stream_is_asked_with_the_token_of_the_file(tmp_path: Path) -> None:
    token = tmp_path / "token.txt"
    token.write_text("stream-token-0123456789\n", encoding="utf-8-sig")
    handler = _stream_class(_part(b"x" * 10), wanted="Bearer stream-token-0123456789")
    handler.release.set()
    with _http(handler) as port:
        settings = _streamer(port, tokenFile=str(token))
        assert [len(p.jpeg) for p in read_stream(settings, 1)] == [10]
        assert settings.describe()["tokenFile"] is True and "stream-token" not in json.dumps(settings.describe())
        with pytest.raises(StreamUnavailable, match="401"):
            list(read_stream(_streamer(port), 1))
        with pytest.raises(StreamUnavailable, match="token file"):
            list(read_stream(_streamer(port, tokenFile=str(tmp_path / "missing")), 1))


def test_half_a_picture_is_answered_with_503(tmp_path: Path) -> None:
    handler = _stream_class(_part(b"x" * 100, announced=4096))
    with _http(handler) as port:
        with _node(tmp_path, _vision({"enabled": True}, {"url": f"http://127.0.0.1:{port}/stream", "timeoutSeconds": 1})) as (url, _server):
            try:
                status, answer, _ = _call(url + "/loopback/run", {"stream": True, "frames": 1})
                assert status == 503 and "middle of a picture" in answer["error"]
            finally:
                handler.release.set()

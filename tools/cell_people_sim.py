#!/usr/bin/env python3
# =============================================================================
# HYDRA-UMC-VISION-NODE - tools/cell_people_sim.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A simulated camera and person detector over the cell, and the check of the whole chain up to the safety zones. No camera, no model.

    python tools/cell_people_sim.py serve --scenario person_in_zone --port 8094
        answers GET /cell-people like the node does, for trying an observer by hand

    python tools/cell_people_sim.py check [--safety-zones PATH]
        starts the service of HYDRA-UMC-SAFETY-ZONES (next to this repository), its observer and the simulated camera on this
        machine, and proves that the cell is released only when the camera clearly sees that nobody is in the zone

Everything it answers says `"evidence": "simulator"`. The detector is a double: it reports the boxes a scenario writes.
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from hydra_umc_vision_node.api import VisionNodeServer  # noqa: E402
from hydra_umc_vision_node.cell_people import CellPeopleBoard, CellPeopleSettings, parse_cell_people  # noqa: E402
from hydra_umc_vision_node.vision_sim import parse_vision_config  # noqa: E402

PERIOD_S = 0.1
MARK = "reference_mark"
ZONES = [{"id": "cell", "level": "danger", "min": {"x": 0, "y": 0, "z": 0}, "max": {"x": 0.6, "y": 2, "z": 2}}]


def cell_config(calibrated_days_ago: int = 0, calibrated: bool = True) -> dict[str, Any]:
    """The `cellPeople` block of the simulated cell: a camera 3.5 m over the point (1, 1) of the floor, with one reference mark."""
    block: dict[str, Any] = {"enabled": True, "watchArea": {"min": {"x": 0, "y": 0}, "max": {"x": 2, "y": 2}}}
    if calibrated:
        block["calibration"] = {
            "version": "sim-cal-1",
            "calibratedOn": (datetime.now(timezone.utc).date() - timedelta(days=calibrated_days_ago)).isoformat(),
            "maxAgeDays": 30,
            "camera": {"fx": 300, "fy": 300, "cx": 320, "cy": 240, "width": 640, "height": 480},
            "position": {"x": 1.0, "y": 1.0, "floorZ": 0.0, "heightM": 3.5},
            "yawDeg": 0,
            "witnesses": [{"label": MARK, "x": 2.4, "y": 0.2, "toleranceM": 0.1}],
        }
    return block


def settings(**kwargs: Any) -> CellPeopleSettings:
    parsed = parse_cell_people(cell_config(**kwargs))
    assert parsed is not None
    return parsed


def seen(label: str, u: float, v: float, half: float, score: float = 0.95) -> dict[str, Any]:
    """A detection of a square of side 2 * `half` pixels centred on the pixel (u, v)."""
    return {"class_id": 0, "label": label, "score": score,
            "box": {"x_min": max(0.0, u - half), "y_min": max(0.0, v - half), "x_max": min(640.0, u + half), "y_max": min(480.0, v + half)}}


def mark(shift_px: float = 0.0) -> dict[str, Any]:
    calibration = settings().calibration
    assert calibration is not None
    u, v = calibration.to_pixel(2.4, 0.2)
    return seen(MARK, u + shift_px, v, 6)


def person_at(x: float, y: float, score: float = 0.95) -> dict[str, Any]:
    calibration = settings().calibration
    assert calibration is not None
    u, v = calibration.to_pixel(x, y)
    return seen("person", u, v, 20, score)


# scenario -> (what the detector reports in every picture, or None when the camera gives none; the age of each picture; the verdict of the zones)
SCENARIOS: dict[str, tuple[Any, float, str]] = {
    "empty": (lambda: [mark()], 0.0, "ready"),
    "person_outside_zone": (lambda: [mark(), person_at(2.2, 1.0)], 0.0, "ready"),
    "person_in_zone": (lambda: [mark(), person_at(0.4, 1.0)], 0.0, "danger"),
    "camera_down": (None, 0.0, "inhibited"),
    "old_pictures": (lambda: [mark()], 5.0, "inhibited"),
    "covered": (lambda: [], 0.0, "inhibited"),
    "camera_moved": (lambda: [mark(shift_px=60)], 0.0, "inhibited"),
    "doubtful_detection": (lambda: [mark(), person_at(2.2, 1.0, score=0.5)], 0.0, "inhibited"),
    "person_at_the_edge": (lambda: [mark(), seen("person", 630, 240, 20)], 0.0, "inhibited"),
    "no_calibration": (lambda: [mark()], 0.0, "inhibited"),
    "expired_calibration": (lambda: [mark()], 0.0, "inhibited"),
}


def board_for(scenario: str) -> CellPeopleBoard:
    if scenario == "no_calibration":
        return CellPeopleBoard(settings(calibrated=False))
    return CellPeopleBoard(settings(calibrated_days_ago=90 if scenario == "expired_calibration" else 0))


class SimulatedCamera:
    """A node serving `GET /cell-people`, fed by a thread that plays the current scenario."""

    def __init__(self, scenario: str, port: int, workspace: Path) -> None:
        vision = parse_vision_config({"loopback": {"cellPeople": cell_config()}}, workspace)
        self.server = VisionNodeServer(("127.0.0.1", port), workspace, vision=vision)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/cell-people"
        self._stop = threading.Event()
        self.play(scenario)

    def play(self, scenario: str) -> None:
        self.server.cell_people = board_for(scenario)
        self.scenario = scenario

    def _feed(self) -> None:
        while not self._stop.wait(PERIOD_S):
            detections, age, _ = SCENARIOS[self.scenario]
            board = self.server.cell_people
            if detections is not None and board is not None:
                board.record(detections(), time.time() - age, 640, 480)

    def __enter__(self) -> SimulatedCamera:
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        threading.Thread(target=self._feed, daemon=True).start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stop.set()
        self.server.shutdown()
        self.server.server_close()


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _verdict(url: str) -> str:
    with urllib.request.urlopen(url + "/state", timeout=5) as answer:
        data = json.loads(answer.read())
    safety = data.get("sdkSafetyState")
    state = str(safety.get("state") if isinstance(safety, dict) else data.get("state")).lower()
    return {"safe_stop": "danger", "fault": "inhibited"}.get(state, state)  # the names of the SDK safety state


def check(safety_zones: Path, seconds: float = 2.0) -> int:
    if not (safety_zones / "src" / "hydra_umc_safety_zones").is_dir():
        print(f"CELL_PEOPLE=FAIL HYDRA-UMC-SAFETY-ZONES is not at {safety_zones}")
        return 2
    failures: list[str] = []
    token = secrets.token_hex(24)
    environment = {**os.environ, "PYTHONPATH": str(safety_zones / "src"), "PYTHONUNBUFFERED": "1",
                   "SAFETY_ZONES_STATEFUL": "1", "SAFETY_ZONES_OBSERVER_TOKEN": token, "SAFETY_ZONES_TOKEN": "", "SAFETY_ZONES_OBSERVER_FEED": ""}
    program = [sys.executable, "-m", "hydra_umc_safety_zones.main"]
    with tempfile.TemporaryDirectory() as folder, SimulatedCamera("empty", 0, Path(folder)) as camera:
        zones = Path(folder) / "zones.json"
        zones.write_text(json.dumps({"zones": ZONES, "calibration": {"version": "z1", "source": "manual", "calibrated_at": datetime.now(timezone.utc).date().isoformat(), "max_age_days": 30}}), encoding="utf-8")
        port = _free_port()
        url = f"http://127.0.0.1:{port}"
        service = subprocess.Popen([*program, "serve", "--port", str(port), "--zones-file", str(zones)], env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(150):
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                        break
                except OSError:
                    time.sleep(0.1)
            runs = [(name, True, expected) for name, (_, _, expected) in SCENARIOS.items()]
            runs.append(("empty", False, "inhibited"))  # as installed: a simulation never releases the cell
            for scenario, accept, expected in runs:
                camera.play(scenario)
                command = [*program, "observe", "--url", url, "--feed", camera.url, "--period", "0.1"] + (["--accept-simulated-feed"] if accept else [])
                observer = subprocess.Popen(command, env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                try:
                    time.sleep(seconds)
                    alive = observer.poll() is None
                    verdict = _verdict(url)
                finally:
                    observer.terminate()
                    observer.wait(timeout=10)
                with urllib.request.urlopen(camera.url, timeout=5) as answer:
                    reason = json.loads(answer.read()).get("error", "")
                right = alive and verdict == expected
                name = scenario if accept else f"{scenario} (without --accept-simulated-feed)"
                print(f"{'PASS' if right else 'FAIL'} {name}: {verdict}" + (f" - {reason}" if reason else ""))
                if not right:
                    failures.append(name)
        finally:
            service.terminate()
            service.wait(timeout=10)
    print(f"CELL_PEOPLE={'FAIL ' + ', '.join(failures) if failures else 'PASS'} evidence=simulator")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="answer GET /cell-people with one scenario")
    serve.add_argument("--scenario", choices=sorted(SCENARIOS), default="empty")
    serve.add_argument("--port", type=int, default=8094)
    run = commands.add_parser("check", help="prove the whole chain with the safety zones of the repository next to this one")
    run.add_argument("--safety-zones", type=Path, default=ROOT.parent / "HYDRA-UMC-SAFETY-ZONES")
    args = parser.parse_args(argv)
    if args.command == "check":
        return check(args.safety_zones.resolve())
    with tempfile.TemporaryDirectory() as folder, SimulatedCamera(args.scenario, args.port, Path(folder)) as camera:
        print(f"SIMULATED camera ({args.scenario}) on {camera.url}")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

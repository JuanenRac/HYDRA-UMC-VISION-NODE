# =============================================================================
# HYDRA-UMC-VISION-NODE - src/hydra_umc_vision_node/api.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Plain JSON/HTTP surface (stdlib http.server) - same convention as this
family's other api.py files. All three routes below reach the exact
functions main.py's own `family-status`/`pipeline-status`/`validate-frame`
subcommands already run. POST /validate-frame takes the raw frame bytes
as the request body rather than a server-side file path: main.py's own
`validate-frame` subcommand reads a *local* file because it is a CLI
running on the same machine as the frame, but a real remote caller has no
such local path on this server's own filesystem to hand it - the bytes
themselves are the only thing that travels over HTTP.
"""
from __future__ import annotations

import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

import threading
import time
from collections.abc import Callable

from .health_route import HealthRouteMixin
from .service_metrics import MetricsHandlerMixin
from .access import authorized, reject
from .codes import DecoderUnavailable, decode_codes, pylibdmtx_decoder
from .cell_people import CellPeopleBoard
from .detections_board import DetectionsBoard
from .family import check_family_status
from .http_common import SOCKET_TIMEOUT_SECONDS, BoundedThreadingHTTPServer, query_params, read_json_object, write_error, write_json
from .frame import MAX_CHANNELS, MAX_DIMENSION, MAX_FRAME_BYTES, FrameSpec, validate_frame
from .hardware import accelerator_available, active_stages, camera_available, determine_mode
from .latency import LatencyError, LatencyRecorder
from .loopback import LoopbackError, StreamUnavailable, pillow_decoder, run_loopback, source_items, stream_items
from .registry_gate import GateResult, mode_allowed, report_loaded, resolve_model
from .models import ModelError, evaluate, parse_constraints
from .pipeline import build_manifest, pipeline_status_dict
from .vision_sim import VisionConfig, VisionConfigError, run_simulation
from .host_guard import HostGuardMixin


def _json_default(o: object) -> object:
    if hasattr(o, "__dataclass_fields__"):
        return asdict(o)  # type: ignore[call-overload]
    if hasattr(o, "value"):  # enum
        return o.value
    return str(o)


def _write_json(handler: BaseHTTPRequestHandler, status: int, payload: object) -> None:
    write_json(handler, status, payload, default=_json_default)


_write_error = write_error
_query_params = query_params


# Largest body of POST /latency/record (a few stage instants)
LATENCY_BODY_BYTES = 4096


# Largest body of POST /models/select and POST /inference/simulate
VISION_BODY_BYTES = 4096

# GET path the project manifest declares as the health probe; it carries no token
HEALTH_PATH = "/stats"


class Handler(HostGuardMixin, HealthRouteMixin, MetricsHandlerMixin, BaseHTTPRequestHandler):
    server: "VisionNodeServer"
    metrics_service = "hydra-umc-vision-node"

    # Seconds a client may stay silent on its connection before the server
    # drops it, so a client that connects and sends nothing cannot hold a
    # handler thread forever. Socket I/O only; never the time a check takes.
    timeout = SOCKET_TIMEOUT_SECONDS

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass  # quiet by default, same reasoning as this family's other api.py files

    def do_GET(self) -> None:  # noqa: N802
        if self.serve_health(self.server.token):
            return
        if self.serve_metrics(authorized=authorized(self, self.server.token)):
            return
        # the health path of the manifest stays open so the service registry can probe the service without the token, unless the identity of HYDRA-UMC-SERVER is on: then nothing is open
        if (urlparse(self.path).path != HEALTH_PATH or self.server.identity_key is not None) and not authorized(self, self.server.token):
            reject(self)
            return
        path = urlparse(self.path).path
        try:
            params = _query_params(self)
        except ValueError as error:
            _write_error(self, 400, str(error))
            return

        if path == "/family-status":
            self._handle_family_status(params)
        elif path == "/pipeline-status":
            self._handle_pipeline_status()
        elif path == "/latency" and self.server.latency is not None:
            _write_json(self, 200, self.server.latency.snapshot())
        elif path == "/models" and self.server.vision is not None:
            vision = self.server.vision
            _write_json(self, 200, {"simulated": True, "host": vision.host.describe(), "models": [m.describe() for m in vision.models]})
        elif path == "/sources" and self.server.vision is not None:
            _write_json(self, 200, {"simulated": True, "sources": [s.describe() for s in self.server.vision.sources.values()]})
        elif path == "/loopback" and self._loopback_on():
            _write_json(self, 200, {"simulated": True, **self.server.vision.loopback.describe()})  # type: ignore[union-attr]
        elif path == "/detections" and self.server.detections_board is not None:
            self._handle_detections()
        elif path == "/cell-people" and self.server.cell_people is not None:
            _write_json(self, 200, self.server.cell_people.snapshot())
        elif path == "/models/registry" and self._registry_on():
            self.server.refresh_model_gate()
            _write_json(self, 200, {"config": self.server.vision.registry.describe(), "last": self.server.describe_gate(), "report": self.server.model_report})  # type: ignore[union-attr]
        elif path == "/stats":
            _write_json(self, 200, {"workspace": str(self.server.workspace)})
        else:
            _write_error(self, 404, "not found")

    def _handle_detections(self) -> None:
        board = self.server.detections_board
        assert board is not None
        state, body, headers = board.read()
        if state != "ok":
            why = "no frame has been seen yet" if state == "never" else "the last frame is too old"
            _write_json(self, 503, {"error": why, "state": state})
            return
        data = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        for name, value in headers.items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def _loopback_on(self) -> bool:
        vision = self.server.vision
        return vision is not None and vision.loopback is not None and vision.loopback.enabled

    def _registry_on(self) -> bool:
        vision = self.server.vision
        return vision is not None and vision.registry is not None and vision.registry.enabled

    def _handle_family_status(self, params: dict[str, str]) -> None:
        workspace = self.server.workspace
        if "workspace" in params:
            # A client may only look at a folder inside the workspace the
            # server was started with, never at an arbitrary path.
            requested = Path(params["workspace"])
            try:
                # the folder that was checked is the folder that is used
                resolved = requested.resolve()
                inside = resolved.is_relative_to(self.server.workspace.resolve())
            except OSError:
                inside = False
            if not inside:
                _write_error(self, 400, "workspace must be inside the workspace this server was started with")
                return
            workspace = resolved
        statuses = check_family_status(workspace)
        missing = [s.name for s in statuses if not s.present]
        _write_json(self, 200, {
            "workspace": str(workspace),
            "children": [asdict(s) for s in statuses],
            "missing": missing,
            "allPresent": not missing,
        })

    def _handle_pipeline_status(self) -> None:
        manifest = build_manifest()
        camera = camera_available()
        accelerator = accelerator_available()
        registry = self.server.vision.registry if self.server.vision is not None else None
        if self._registry_on():
            self.server.refresh_model_gate()
        mode = determine_mode(camera, accelerator, mode_allowed(registry, self.server.model_gate))
        runnable, skipped = active_stages(manifest, mode)
        answer = pipeline_status_dict(manifest, camera, accelerator, mode.value, [s.name for s in runnable], [s.name for s in skipped])
        if self._registry_on():
            answer["modelGate"] = self.server.describe_gate() or {"state": "not_asked", "ready": False}
        _write_json(self, 200, answer)

    def do_POST(self) -> None:  # noqa: N802
        if not authorized(self, self.server.token):
            reject(self)
            return
        path = urlparse(self.path).path
        try:
            params = _query_params(self)
        except ValueError as error:
            _write_error(self, 400, str(error))
            return
        if path == "/validate-frame":
            self._handle_validate_frame(params)
        elif path == "/read-code":
            self._handle_read_code(params)
        elif path == "/latency/record" and self.server.latency is not None:
            self._handle_latency_record()
        elif path == "/models/select" and self.server.vision is not None:
            self._handle_models_select()
        elif path == "/inference/simulate" and self.server.vision is not None:
            self._handle_inference_simulate()
        elif path == "/loopback/run" and self._loopback_on():
            self._handle_loopback_run()
        elif path == "/models/resolve" and self._registry_on():
            self._handle_models_resolve()
        else:
            _write_error(self, 404, "not found")

    def _read_json_object(self, allowed: set[str]) -> dict | None:
        """The JSON object of the body (at most VISION_BODY_BYTES, only the `allowed` keys), or None after the error has been answered."""
        try:
            body = read_json_object(self, VISION_BODY_BYTES)
            unknown = sorted(set(body) - allowed)
            if unknown:
                raise ValueError(f"unknown keys: {unknown}")
        except ValueError as error:
            _write_error(self, 400, str(error))
            return None
        return body

    def _handle_models_select(self) -> None:
        """Choose the best model for the host of the configuration: {"constraints": {...}} (optional)."""
        body = self._read_json_object({"constraints"})
        if body is None:
            return
        vision = self.server.vision
        assert vision is not None
        try:
            result = evaluate(vision.models, vision.host, parse_constraints(body.get("constraints")))
        except ModelError as error:
            _write_error(self, 400, str(error))
            return
        _write_json(self, 200, {"simulated": True, **result})

    def _handle_models_resolve(self) -> None:
        """Ask the registry of DETECTION-HEF whether the configured model is ready; the answer decides whether the node may reach the full mode."""
        if self._read_json_object(set()) is None:
            return
        registry = self.server.vision.registry  # type: ignore[union-attr]
        assert registry is not None
        gate = self.server.ask_registry()
        _write_json(self, 200, {"config": registry.describe(), **gate.describe(), "report": self.server.model_report})

    def _handle_loopback_run(self) -> None:
        """Run the reference pipeline: {"source": name} or {"stream": true}, and "frames" (1 to 100, default 10)."""
        body = self._read_json_object({"source", "stream", "frames"})
        if body is None:
            return
        vision = self.server.vision
        assert vision is not None and vision.loopback is not None
        wanted = body.get("source")
        use_stream = body.get("stream") is True
        simulated = not use_stream
        if use_stream == (wanted is not None):
            _write_error(self, 400, "give exactly one of source (a name of GET /sources) or stream: true")
            return
        frames = body.get("frames", 10)
        count = frames if isinstance(frames, int) and not isinstance(frames, bool) else 0
        if not self.server.simulation_lock.acquire(blocking=False):
            _write_error(self, 409, "another run is already in progress: retry when it has finished")
            return
        try:
            if use_stream:
                if vision.loopback.streamer is None:
                    _write_error(self, 409, "no loopback.streamer is configured")
                    return
                items = stream_items(vision.loopback.streamer, count, self.server.stream_decoder)
                label = "streamer"
            else:
                source = vision.sources.get(wanted) if isinstance(wanted, str) else None
                if source is None:
                    _write_error(self, 400, "source must be the name of a source of GET /sources")
                    return
                items = source_items(source, count)
                label = source.name
            result = run_loopback(items, vision.loopback, label, frames, self.server.latency, board=self.server.detections_board, people=self.server.cell_people, simulated=simulated)
        except StreamUnavailable as error:
            _write_error(self, 503, str(error))
            return
        except LoopbackError as error:
            _write_error(self, 400, str(error))
            return
        finally:
            self.server.simulation_lock.release()
        _write_json(self, 200, result)

    def _handle_inference_simulate(self) -> None:
        """Run a simulated capture and inference: {"source", "frames", "model" (optional), "constraints" (optional)}."""
        body = self._read_json_object({"source", "frames", "model", "constraints"})
        if body is None:
            return
        vision = self.server.vision
        assert vision is not None
        if self.server.latency is None:
            _write_error(self, 409, "latency recording is off: start the server with --latency-window")
            return
        wanted = body.get("source")
        source = vision.sources.get(wanted) if isinstance(wanted, str) else None
        if source is None:
            _write_error(self, 400, "source must be the name of a source of GET /sources")
            return
        try:
            result = evaluate(vision.models, vision.host, parse_constraints(body.get("constraints")))
            name = body.get("model", result["selected"])
            if name is None:
                _write_json(self, 409, {"error": "no model fits this host", "decisions": result["decisions"]})
                return
            decision = next((d for d in result["decisions"] if d["model"] == name), None) if isinstance(name, str) else None
            if decision is None:
                raise VisionConfigError("model must be the name of a model of GET /models")
            if decision["status"] == "discarded":
                raise VisionConfigError(f"model {name} cannot run: {decision['reason']}")
            model = vision.model(name)
            assert model is not None
            # one simulation at a time: another run in progress is a 409, never a queue of stuck handler threads
            if not self.server.simulation_lock.acquire(blocking=False):
                _write_error(self, 409, "another simulation is already running: retry when it has finished")
                return
            try:
                summary = run_simulation(
                    source, model, self.server.latency, body.get("frames", 100),
                    max_seconds=vision.max_run_seconds, clock=self.server.simulation_clock, chunk_bytes=vision.chunk_bytes,
                )
            finally:
                self.server.simulation_lock.release()
        except (ModelError, VisionConfigError, LatencyError) as error:
            _write_error(self, 400, str(error))
            return
        _write_json(self, 200, {**summary, "decisions": result["decisions"]})

    def _handle_latency_record(self) -> None:
        """Record the instants one frame passed through the stages: {"camera": name, "stamps": {stage: seconds}}."""
        try:
            body = read_json_object(self, LATENCY_BODY_BYTES)
            durations = self.server.latency.record(body.get("camera"), body.get("stamps"))  # type: ignore[union-attr]
        except (ValueError, LatencyError) as error:
            _write_error(self, 400, str(error))
            return
        _write_json(self, 200, {"recorded": True, "totalMs": durations["total"]})

    def _handle_read_code(self, params: dict[str, str]) -> None:
        """Read the DataMatrix codes of one raw frame: the frame travels as the body, exactly as for /validate-frame."""
        frame = self._read_frame(params)
        if frame is None:
            return
        spec, data = frame
        issues = [issue for issue in validate_frame(data, spec) if issue.kind != "uniform_buffer"]
        if issues:
            _write_json(self, 400, {"error": "the frame is not valid", "issues": [asdict(i) for i in issues]})
            return
        try:
            codes = decode_codes(data, spec, self.server.code_decoder)
        except DecoderUnavailable as error:
            _write_error(self, 503, str(error))
            return
        _write_json(self, 200, {"codes": codes, "count": len(codes)})

    def _handle_validate_frame(self, params: dict[str, str]) -> None:
        frame = self._read_frame(params)
        if frame is None:
            return
        spec, data = frame
        issues = validate_frame(data, spec)
        _write_json(self, 200, {
            "valid": not issues,
            "expectedBytes": spec.expected_bytes,
            "actualBytes": len(data),
            "issues": [asdict(i) for i in issues],
        })

    def _read_frame(self, params: dict[str, str]) -> tuple[FrameSpec, bytes] | None:
        """The frame spec of the query and the body of the request, or None after the error has been answered."""
        missing = {"width", "height"} - params.keys()
        if missing:
            _write_error(self, 400, f"missing required params: {sorted(missing)}")
            return None
        try:
            width = int(params["width"])
            height = int(params["height"])
            channels = int(params.get("channels", "3"))
        except ValueError as e:
            _write_error(self, 400, f"width/height/channels must be integers: {e}")
            return None

        # FrameSpec itself never raises (frozen dataclass, no __post_init__
        # validation) - a non-positive dimension is reported as a real
        # FrameValidationIssue by validate_frame() below, the same path
        # main.py's own validate-frame subcommand already relies on.
        spec = FrameSpec(width=width, height=height, channels=channels)

        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError as e:
            _write_error(self, 400, f"Content-Length must be an integer: {e}")
            return None
        # This used
        # to read a caller-controlled Content-Length with no upper bound at
        # all before this fix - a lying/oversized header could force
        # unbounded memory buffering. Unlike a JSON endpoint there is no one
        # fixed byte cap that makes sense here (an honest frame's size
        # varies with resolution) - the request's own declared width/
        # height/channels already say exactly how large it should ever
        # need to be, so that is the bound. One extra byte of slack is
        # enough to still report an oversized frame as `size_mismatch`
        # below instead of silently truncating it.
        # A spec that is non-positive or beyond the node's limits has no
        # honest body at all: refuse it before reading anything (a negative
        # width times a negative height gives a huge positive size).
        spec_is_sane = (
            0 < width <= MAX_DIMENSION and 0 < height <= MAX_DIMENSION and 0 < channels <= MAX_CHANNELS
        )
        if not spec_is_sane:
            _write_error(
                self, 400,
                f"width and height must be between 1 and {MAX_DIMENSION} and channels between 1 and {MAX_CHANNELS}",
            )
            return None
        max_acceptable = min(spec.expected_bytes + 1, MAX_FRAME_BYTES)
        if length < 0 or length > max_acceptable:
            # Same reasoning as HYDRA-UMC-ANOMALY-DETECTOR's own body cap:
            # draining a bounded amount of an over-limit request before
            # responding avoids a real ConnectionAbortedError race where
            # the client's own send() is still in flight when this handler
            # closes the connection.
            drain_cap = max_acceptable * 4
            if 0 <= length <= drain_cap:
                _read_exactly(self.rfile, length)
            _write_error(
                self, 400,
                f"request body must contain at most {max_acceptable} bytes "
                f"for a {width}x{height}x{channels} frame",
            )
            return None
        data = _read_exactly(self.rfile, length) if length > 0 else b""
        return spec, data


def _read_exactly(rfile, length: int, chunk: int = 1 << 20) -> bytes:
    """Reads `length` bytes in bounded chunks (stops early if the client closes)."""
    parts: list[bytes] = []
    remaining = length
    while remaining > 0:
        block = rfile.read(min(chunk, remaining))
        if not block:
            break
        parts.append(block)
        remaining -= len(block)
    return b"".join(parts)


class VisionNodeServer(BoundedThreadingHTTPServer):
    health_open: bool = False  # GET /health answers only when the operator opens it (health_route.py)
    identity_key: bytes | None = None  # the signing key of HYDRA-UMC-SERVER, when the operator turned the identity of the server on (server_identity.py)
    def __init__(self, address: tuple[str, int], workspace: Path, token: str = "", code_decoder=pylibdmtx_decoder, latency: LatencyRecorder | None = None, vision: VisionConfig | None = None, simulation_clock: Callable[[], float] = time.monotonic, stream_decoder: Callable = pillow_decoder) -> None:
        super().__init__(address, Handler)
        # the last answer of the model registry (registry_gate.py); None until it was asked
        self.model_gate: GateResult | None = None
        # when that answer was obtained, on a monotonic clock that tests replace
        self.model_gate_at = 0.0
        self.gate_clock: Callable[[], float] = time.monotonic
        self.gate_lock = threading.Lock()
        # what the registry answered to the report of the loaded model (registry_gate.report_loaded)
        self.model_report: dict = {"state": "off"}
        # turns a JPEG of the MJPEG stream into pixels (loopback.py); replaceable, so the route is tested without Pillow
        self.stream_decoder = stream_decoder
        # per-stage latency percentiles (latency.py); None (the default) leaves GET /latency and POST /latency/record answering 404
        self.latency = latency
        # simulated sources and model registry (vision_sim.py); None (the default) leaves GET /models, GET /sources, POST /models/select and POST /inference/simulate answering 404
        self.vision = vision
        # the detections of the last frame of the loopback pipeline (detections_board.py); None (the default) leaves GET /detections answering 404
        self.detections_board: DetectionsBoard | None = None
        if vision is not None and vision.loopback is not None and vision.loopback.detections_route_on:
            assert vision.loopback.detections_route is not None
            self.detections_board = DetectionsBoard(vision.loopback.detections_route.max_age_ms, accept_simulated=vision.loopback.detections_route.accept_simulated)
        # where the people are, for the safety zones (cell_people.py, simulation only); None (the default) leaves GET /cell-people answering 404
        self.cell_people: CellPeopleBoard | None = None
        if vision is not None and vision.loopback is not None and vision.loopback.cell_people_on:
            assert vision.loopback.cell_people is not None
            self.cell_people = CellPeopleBoard(vision.loopback.cell_people)
        # at most one POST /inference/simulate runs at a time; the clock that measures its time limit is replaceable for tests
        self.simulation_lock = threading.Lock()
        self.simulation_clock = simulation_clock
        # reads the DataMatrix codes of a frame (codes.py); replaceable, so the route is tested without the library
        self.code_decoder = code_decoder
        # empty means no token (loopback only; see access.py)
        self.token = token
        self.workspace = workspace

    def ask_registry(self) -> GateResult:
        """Ask the registry now, keep the answer with its instant and report the loaded model."""
        assert self.vision is not None and self.vision.registry is not None
        registry = self.vision.registry
        gate = resolve_model(registry)
        self.model_gate, self.model_gate_at = gate, self.gate_clock()
        self.model_report = report_loaded(registry, gate)
        return gate

    def refresh_model_gate(self) -> None:
        """Ask again when the kept answer is older than `refreshSeconds`: a "ready" is not good forever. Nothing is asked before the first question."""
        if self.model_gate is None or self.vision is None or self.vision.registry is None:
            return
        if self.gate_clock() - self.model_gate_at < self.vision.registry.refresh_seconds:
            return
        # one thread asks; the others wait for its answer instead of reading the expired one
        with self.gate_lock:
            if self.gate_clock() - self.model_gate_at >= self.vision.registry.refresh_seconds:
                self.ask_registry()

    def describe_gate(self) -> dict | None:
        """The last answer of the registry with its age, or None when it was never asked."""
        gate = self.model_gate
        if gate is None:
            return None
        return {**gate.describe(), "ageSeconds": max(0, int(self.gate_clock() - self.model_gate_at))}

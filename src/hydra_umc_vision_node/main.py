# =============================================================================
# HYDRA-UMC-VISION-NODE - entry point: src/hydra_umc_vision_node/main.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Entry point for HYDRA-UMC-VISION-NODE.

Bare invocation prints identity/version/role, unchanged from the
scaffolding stage. The real v0 work lives behind three subcommands:
`family-status` (a real readiness check of this node's four real
children, reading each sibling's own hydra-umc.project.json),
`pipeline-status` (the real, inspectable shape of this node's
perception pipeline plus real degraded-mode detection - which stages
can actually run given whatever camera/accelerator hardware is really
present), and `validate-frame` (real structural corruption checking of
a raw frame buffer). None of this is the real Hailo-8 runtime/gRPC
control API/child-supervision logic the README's own roadmap describes,
which this integration parent was never meant to run itself and which
needs real CM5+Hailo-8 hardware this environment does not have.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .access import bind_problem, load_token
from .api import VisionNodeServer
from .health_route import health_open_requested
from .server_identity import identity_key_from
from .latency import LatencyError, LatencyRecorder
from .family import check_family_status
from .live import DEFAULT_TIMEOUT_SECONDS, check_family_health
from .frame import FrameSpec, validate_frame
from .hardware import PipelineMode, configure_hardware, accelerator_available, active_stages, camera_available, determine_mode
from .pipeline import build_manifest, pipeline_status_dict
from .registry_gate import mode_allowed, resolve_model
from .vision_sim import VisionConfigError, load_vision_config

PROJECT_NAME = "HYDRA-UMC-VISION-NODE"
DIST_NAME = "hydra-umc-vision-node"
ROLE = (
    "High-speed perception edge AI node (Hailo-8 + CM5) - integration parent "
    "of Vision-Streamer, Detection-HEF, Safety-Zones and Visual-Servoing-API."
)

# This file lives at src/hydra_umc_vision_node/main.py - two parents up
# is this repo's own root, and one more level up is the workspace that
# holds it as a sibling of the other ecosystem repos.
_REPO_ROOT = Path(__file__).resolve().parents[2]
# An installed (non-editable) package lives in site-packages, where "two parents
# up" is meaningless, so HYDRA_UMC_WORKSPACE (set by the container image) wins.
_DEFAULT_WORKSPACE = Path(os.environ.get("HYDRA_UMC_WORKSPACE") or _REPO_ROOT.parent)


def get_version() -> str:
    """Read the running version from installed package metadata, which is
    sourced from pyproject.toml - the single place bump_version.py edits.

    Why not a hardcoded __version__ string here instead? Because that would
    give this project two places to keep in sync on every build (pyproject.toml
    AND this module) instead of one. Reading it back from the installed
    package metadata means bump_version.py only ever has to touch
    pyproject.toml, and this function can never drift out of sync with it."""
    try:
        return version(DIST_NAME)
    except PackageNotFoundError:
        return "0.0.0-dev (package not installed - run build.sh/build.bat first)"


def _print_identity() -> None:
    print(f"{PROJECT_NAME} v{get_version()}")
    print(ROLE)


def _run_family_status(workspace: Path, live: bool = False, host: str = "127.0.0.1", timeout: float = DEFAULT_TIMEOUT_SECONDS) -> int:
    statuses = check_family_status(workspace)
    print(f"Vision AI Node family status (workspace: {workspace}):")
    for status in statuses:
        if not status.present or status.manifest is None:
            print(f"  {status.name}: NOT FOUND")
            continue
        m = status.manifest
        print(f"  {status.name}: v{m.version}, maturity={m.maturity}, role={m.role}")

    if live:
        print(f"\nLive health (host {host}):")
        down = 0
        for health in check_family_health(statuses, host, timeout):
            if health.state == "up":
                print(f"  {health.name}: up, {health.latency_ms} ms, version {health.served_version or 'not reported'}")
            elif health.state == "no_service":
                print(f"  {health.name}: {health.detail}")
            else:
                down += 1
                print(f"  {health.name}: DOWN ({health.detail})")
        if down:
            print(f"\n{down} service(s) did not answer.")
            return 1

    missing = [status.name for status in statuses if not status.present]
    if missing:
        print(f"\n{len(missing)} of {len(statuses)} children not found: {', '.join(missing)}")
        return 1
    print(f"\nAll {len(statuses)} children present.")
    return 0


def _run_pipeline_status(vision_sim: str | None = None) -> int:
    vision = None
    if vision_sim is not None:
        try:
            vision = load_vision_config(vision_sim)
        except VisionConfigError as error:
            print(f"[vision-node] error: --vision-sim: {error}", file=sys.stderr)
            return 2
        configure_hardware(vision.hardware)
    manifest = build_manifest()
    camera = camera_available()
    accelerator = accelerator_available()
    registry = vision.registry if vision is not None else None
    gate = resolve_model(registry) if registry is not None and registry.enabled else None
    mode = determine_mode(camera, accelerator, mode_allowed(registry, gate))
    runnable, skipped = active_stages(manifest, mode)

    output = pipeline_status_dict(
        manifest, camera, accelerator, mode.value, [s.name for s in runnable], [s.name for s in skipped]
    )
    if gate is not None:
        output["modelGate"] = gate.describe()
    print(json.dumps(output, indent=2))

    return 0 if mode == PipelineMode.FULL else 1


def _run_validate_frame(path: Path, width: int, height: int, channels: int) -> int:
    try:
        data = path.read_bytes()
    except OSError as e:
        print(f"[vision-node] could not read {path}: {e}")
        return 2

    spec = FrameSpec(width=width, height=height, channels=channels)
    issues = validate_frame(data, spec)

    if not issues:
        print(f"Frame OK: {path} matches {width}x{height}x{channels} ({spec.expected_bytes} bytes)")
        return 0

    print(f"Frame INVALID: {path}")
    for issue in issues:
        print(f"  [{issue.kind}] {issue.detail}")
    return 1


def _run_serve(addr: str, port: int, workspace: Path, token_file: str | None = None, latency_window: int | None = None, vision_sim: str | None = None, health_open: bool = False, identity_key_file: str | None = None) -> int:
    try:
        token = load_token(token_file)
        identity_key = identity_key_from(identity_key_file)
    except ValueError as error:
        print(f"[vision-node] error: {error}", file=sys.stderr)
        return 2
    # with the identity of the SERVER on, no request is ever open, so an address that is not loopback does not need a token of its own
    problem = None if identity_key is not None else bind_problem(addr, token)
    if problem:
        print(f"[vision-node] error: {problem}", file=sys.stderr)
        return 2
    if not workspace.is_dir():
        print(f"[vision-node] warning: workspace {workspace} is not a directory - every child will report as missing", file=sys.stderr)
    recorder = None
    if latency_window is not None:
        try:
            recorder = LatencyRecorder(latency_window)
        except LatencyError as error:
            print(f"[vision-node] error: --latency-window: {error}", file=sys.stderr)
            return 2
    vision = None
    if vision_sim is not None:
        try:
            vision = load_vision_config(vision_sim)
        except VisionConfigError as error:
            print(f"[vision-node] error: --vision-sim: {error}", file=sys.stderr)
            return 2
    configure_hardware(vision.hardware if vision is not None else None)
    server = VisionNodeServer((addr, port), workspace, token, latency=recorder, vision=vision)
    server.identity_key = identity_key
    if vision is not None and vision.registry is not None and vision.registry.enabled:
        # at start the node asks the registry which model it would run, and only reaches the full mode when that model is ready
        gate = server.ask_registry()
        print(f"[vision-node] model registry: {gate.state} ({vision.registry.model_name} on {vision.registry.target_arch})")
    print(f"[vision-node] HTTP API listening on {addr}:{port} (workspace={workspace}; {'Bearer token required' if token else 'no token, loopback only'}{'; tokens of HYDRA-UMC-SERVER accepted, no request is open' if identity_key is not None else ''})")
    print("[vision-node] GET /family-status, GET /pipeline-status, POST /validate-frame, GET /stats")
    if vision is not None:
        print("[vision-node] SIMULATION ON (no camera, no inference): GET /models, GET /sources, POST /models/select, POST /inference/simulate")
        if vision.loopback is not None and vision.loopback.enabled:
            print("[vision-node] LOOPBACK ON (CPU detector, no Hailo): GET /loopback, POST /loopback/run")
        if vision.registry is not None and vision.registry.enabled:
            print("[vision-node] MODEL REGISTRY ON: GET /models/registry, POST /models/resolve")
    try:
        server.health_open = health_open_requested(health_open)
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        print("[vision-node] shutting down")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hydra-umc-vision-node", description=ROLE)
    subparsers = parser.add_subparsers(dest="command")

    family_parser = subparsers.add_parser(
        "family-status", help="Real readiness check of this node's four real children."
    )
    family_parser.add_argument(
        "--workspace",
        type=Path,
        default=_DEFAULT_WORKSPACE,
        help="Directory containing the sibling repo checkouts (default: this repo's own parent directory).",
    )

    family_parser.add_argument(
        "--live",
        action="store_true",
        help="Also ask each child that declares a service for its health (one short GET on the port its manifest names); off by default.",
    )
    family_parser.add_argument("--host", default="127.0.0.1", help="Host the children listen on for --live (default: loopback).")
    family_parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS, help="Seconds to wait for each child with --live.")

    pipeline_parser = subparsers.add_parser(
        "pipeline-status",
        help="Real pipeline manifest plus real degraded-mode detection for this node's actual hardware.",
    )
    pipeline_parser.add_argument("--vision-sim", default=None, metavar="FILE", help="take the hardware patterns and the model registry from this file, as serve does: the mode then needs the configured model to be ready")

    validate_frame_parser = subparsers.add_parser(
        "validate-frame", help="Real structural corruption check of a raw frame buffer file."
    )
    validate_frame_parser.add_argument("path", type=Path, help="Path to a raw frame buffer file.")
    validate_frame_parser.add_argument("--width", type=int, required=True)
    validate_frame_parser.add_argument("--height", type=int, required=True)
    validate_frame_parser.add_argument("--channels", type=int, default=3, help="Default: 3 (RGB).")

    serve_parser = subparsers.add_parser(
        "serve",
        help="Run family-status/pipeline-status/validate-frame as a JSON/HTTP API "
             "(GET /family-status, GET /pipeline-status, POST /validate-frame) - the "
             "exact same functions the CLI subcommands above already run.",
    )
    serve_parser.add_argument("--addr", default="127.0.0.1", help="address to bind the HTTP API to")
    serve_parser.add_argument("--health-open", action="store_true", help="answer GET /health (open to loopback, to other callers only with the bearer token); closed by default, or set HYDRA_UMC_VISION_NODE_HEALTH_OPEN=1")
    serve_parser.add_argument("--identity-key-file", default=None, help="file with the signing key of HYDRA-UMC-SERVER (its JWT_SECRET): a valid token of the SERVER is then accepted, and a request with no credential is refused even on loopback (off by default; or set HYDRA_UMC_VISION_NODE_IDENTITY_KEY_FILE)")
    serve_parser.add_argument("--port", type=int, default=8094, help="port for the HTTP API")
    serve_parser.add_argument("--token-file", default=None, help="file with the bearer token every request must present (or the HYDRA_UMC_VISION_NODE_TOKEN environment variable). Needed to bind an address that is not loopback.")
    serve_parser.add_argument("--latency-window", type=int, default=None, metavar="FRAMES", help="turn on GET /latency and POST /latency/record (off by default): the p50/p95 of every stage per camera over the last FRAMES frames, 1 to 10000")
    serve_parser.add_argument("--vision-sim", default=None, metavar="FILE", help="turn on the simulated capture and inference (off by default): a JSON file with the host capabilities, the model registry and the simulated sources; adds GET /models, GET /sources, POST /models/select and POST /inference/simulate. No camera and no real inference.")
    serve_parser.add_argument(
        "--workspace",
        type=Path,
        default=_DEFAULT_WORKSPACE,
        help="Default workspace for GET /family-status when it is not overridden per-request.",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "family-status":
        return _run_family_status(args.workspace, args.live, args.host, args.timeout)
    if args.command == "pipeline-status":
        return _run_pipeline_status(args.vision_sim)
    if args.command == "validate-frame":
        return _run_validate_frame(args.path, args.width, args.height, args.channels)
    if args.command == "serve":
        return _run_serve(args.addr, args.port, args.workspace, args.token_file, args.latency_window, args.vision_sim, health_open=args.health_open, identity_key_file=args.identity_key_file)

    _print_identity()
    return 0


if __name__ == "__main__":
    sys.exit(main())

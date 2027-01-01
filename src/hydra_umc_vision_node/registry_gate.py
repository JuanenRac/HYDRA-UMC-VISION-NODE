# =============================================================================
# HYDRA-UMC-VISION-NODE - src/hydra_umc_vision_node/registry_gate.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Choosing the model from the registry of DETECTION-HEF and refusing the full mode while it is not ready.

When the gate is on, the node asks the registry (`GET /registry/load?name=...&target_arch=...`) for the model it is configured to use, with the
architecture of the device written in the canonical form of the registry (the Hailo runtime reports `HAILO8`, the registry says `hailo8`). The
node reaches the full mode only when the registry answers `isReady: true`: a model that is missing, whose file does not match its checksum, that was
compiled for another chip, or a registry that does not answer, all keep the node out of it. The answer is remembered, with the identity of the model
(name, version, SHA-256, architecture) that DETECTION-HEF reports, so that the node can say which model it is going to run. It is ready only when that
entry has the configured name and architecture, and the server asks again once an answer is older than `refreshSeconds`. The bearer token of `tokenFile`
goes with the question, and a refused credential has its own state, "unauthorized".
"""
from __future__ import annotations

import http.client
import json
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import urlencode

from .models import NAME
from .netguard import EndpointError, parse_endpoint
from hydra_umc_vision_node.finite import is_finite

KNOWN_ARCHS = frozenset({"hailo8", "hailo8r", "hailo8l", "hailo15h", "hailo15m", "hailo15l", "hailo10h"})
MAX_ANSWER_BYTES = 64 * 1024
DEFAULT_TIMEOUT_SECONDS = 3.0
MAX_TIMEOUT_SECONDS = 60.0
DEFAULT_REFRESH_SECONDS = 30
MAX_REFRESH_SECONDS = 3600
_CONFIG_KEYS = {"enabled", "url", "allowRemote", "modelName", "targetArch", "task", "requireReady", "timeoutSeconds", "reportLoaded", "nodeName", "tokenFile", "refreshSeconds"}


class GateError(ValueError):
    """The configuration of the gate cannot be used."""


class TokenUnreadable(Exception):
    """The token file of the registry is configured and cannot be used."""


def _read_token(path: str) -> str:
    try:
        with open(path, encoding="utf-8-sig") as handle:  # a byte order mark is not part of the token
            token = handle.read(4096).strip()
    except (OSError, UnicodeDecodeError):
        raise TokenUnreadable from None
    if not token.isascii() or (token and not token.isprintable()):
        raise TokenUnreadable
    return token


def normalize_arch(text: object) -> str:
    """`HAILO8`, ` Hailo-8 ` and `hailo8` are the same chip: the canonical form is lower case without separators."""
    if not isinstance(text, str):
        raise GateError("targetArch must be a text")
    canonical = text.strip().lower().replace("-", "").replace("_", "")
    if canonical not in KNOWN_ARCHS:
        raise GateError(f"targetArch {text!r} is not a known Hailo architecture ({', '.join(sorted(KNOWN_ARCHS))})")
    return canonical


@dataclass(frozen=True)
class RegistryConfig:
    enabled: bool
    host: str
    port: int
    path: str
    model_name: str
    target_arch: str
    task: str | None
    require_ready: bool
    timeout_seconds: float
    report_loaded: bool = False
    node_name: str = "vision-node"
    token_file: str | None = None
    refresh_seconds: int = DEFAULT_REFRESH_SECONDS

    def describe(self) -> dict:
        return {"enabled": self.enabled, "url": f"http://{self.host}:{self.port}{self.path}", "modelName": self.model_name,
                "targetArch": self.target_arch, "task": self.task, "requireReady": self.require_ready, "timeoutSeconds": self.timeout_seconds,
                "reportLoaded": self.report_loaded, "nodeName": self.node_name, "tokenFile": bool(self.token_file),
                "refreshSeconds": self.refresh_seconds}


def parse_registry_config(config: object) -> RegistryConfig | None:
    """The optional `registry` block of the configuration. None when it is absent. `enabled` is false unless the block says true."""
    if config is None:
        return None
    if not isinstance(config, dict) or set(config) - _CONFIG_KEYS:
        raise GateError(f"registry is an object with the keys {sorted(_CONFIG_KEYS)}")
    enabled = config.get("enabled", False)
    require_ready = config.get("requireReady", True)
    allow_remote = config.get("allowRemote", False)
    report_loaded = config.get("reportLoaded", False)
    for key, value in (("enabled", enabled), ("requireReady", require_ready), ("allowRemote", allow_remote), ("reportLoaded", report_loaded)):
        if not isinstance(value, bool):
            raise GateError(f"registry.{key} must be true or false")
    try:
        endpoint = parse_endpoint(config.get("url"), allow_remote, "registry.url")
    except EndpointError as error:
        raise GateError(str(error)) from None
    name = config.get("modelName")
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise GateError("registry.modelName is 1 to 64 characters of letters, digits and _ . : -")
    task = config.get("task")
    if task is not None and (not isinstance(task, str) or not NAME.fullmatch(task)):
        raise GateError("registry.task is 1 to 64 characters of letters, digits and _ . : -")
    node_name = config.get("nodeName", "vision-node")
    if not isinstance(node_name, str) or not NAME.fullmatch(node_name):
        raise GateError("registry.nodeName is 1 to 64 characters of letters, digits and _ . : -")
    token_file = config.get("tokenFile")
    if token_file is not None and (not isinstance(token_file, str) or not token_file.strip()):
        raise GateError("registry.tokenFile is the path of a file that holds the bearer token")
    timeout = config.get("timeoutSeconds", DEFAULT_TIMEOUT_SECONDS)
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not is_finite(timeout) or not 0 < timeout <= MAX_TIMEOUT_SECONDS:
        raise GateError(f"registry.timeoutSeconds must be a number above 0 and at most {MAX_TIMEOUT_SECONDS:g}")
    refresh = config.get("refreshSeconds", DEFAULT_REFRESH_SECONDS)
    if isinstance(refresh, bool) or not isinstance(refresh, int) or not 1 <= refresh <= MAX_REFRESH_SECONDS:
        raise GateError(f"registry.refreshSeconds must be an integer from 1 to {MAX_REFRESH_SECONDS}")
    return RegistryConfig(enabled, endpoint.host, endpoint.port, endpoint.path.rstrip("/"), name, normalize_arch(config.get("targetArch")),
                          task, require_ready, float(timeout), report_loaded, node_name, token_file, refresh)


@dataclass(frozen=True)
class GateResult:
    """What the registry said the last time it was asked. `ready` is true only for an explicit `isReady: true`."""

    state: str  # "ready", "not_ready", "unreachable", "invalid_answer", "unauthorized"
    ready: bool
    outcome: str | None = None
    detail: str = ""
    model: dict | None = None  # name, version, sha256, hailo_arch of the entry the registry resolved

    def describe(self) -> dict:
        return {"state": self.state, "ready": self.ready, "outcome": self.outcome, "detail": self.detail, "model": self.model}


Fetch = Callable[[RegistryConfig, str], tuple[int, bytes]]


def http_fetch(config: RegistryConfig, target: str) -> tuple[int, bytes]:
    """One GET of `target` on the registry service. Redirects are not followed and the answer is read up to MAX_ANSWER_BYTES."""
    headers = {"Accept": "application/json"}
    token = _read_token(config.token_file) if config.token_file else ""
    if token:
        headers["Authorization"] = f"Bearer {token}"
    connection = http.client.HTTPConnection(config.host, config.port, timeout=config.timeout_seconds)
    try:
        connection.request("GET", target, headers=headers)
        response = connection.getresponse()
        return response.status, response.read(MAX_ANSWER_BYTES + 1)
    finally:
        connection.close()


def _model_of(entry: object) -> dict | None:
    if not isinstance(entry, dict):
        return None
    keys = ("name", "version", "sha256", "hailo_arch")
    if not all(isinstance(entry.get(k), str) for k in keys):
        return None
    return {k: entry[k] for k in keys}


def resolve_model(config: RegistryConfig, fetch: Fetch = http_fetch) -> GateResult:
    """Ask the registry whether the configured model can be loaded on the configured architecture. Never raises: any failure is a not-ready answer."""
    query = {"name": config.model_name, "target_arch": config.target_arch}
    if config.task:
        query["task"] = config.task
    target = f"{config.path}/registry/load?{urlencode(query)}"
    try:
        status, body = fetch(config, target)
    except TokenUnreadable:
        return GateResult("unauthorized", False, detail="the token file cannot be read")
    except (OSError, http.client.HTTPException) as error:
        return GateResult("unreachable", False, detail=type(error).__name__)
    if status in (401, 403):
        return GateResult("unauthorized", False, detail=f"HTTP {status}: the registry refused the credential")
    if len(body) > MAX_ANSWER_BYTES:
        return GateResult("invalid_answer", False, detail="the answer of the registry is too large")
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return GateResult("invalid_answer", False, detail=f"HTTP {status}: the answer is not JSON")
    if not isinstance(data, dict):
        return GateResult("invalid_answer", False, detail=f"HTTP {status}: the answer is not an object")
    if status != 200:
        message = data.get("error")
        return GateResult("not_ready", False, detail=f"HTTP {status}: {str(message)[:200] if message else 'the registry refused the request'}")
    ready = data.get("isReady")
    if not isinstance(ready, bool):
        return GateResult("invalid_answer", False, detail="the answer has no isReady")
    outcome = data.get("outcome") if isinstance(data.get("outcome"), str) else None
    detail = str(data.get("detail", ""))[:300]
    model = _model_of(data.get("entry"))
    if ready and not _is_the_asked_model(config, model):
        return GateResult("invalid_answer", False, outcome, "the entry of the answer is not the configured model for this architecture", model)
    return GateResult("ready" if ready else "not_ready", ready, outcome, detail, model)


def _is_the_asked_model(config: RegistryConfig, model: dict | None) -> bool:
    if model is None or model["name"] != config.model_name:
        return False
    try:
        return normalize_arch(model["hailo_arch"]) == config.target_arch
    except GateError:
        return False


def mode_allowed(config: RegistryConfig | None, result: GateResult | None) -> bool | None:
    """What to hand `determine_mode` as `model_ready`: None when the gate is off or does not require readiness (no extra condition)."""
    if config is None or not config.enabled or not config.require_ready:
        return None
    return bool(result is not None and result.ready)


Post = Callable[[RegistryConfig, str, bytes, str], tuple[int, bytes]]


def http_post(config: RegistryConfig, target: str, body: bytes, token: str) -> tuple[int, bytes]:
    """One POST of a JSON body to the registry service. Redirects are not followed and the answer is read up to MAX_ANSWER_BYTES."""
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    connection = http.client.HTTPConnection(config.host, config.port, timeout=config.timeout_seconds)
    try:
        connection.request("POST", target, body=body, headers=headers)
        response = connection.getresponse()
        return response.status, response.read(MAX_ANSWER_BYTES + 1)
    finally:
        connection.close()


def report_loaded(config: RegistryConfig, result: GateResult | None, post: Post = http_post) -> dict:
    """Tell DETECTION-HEF which model this node has resolved (`POST /models/loaded`) and keep its verdict.

    Only with `reportLoaded: true` and only when the registry resolved a model. The token is read from `tokenFile` at the moment of the report and is never
    kept, logged or returned. Never raises: any failure is a state, and a refused or failed report changes nothing about the mode of the node.
    """
    if not config.report_loaded:
        return {"state": "off"}
    if result is None or result.model is None:
        return {"state": "skipped", "detail": "the registry did not resolve a model"}
    token = ""
    if config.token_file:
        try:
            with open(config.token_file, encoding="utf-8-sig") as handle:  # a byte order mark is not part of the token
                token = handle.read(4096).strip()
        except (OSError, UnicodeDecodeError):
            return {"state": "token_unreadable"}
    model = result.model
    body = json.dumps({"node": config.node_name, "model_name": model["name"], "model_version": model["version"],
                       "model_sha256": model["sha256"], "hailo_arch": model["hailo_arch"]}).encode("utf-8")
    try:
        status, answer = post(config, f"{config.path}/models/loaded", body, token)
    except (OSError, http.client.HTTPException) as error:
        return {"state": "unreachable", "detail": type(error).__name__}
    if len(answer) > MAX_ANSWER_BYTES:
        return {"state": "invalid_answer", "detail": "the answer of the registry is too large"}
    try:
        data = json.loads(answer.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return {"state": "invalid_answer", "detail": f"HTTP {status}: the answer is not JSON"}
    if status != 200 or not isinstance(data, dict):
        message = data.get("error") if isinstance(data, dict) else None
        return {"state": "refused", "detail": f"HTTP {status}: {str(message)[:200] if message else 'the registry refused the report'}"}
    verdict = data.get("verdict")
    return {"state": "reported", "verdict": verdict if isinstance(verdict, str) else None}

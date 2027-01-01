# Changelog

## [Unreleased]

### Fixed

- **`docker compose up` starts the video and the servoing services:** `vision-streamer` and `visual-servoing-api` listen off loopback and refuse to start without a token, which the compose file never gave them. It now asks for `HYDRA_UMC_VISION_STREAMER_TOKEN` and `HYDRA_UMC_VISUAL_SERVOING_TOKEN`, restarts the children and checks their health.
- **`GET /detections` no longer passes simulated data off as the camera:** a run over a configured source does not reach the route unless `detectionsRoute.acceptSimulated` is true (off by default), and every answer names the source and the evidence in `X-Detections-Source` and `X-Detections-Evidence`.
- **A camera that was never seen, or stopped, is no longer an empty cell:** `GET /detections` answers `503` with `state` `never` or `stale`; `200` with an empty list means a fresh frame showed nothing.
- **A frame stamped in the future no longer stays on as just taken:** more than one second ahead of the clock it is refused and the board is emptied.
- **The model registry is asked with its token:** the bearer of `registry.tokenFile` now goes with `GET /registry/load`, and a refused credential is reported as `unauthorized`.
- **"Model ready" expires:** the registry is asked again once the answer is older than `registry.refreshSeconds` (30 by default), the answer carries `ageSeconds`, and `ready` needs an entry with the configured name and architecture. `pipeline-status --vision-sim FILE` consults the registry too.
- **A `/dev/video*` node is a camera only if it captures video:** the driver is asked for its capabilities, so image processors and codecs no longer count.
- **A stream that stops in the middle of a picture is answered with `503`** instead of a closed connection, and so is a capture instant that is not a time.
- **The latency counts the age of a frame:** the `capture` instant of the reference pipeline is the one the camera announced, and `GET /latency` says how long ago each camera last recorded (`lastRecordedAgoMs`).

### Added

- `loopback.streamer.tokenFile`: the bearer token of the video stream, read at each request and never shown.

## [0.2.8] - Command line screenshot and shared checks

### Added

- A screenshot of the command line in the README, in the eight languages, from a real run with made-up sample data.

### Changed

- The README files in the eight languages state the current number of automated tests, 727.
- The identity module is the current shared copy.
- The headers of the host guard are typed, so the type check passes.
- The lock of the shared tools records the current text of `tools/status_lights.py` and `tools/universal_readme_check.py`.
- The name and e-mail of the author are now in the file headers.

## [0.2.7] - Where the camera sees people, for the safety zones, and no scheduled workflows

- **The shared project tool is refreshed:** `doctor` counts a CHANGELOG note written right under the version heading, and the ecosystem release check reports a clear problem when `repositories` is not a list.
- **The README is regenerated from its source:** the iOS app is listed as SwiftUI in the related repositories, in the eight languages.

- **The shared tool lock no longer names the removed workflow:** `tools/shared_tools.lock.json` drops `dashboard-dispatch.yml`, which is not part of the repository any more.

- **No workflow runs on a timer any more:** the scheduled triggers (and the notice sent to the central dashboard, where there was one) are removed, so GitHub Actions only works on the software of this repository when it changes or when a person starts it.

- **No path into a user profile in the changelog:** the notes of an earlier version quoted the workspace folder of one computer; they now say `<workspace-root>` or describe it.

- **`GET /cell-people` says where the people the camera sees are, for the safety zones (`src/hydra_umc_vision_node/cell_people.py`, `loopback.cellPeople`, off by default, simulation only):** positions in meters in the frame of the zones (the `CellPositions` contract of the SDK, always `"evidence": "simulator"`) from a model of a camera that looks straight down, each person as an upright column that covers the doubt about the height of what the camera sees. It answers an `error`, never an empty cell, without a picture or with an old one, without a calibration or with an expired one, when a reference mark of the floor is not where it should be (covered, dark or moved camera), when something may be a person, when a person is cut by the edge of the picture or when the list of detections is full. `tools/cell_people_sim.py` plays those cases with a simulated detector and checks the chain up to the verdict of HYDRA-UMC-SAFETY-ZONES. No real camera or person detector has been used; it is not a certified safety function and replaces no physical stop.

## [0.2.6] - Hardening and fixes

- **A web page can no longer use this service through the browser of its own machine:** with no token configured, a page opened on the same computer could point its domain at 127.0.0.1 (DNS rebinding) and read from and post to the API. While the service listens on loopback with no token, a request whose `Host` or `Origin` header does not name this machine now gets `421`; `HYDRA_UMC_VISION_NODE_ALLOWED_HOSTS` lists other names to accept (comma separated). A service with a token is not affected.

- **A number too large for a float is refused instead of failing with an overflow:** every check of a finite number now goes through one helper, and a test keeps `math.isfinite` from being called anywhere else in the package.

- **The coverage floor of the tests follows the measured value:** it goes from 93 to 96 percent, so a drop in the coverage of the tests is caught by the CI.

- **`GET /detections` answers what the last frame found, with the age of each detection (`src/hydra_umc_vision_node/detections_board.py`, `loopback.detectionsRoute` of the simulation file, off by default):** `{"detections": [{"label", "confidence", "age_ms"}]}`, strongest first, from the newest frame of the loopback pipeline; detections older than `maxAgeMs` (2000 by default) are not listed. Without the block the route answers 404 like any other that does not exist. Written and tested in simulation; no camera and no accelerator.

## [0.2.5] - Token and password files saved with a byte order mark are read

- **Token and password files saved with a byte order mark are read:** a file written by an editor of Windows as "UTF-8 with BOM" kept the mark in front of the secret, so the credential was refused or could not be sent in a header. The mark is dropped now; a file in another encoding (UTF-16) is refused with a clear message. The same holds for the identity key file of the server (shared module of the SDK).
- **The folder that is checked for `?workspace=` is the folder that is used:** the request path is resolved once, tested against the workspace of the server and then used as resolved, so a link that changes between the check and the use cannot lead outside it.

## [0.2.4]

- **The pose stage has a source of data in simulation (`src/hydra_umc_vision_node/pose.py`, the `pose` block of `loopback` in the `--vision-sim` file, off by default):** with the block on, each frame of `POST /loopback/run` also answers a validated `PoseEstimate` next to its `DetectionFrame`, and the summary counts the poses. The source is a pinhole camera that looks straight down at a flat work surface: the intrinsics, the picture they were calibrated on, the distance to the surface and the minimum score are all in the file, the centre of each box is taken along its ray to the surface, a frame of another size is scaled to the calibration, and a detection under the minimum score or with its centre outside the picture gets no estimate. The orientation is the identity because a box carries none. It is tested on the host (the geometry, the refusals of the block, the messages against the contract and the route); there is no depth sensor behind it, and what a real camera and a real work surface give is for the bench.

- **The SDK pin and the shared tools are up to date:** the SDK dependency names the newest release tag, and the shared tools are the canonical copies again.
- **`PoseEstimate`, the third stage of the pipeline contract:** `contract.py` checks and builds the message that carries the pose in meters of some of the detections of a frame (`validate_pose_estimate`, `build_pose_estimate`, `check_estimates_match_detections`), with the rules of the SDK and a test that compares them with the SDK when it is at hand. A detection whose pose could not be found has no estimate; a pose is never made up.
- **The Windows build script counts its steps like the shell script:** `build.bat` numbers its five steps `[1/5]` to `[5/5]` instead of announcing three and printing unnumbered titles.
- **The coverage of the tests is measured on every change:** the workflow "Coverage floor" runs the whole suite under line and branch coverage and fails when it falls under 93 %.
- **The health route, the shared HTTP helpers, the metrics text, the addresses the node may call and the loopback block are tested at their edges:** `tests/test_health_route_edges.py` (closed, open on loopback, the bearer token away from this machine, the identity of the server, the flag and the environment), `tests/test_http_common_edges.py`, `tests/test_service_metrics_edges.py` and `tests/test_netguard_and_loopback_edges.py` (every address that is refused and why, the remote switch, every key of the loopback block that is wrong, the boundary of the stream).

- **The compose map gives the zone service what it now requires, and the servoing service the token to ask it:** `safety-zones` mounts the zones file of the cell (`HYDRA_UMC_ZONES_FILE`, read-only) and takes `SAFETY_ZONES_TOKEN` from `HYDRA_UMC_SAFETY_ZONES_TOKEN`; `visual-servoing-api` asks it at `http://safety-zones:8108` with the same token. Both variables are required and the file fails with a clear message when one is missing, so nothing starts with the zone service open on `0.0.0.0` or with zones brought by the caller. The compose workflow sets placeholders for them.
All notable changes to this project are documented here.

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.

## [0.2.3] - **README: the platform statement:** a note says that where the README speaks of the CM5 it means the pilot bench that runs today, and that the target platform of HYDRA-UMC, an NVIDIA Jetson Orin NX 16 GB, is a design that has not been built or tested.
- The command line and the shared HTTP helpers are tested: `tests/test_main_commands.py` (12 tests) calls `main()` in the same process (the family status with and without the live check, `pipeline-status` by mode, the frame check, every refusal of `serve` before

- **The command line and the shared HTTP helpers are tested:** `tests/test_main_commands.py` (12 tests) calls `main()` in the same process (the family status with and without the live check, `pipeline-status` by mode, the frame check, every refusal of `serve` before the port is bound, and the start with the simulation, the loopback and the model registry on or off) and `tests/test_http_common.py` (17 tests) checks the body reader (absent, too large, drained, cut short, not JSON, NaN), the query reader, the bearer comparison, the 401 answer, the thread limit and the server that answers 503 to the request it has no thread for. Coverage of `main.py` 79 to 99 % and of `http_common.py` 71 to 98 %.
- **The identity of the server is tested at its edges:** `tests/test_server_identity_edges.py` (60 tests) checks every reason a token is refused (shape, header, algorithm, signature, expiry, claims), the key files, the choice of key by flag or environment, the decision of `accepts` for each method and role, and the probe and its command line against a small local service. Line coverage of `server_identity.py` goes from 63 % to 98 %.

- **The compose map is built and the node probed in CI, and the map now sets the token the node requires:** the compose workflow clones the four children, builds every image and starts the node alone to read `GET /stats` (advisory job). The first run showed that the map bound the node to `0.0.0.0` without a token, so the container refused to start; `docker-compose.yml` now takes `HYDRA_UMC_VISION_NODE_TOKEN` from the environment and fails with a clear message when it is missing.
- **A fake camera and fake device nodes exercise the node without hardware:** `tests/test_fake_camera_and_accelerator.py` registers a camera as a kind of source (a square that moves a known step per frame) and checks that the boxes of the loopback detector follow it frame by frame and validate against the contract; device nodes made of files drive the real detection of the mode (full, no camera, no accelerator, nothing, model not ready) and the choice of the stages that run, including a second camera and a second accelerator found by the pattern. Also in the simulation bench. Simulator evidence only; no real camera or accelerator was used.
- **The build test of the repository compiles only on CI or when allowed:** for the stacks that compile (`rust`, `go`, `android`, `flutter`, `firmware-c`), `tools/build_test.py` prints `BUILD_TEST=SKIPPED` with exit status 2 on a plain PC, never a pass; `ALLOW_LOCAL_BUILD=1` allows it and a CI runner always may. The `python` and `node` stacks are not locked.

## [0.2.2] - With the identity of HYDRA-UMC-SERVER on, nothing is open: the health path of the service and GET /health ask for an identity too, and a token of the server whose expiry is not a finite number, or that was issued in the... (and 3 more changes)

- **With the identity of HYDRA-UMC-SERVER on, nothing is open:** the health path of the service and `GET /health` ask for an identity too, and a token of the server whose expiry is not a finite number, or that was issued in the future, is refused. `python -m hydra_umc_vision_node.server_identity probe --port PORT --key-file FILE` is the probe of a container: it signs a short-lived token of its own with the key file. Without the switch nothing changes.

- **The identity of HYDRA-UMC-SERVER, off by default (`serve --identity-key-file FILE`, or `HYDRA_UMC_VISION_NODE_IDENTITY_KEY_FILE`):** the service verifies the signed token (HS256 JWT with `exp`, `username` and `role`) that the server issues at login and accepts it next to its own token. A viewer may read but not change, a request with no credential is refused even on loopback, and an address that is not loopback no longer needs a token of the service. The key is the signing key of the server, read from a file that only the group of the service may read, at least 32 characters; without the switch nothing changes. `server_identity.py` is the canonical copy of the SDK. 2 tests.

- **Hardware detection finds every camera and accelerator, and only real device nodes count:** the probes look for glob patterns (`/dev/video*`, `/dev/hailo*`) instead of the single nodes `/dev/video0` and `/dev/hailo0`, so a second camera or accelerator is found; a path counts only when it is a readable character device (a leftover regular file or a node the service may not read is no hardware). The `--vision-sim` file takes an optional `hardware` block (`cameraDevices`, `acceleratorDevices`: lists of 1 to 16 paths or patterns) that replaces the defaults; anything else refuses the file. 3 tests; not tried with real devices.
- **The manifest declares the uniform `GET /health` route and the live check falls back to `/stats`:** `service.health_path` is `/health` now. A service keeps that route closed (404) until its own switch opens it, so the live health check of the family retries `/stats` after a 404 on `/health`; any other answer stands as it is.

## [0.2.1] - The node can report the model it loaded to the detection service, the shared HTTP module bounds the requests of its API and a health route is available behind a switch that is closed by default

- **A uniform `GET /health`, closed by default:** `serve --health-open` (or `HYDRA_UMC_VISION_NODE_HEALTH_OPEN=1`) makes the service answer `GET /health` with `{"status": "ok", "service": ..., "version": ...}`, the same body in every service of the family, so a watchdog reads the health of any of them the same way. Without the switch the route answers `404` like a route that does not exist. A caller that is not on loopback must present the bearer token of the service (a service started without a token never answers one). The body carries no path, configuration or secret; the health path the manifest declares does not change.

- **The HTTP helpers are the shared ones of the family:** the node now uses the canonical `http_common.py` of HYDRA-UMC-SDK (copied byte for byte) for its JSON answers, query string, JSON bodies and the threading server. The body of `POST /latency/record` was read without checking that the declared length was a number or above the limit of its sibling routes; both routes now refuse a length that is not a number, negative or above the limit (an oversized body is drained in small pieces), and a body that is not a JSON object. The server answers `503` with `Retry-After` instead of starting another thread once 32 requests are being handled. 2 tests.
- **The node tells the registry which model it has loaded (off by default):** the `registry` block takes `reportLoaded` (false unless it says true), `nodeName` (default `vision-node`) and `tokenFile` (a file that holds the bearer token, read at the moment of the report and never kept, logged or returned). Once the registry resolves a model, at start and on `POST /models/resolve` the node sends its identity (name, version, SHA-256, architecture) to `POST /models/loaded` of DETECTION-HEF and keeps the verdict (`current`, `outdated`, `unknown_model`, `sha256_mismatch`, `arch_mismatch`, `io_contract_changed`), shown as `report` in `GET /models/registry` and in the answer of `POST /models/resolve`. A report that is refused or fails changes nothing about the mode of the node. 5 tests, one of them against a real HTTP exchange; not tried against the real service of DETECTION-HEF.

## [0.2.0] - A reference pipeline loopback without a Hailo accelerator, the data contract of the pipeline, a model that comes from the registry with the full mode waiting for it, and GET /metrics

- **Reference pipeline "loopback" without a Hailo accelerator (off by default):** the `--vision-sim` file takes a `loopback` block (`enabled: false` unless it says true) and, once on, `POST /loopback/run` with `{"source": name}` or `{"stream": true}` and `frames` (1 to 100) runs capture, detect and publish on the CPU. The frames come from a configured simulated source or from the MJPEG stream of VISION-STREAMER (`loopback.streamer.url`, loopback address unless `allowRemote` is true; the identity, session and capture instant the stream announces are kept; Pillow is imported on first use and, without it, the route answers `503`). The detector is a trivial brightness-threshold one (`loopback.detector`: `threshold`, `cell`, `minCells`, `maxDetections`, `label`) and claims no precision. Every frame produces a `FrameMeta` and a `DetectionFrame` of the pipeline contract, the second with the identity of the detector (name, version, a SHA-256 of its settings, `cpu`, pipeline version) attached, and the stage instants go to the latency module. `GET /loopback` shows the configuration. Tested with a fake streamer and a fake decoder; not tried against a real camera.
- **The data contract of the pipeline:** `contract.py` writes and checks `FrameMeta` and `DetectionFrame` as the SDK publishes them (closed objects, ids of 1 to 64 safe characters, RFC 3339 capture instants, boxes by corners with the origin at the top left, `pixel` or `normalized` units, the five fields of the compatibility record as the model identity) with the standard library only, plus `box_to_pixels`; a test compares its constants and rules with the SDK checkout when it sits next to this repository.
- **The model comes from the registry, and the full mode waits for it (off by default):** the `--vision-sim` file takes a `registry` block (`enabled: false` unless it says true) naming the DETECTION-HEF service, the model and the target architecture (`HAILO8`, `hailo8` and ` Hailo-8 ` are the same chip). At start and on `POST /models/resolve` the node asks `GET /registry/load` and keeps the answer and the identity of the model the registry resolved; with `requireReady` (true by default) `GET /pipeline-status` reaches `full` only when the registry says `isReady: true`, and answers `degraded_model_not_ready` (inference skipped) when the model is missing, does not match its checksum, was compiled for another chip, or the registry does not answer. `GET /models/registry` shows the configuration and the last answer.
- **`GET /metrics` in the text format of Prometheus:** the version, the uptime, the responses by class of status (2xx to 5xx) and the health, the aggregate of the checks of the service; only numbers about the service, never a path, an address, a token or a body. Behind the bearer token when the service has one. The code is the canonical `service_metrics.py` of HYDRA-UMC-SDK, copied byte for byte. 4 tests against a real server.

## [0.1.9] - The time limit of a simulation is checked inside each frame, in chunks that the configuration sets

- **The time limit of a simulation run is checked inside a frame:** a frame is now produced in pieces (`limits.chunkBytes` of the `--vision-sim` file, 256 KiB by default, 1024 bytes to 4 MiB; anything else refuses the file) and the clock is read between two pieces, so a run overshoots `limits.maxRunSeconds` by one piece instead of a whole frame. A frame cut in the middle is dropped (never recorded, never counted); when the limit comes before the first frame is complete the answer is `frames: 0`, `totalMs: null` and `truncated: true`. A frame that fits in one piece is never interrupted and the bytes of a frame do not depend on the piece size. Custom sources that only take `limit` keep working and are checked between frames.

## [0.1.8] - Simulated capture and model selection, latency per stage, a time limit for the simulation and a compose file checked in the CI, all off by default

- **`POST /inference/simulate` has a time limit and runs one at a time:** the `--vision-sim` file takes an optional `limits.maxRunSeconds` (10 s by default; zero, negative, non-finite or non-numeric values refuse the whole file). When a run reaches it the loop stops between two frames and the response is the partial summary marked `truncated: true` with `requestedFrames` and `truncatedReason`; a complete run answers `truncated: false`. Only one simulation runs at a time (a second one answers `409`), so a long run never stacks handler threads, and the other routes keep answering. Tested with an injected clock and with parallel load.

- **Simulated capture and model selection (off by default, no real inference and no real camera):** `serve --vision-sim FILE` reads the host capabilities (the devices it offers, in order of preference), a registry of models (format, input size, precision, device `cpu` or `hailo`) and simulated frame sources (a deterministic synthetic generator and a folder of raw or PGM/PPM frames), and adds `GET /models`, `GET /sources`, `POST /models/select` and `POST /inference/simulate`; without the option they answer 404. The best model is chosen deterministically from what the file declares, never one whose device is not available, with the reason for the choice and for every discard; the simulation runs frames through a fake model on a virtual clock and records the stage instants in the latency module (`--latency-window` is needed). Inputs are bounded (request bodies of 4096 bytes, 1000 frames per run, 4 MiB per frame, 64 models, 16 sources) and a malformed file or request is refused.

- **Latency per stage (off by default):** `serve --latency-window FRAMES` (1 to 10000) turns on `POST /latency/record`, which takes `{"camera": name, "stamps": {stage: seconds}}` (the instants a frame passed through `capture`, `preprocess`, `inference`, `postprocess` and `publish` on one clock; a skipped stage is measured from the one before), and `GET /latency`, which answers the p50, the p95, the worst case and the count of each stage and of the whole path per camera over the last FRAMES frames. At most 64 cameras are tracked; both routes answer 404 while the switch is off.

- **The compose file is checked in the CI with Docker:** a workflow resolves `docker-compose.yml` with `docker compose config`, besides the check of the tests that runs without Docker.
- **`docker-compose.yml` is checked by the tests without Docker:** it must parse, every service must say where its image comes from, a dependency must name a service of the file, a build context that exists must hold a Dockerfile, and healthchecks and published ports must be well formed (PyYAML joins the development extras).
- **One naming for `pipeline-status`:** the command line and `GET /pipeline-status` answer with the same camelCase names (`cameraPresent`, `acceleratorPresent`, `runnableStages`, `skippedStages`, and `requiresCamera` / `requiresAccelerator` in each stage of the manifest). The snake_case names the command line used before stay as aliases with the same values for one release cycle.

## [0.1.7] - Frame specs with pixel format and stride, a frozen-frame watcher and a live family status

- **Frame specs with a pixel format and a stride, and a frozen-frame watcher:** `FrameSpec` may name a `pixel_format` (`GRAY`, `RGB`, `BGR`, `RGBA`, `BGRA`, `YUYV`, `NV12`) and a row `stride`, and the expected size follows them; an impossible combination (unknown format, odd width for `YUYV`, a stride smaller than a row) is reported as `invalid_spec`. A spec without them behaves as before. `FrozenFrameWatcher` flags a sensor that keeps returning byte-for-byte the same frame (`frozen_frame`), which a uniform-buffer check does not catch.
- **`family-status --live` asks the children for their health:** besides reading the manifests, every child that declares a service (port and health path in its manifest) is asked once with a short timeout, on loopback unless `--host` says otherwise; the command prints the latency and the version each service reports and fails when one does not answer. Only the port and path of the manifest are used, redirects are not followed and the answer is read up to a limit. Off by default.

- **README in the universal layout:** the README and its seven translations follow the layout that the four families share (22 sections in a fixed order), with an architecture picture and a repository-structure picture drawn from `docs/architecture.json` and `docs/structure.json`; the CI validator checks both pictures and the file tree.

- **The layout of the README is checked in the CI:** the validator runs `tools/universal_readme_check.py` and lists, as a warning, what differs from the universal layout of the README.
- The README in the eight languages describes the build scripts as they are: `build.sh` prints `Build complete.` and uses `python3`, `build.bat` prints `== Build OK ==` and uses `python`, and the local virtual environment is in the root of the repository, not under `build/`.

## [0.1.6] - Reading the code of a board and optional Bearer token for the HTTP API

- **Reading the code of a board.** `POST /read-code?width=W&height=H&channels=N` takes one raw frame as the body (like `/validate-frame`, with the same size limits, and with the token when there is one) and returns the DataMatrix codes in it as `{"codes": [...], "count": N}`, for the pick-and-place bridge that compares the code on a board with the board of its job. The decoder is `pylibdmtx`, an optional dependency imported on first use: without it the route answers `503` and says what to install, and the rest of the API is unaffected. A code is bounded (printable ASCII, at most 256 characters, at most 16 codes per frame) and a blank frame is read like any other. The reading of the frame body is shared by both routes. Tested with a fake decoder; not tried on a real label.
- The package description says that `os/` and `models/` are reserved and populated at deployment, not versioned here, like the READMEs already do (it said the project carries them).
- **Optional Bearer token for the HTTP API.** `serve --token-file FILE` (or `HYDRA_UMC_VISION_NODE_TOKEN`, at least 16 characters) makes every request carry `Authorization: Bearer <token>` (constant-time comparison); only `GET /stats`, the health path of the manifest, stays open. On loopback no token is needed; any other address is refused at start without one.
- The manifest declares the health route of the service (`/stats`), so the service registry, the ecosystem status of the server and the watchdog know where to probe it.
- Building no longer changes the version; raising it is the explicit `bump` command (`python tools/hydra_project_tool.py bump`). The build scripts only report the version they built, and CI fails if a build script runs a bump.
- The build and run scripts use the Python of the `.venv` directly instead of an activate script, and create the venv with the `py` launcher when there is one; CI fails if a script activates a venv.
- The banner follows the animated style of the ecosystem banners, with the name, the kind and the technologies of the project.
- Added `tools/hydra_project_tool.py`: the same `validate`, `test`, `version`, `status` and `bump` commands in every repository. The checks run with `HYDRA_UMC_CI=1` and fail if the version changes; only `bump` changes it.

## [0.1.5]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.
- The licence is written as GPL-3.0-or-later in every header and in the package metadata.

## [0.1.4]

- Build version synchronized with `hydra-umc.project.json` and the repository-native version source.
- Every SPDX identifier, file header, the package metadata, the service units and the README licence line now say GPL-3.0-or-later consistently (the LICENSE file keeps the full GPL-3.0 text).

## [0.1.3] - Maturity lowered to functional, strict sibling-manifest fields

- Maturity is functional: the code, tests and documentation are in place, but nothing here has been verified on real hardware yet, so the manifest no longer claims the established level.
- **`api.py`'s `POST /validate-frame` no longer trusts a caller-controlled
  `Content-Length` with no upper bound** - found on code review. Unlike the sibling JSON endpoints this fix
  landed on elsewhere (HYDRA-UMC-ANOMALY-DETECTOR and others), there is no
  one fixed byte cap that makes sense for a raw frame buffer, since an
  honest frame's size varies with resolution - the request's own declared
  `width`/`height`/`channels` already say exactly how large it should ever
  need to be, so that is the bound instead. An over-limit request is
  drained before the clean 400 is sent, avoiding a real
  `ConnectionAbortedError` race where the client's own send() is still in
  flight when the handler closes the connection. New end-to-end regression
  test against a live server.
- **`.github/workflows/ci.yml`** - the real `tests/` pytest suite is now
  actually installed and run in CI, matching the fix already landed in
  sibling repos (e.g. HYDRA-UMC-SAFETY-ZONES, HYDRA-UMC-SEMANTIC-PLANNER).
  This repo's own baseline workflow only ever compile-checked
  (`py_compile`) `.py` files - it never ran `pytest`, so a regression in
  `tests/` could be merged without CI ever failing. CI-only fix, no
  runtime code changed.
- The family manifest reader now accepts only non-empty text values for
  `name`, `version`, `maturity` and `role`. Invalid JSON types no longer get
  silently coerced into strings and represented as a real child contract.

## [0.1.2] - Hardware probes under systemd, bounded frame validation, confined workspace

- **Hardware probes work under systemd:** the unit used `PrivateDevices=true`, which hides `/dev/video0` and `/dev/hailo0`, so on the real board `pipeline-status` always answered "degraded". The unit now keeps the real `/dev` and limits devices with `DevicePolicy=closed` and explicit `DeviceAllow` rules.
- **Frame validation can no longer exhaust memory:** the body limit came from client-supplied dimensions (two negative sizes gave a huge positive one). Dimensions are checked first (at most 8192x8192x4), the body is capped at 64 MiB and read in chunks.
- **`?workspace=` is confined:** a request may only look inside the workspace the server was started with.
- **Container workspace:** the image reads `HYDRA_UMC_WORKSPACE` (an installed package cannot derive it from its own path), and `serve` warns when the folder does not exist.
- **Compose map corrected:** it now publishes the real ports (8094, 8100, 8116) instead of unused gRPC ports, no longer mounts a `registry.json` that does not exist, mounts the sibling checkouts read-only, uses `latest` image tags and drops the obsolete `version` key.
- **Tests:** the pipeline test no longer depends on the machine having (or lacking) a camera, and new tests cover the bounds, the confined workspace and the unit file (66 tests).
- **Docs:** the gRPC badge is marked as planned, the contributing guide describes the real stack, and the README (all languages) documents the new limits.

## [0.1.1] - Idle connections dropped, accurate compose docs, Portuguese README

- **Idle connections are dropped:** the HTTP handler had no connection timeout, so a client that opened a connection and sent nothing held a handler thread forever. A silent client is now dropped after 15 seconds; the limit covers socket I/O only, never the time a check takes.
- **Tests:** a new test covers the dropped idle connection (61 tests).
- **Docs:** the README no longer says the four children ship no `Dockerfile` (they all do, and the compose file builds from them); it now says plainly that the stack has never been built or run with Docker. The test counts and the sample version line are corrected, and a README in Portuguese (`README_por.md`) joins the other translations.

## [0.1.0] - Compatibility record

- Added a compatibility record (model name, version and SHA-256, Hailo architecture, pipeline version) that round-trips through JSON and reports every reason it does not fit the node using it: architecture, pipeline version and, when given, the registry's recorded digest.

## [0.0.9] - This repo's own Dockerfile, plus real resource limits and a healthcheck for it

`docker-compose.yml`'s own `vision-node` service declared `build: .`, but this repo never actually had
a `Dockerfile` at its root - its own header comment already named this as the one remaining real gap
after all 4 children gained their own. New `Dockerfile` mirrors the real `--addr`/`--port` (8094) the
CM5 systemd unit already runs, non-root. Also added a real `mem_limit` (mirroring the same unit's own
`MemoryMax`) and a `healthcheck` against the real, already-existing `GET /stats` route.

## [0.0.8] - No more personal absolute paths in public docs

- `docs/CLI_REFERENCE.md`'s own real captured CLI/HTTP output examples
  named this machine's real local checkout path outright
  (a path into a user profile) - replaced with `<workspace-root>`
  throughout, keeping every example's actual output format unchanged.

## [0.0.7]

- **`docker-compose.yml` updated: all 4 children now have a real
  Dockerfile of their own** (HYDRA-UMC-VISION-STREAMER,
  HYDRA-UMC-DETECTION-HEF, HYDRA-UMC-SAFETY-ZONES,
  HYDRA-UMC-VISUAL-SERVOING-API) - the "still skeleton-stage... no
  Dockerfile" comment this file carried is now stale, removed. Fixed a
  real path mismatch found in the same pass: `detection-hef`'s own
  volume mounted `../HYDRA-UMC-DETECTION-HEF/build` at
  `/opt/hydra/hef-library`, but that repo's real CLI (and its new
  Dockerfile's own `CMD`) expects `--models-dir /opt/hydra/models` -
  corrected, and a real `registry.json` mount added alongside it.
  `vision-streamer`'s own service now sets a real per-camera `command:`
  (its image ships no default - `--device`/`--port` are real, required,
  per-invocation flags). `docker-compose.yml` parses as valid YAML;
  `docker compose config` itself not run (no Docker runtime on this dev
  machine). `vision-node` itself (this repo) still has no real
  Dockerfile/gRPC server of its own - the one real gap left in this file.

## [0.0.6] - The 0.0.5 workspace approach was unreadable by its own service account

- **`systemd/hydra-umc-vision-node.service`** - `--workspace` no longer
  points at a symlink to the real sibling-repo checkout root. Live-
  verified failure on the real CM5 this was first installed on: that
  checkout root lives under the operator's own home directory, itself
  `0700` (Debian's own default) - unreadable by this service's own
  unprivileged account no matter how `ProtectHome` is set (`read-only`
  still respects the real underlying permission bits; it only controls
  whether systemd hides `/home` from the unit, not who is allowed to
  read what's under it). `install_vision_node.sh` now copies out just
  the small `hydra-umc.project.json` for each expected child into a real
  `root:root 0755` tree under `/opt` instead - `ProtectHome` reverts to
  this family's usual `true`.

## [0.0.5] - Real v0: JSON/HTTP server mode, plus CM5 deployment

- **`api.py`** (new) - `GET /family-status`, `GET /pipeline-status`, and
  `POST /validate-frame` reach the exact same `family.py`/`hardware.py`/
  `frame.py` functions the CLI's own subcommands already run.
  `POST /validate-frame` takes the raw frame bytes as the request body
  rather than a server-side file path - the CLI's own `validate-frame`
  reads a *local* file because it runs on the same machine as the frame;
  a real remote caller has no such local path on this server's own
  filesystem to hand it. Real gap this closes: this project's own
  readiness/pipeline/frame-validation logic was only ever reachable as a
  one-shot CLI.
- **`main.py`** - new `serve` subcommand (`--workspace`/`--addr`/`--port`,
  default `127.0.0.1:8094`).
- **`systemd/hydra-umc-vision-node.service`** (new) - unit for
  `HYDRA-UMC-OS/provisioning/install_vision_node.sh` (new, that repo).
  `--workspace` points at a symlink to the real sibling-checkout root
  already on the CM5, rather than a second copy of those repos - real bug
  caught before deploying: that root lives under the operator's home
  directory, so `ProtectHome` is `read-only` here, not the family's usual
  `true` (which would make `/home/` - and this symlink's real target -
  inaccessible outright).
- 9 new tests (`tests/test_api.py`, real end-to-end HTTP, reusing this
  repo's own `tests/test_family.py` fixture shapes) - 48 total.

## [0.0.4] - Real pipeline manifest, frame validation, and degraded-mode detection
- `pipeline.py` - a real, inspectable manifest of this node's perception pipeline shape (`capture` -> `preprocess` -> `inference` -> `postprocess` -> `publish`), with each stage honestly declaring whether it needs a camera, a Hailo-8 accelerator, or neither. Documents the pipeline's shape, not the pipeline itself - no real capture loop or Hailo-8 runtime behind it (see `main.py`'s docstring for why).
- `frame.py` - real, hardware-independent structural validation of a raw frame buffer against a `FrameSpec`: flags a truncated or oversized buffer (the exact corruption pattern a torn read or a dropped fragment produces) and a suspiciously uniform buffer (a real symptom of a frozen sensor or a blank capture). Tested entirely against synthetic byte buffers - no camera needed to validate real frame integrity logic.
- `hardware.py` - real degraded-mode detection: `camera_available()`/`accelerator_available()` probe the real Linux device nodes (`/dev/video0`, `/dev/hailo0`) a real camera/accelerator would expose - honestly reporting `False` (not a crash) on any machine without them, including this development machine. `determine_mode()`/`active_stages()` are pure functions of two booleans, so every hardware combination (full, no camera, no accelerator, no hardware at all) is directly testable without touching a filesystem.
- `main.py` - two new subcommands: `pipeline-status` (prints the real manifest, real probed hardware presence, the resulting mode, and exactly which stages are runnable vs. skipped and why) and `validate-frame <path> --width --height [--channels]` (real corruption check of a frame file on disk). Bare invocation and `family-status` unchanged.
- 26 new real tests (`test_pipeline.py`, `test_frame.py`, `test_hardware.py`, plus CLI coverage) - 38 total. Verified live: `pipeline-status` on this real machine (no camera, no Hailo-8) correctly and honestly reports `degraded_no_hardware`, skipping exactly `capture` and `inference`; `validate-frame` accepts a real correctly-sized frame file and rejects a real truncated one with `size_mismatch`.

## [0.0.3] - Real v0 family-readiness check
- `manifest.py` - a real, minimal, defensive reader for a sibling repo's own `hydra-umc.project.json` (name/version/maturity/role), returning `None` for every real failure mode (missing checkout, missing file, malformed JSON, missing field) rather than raising.
- `family.py` - `check_family_status()`: a real check of this node's four real children (`HYDRA-UMC-VISION-STREAMER`/`HYDRA-UMC-DETECTION-HEF`/`HYDRA-UMC-SAFETY-ZONES`/`HYDRA-UMC-VISUAL-SERVOING-API`) against a real local workspace, reading each one's own manifest rather than a second hand-maintained list.
- `main.py` - new `family-status [--workspace PATH]` subcommand, defaulting to this repo's own parent directory (the real sibling-checkout layout this whole ecosystem already uses). Bare invocation unchanged.
- 12 new real tests (`tests/`) - manifest reading for every real failure mode, family-status coverage for all-present/some-missing/none-present, and a real end-to-end CLI round-trip.
- Real verification beyond the test suite: ran `family-status` against the actual local ecosystem checkout on this machine - correctly reported `HYDRA-UMC-SAFETY-ZONES` as `functional` and the other three real siblings as still `scaffolding`, matching their real, independently-verified state.

## [0.0.2]

Polish pass: copyright headers normalized across `main.py`, `__init__.py`,
`bump_version.py`, `build.sh`/`build.bat`, `run.sh`/`run.bat` and
`docker-compose.yml`; "why" comments added around the version-reading and
version-bump design decisions; this `CHANGELOG.md` added; README (5 languages)
substantially expanded with an Advanced Technical Information section, a
detailed Build & Run walkthrough with troubleshooting, a dateless
"Current Status & Next Steps" section replacing the previous dated
roadmap, and a full Related Projects section. No behavior change - the
bump is this verification build.

## [0.0.1]

Real build verification. `build.sh`/`build.bat` run end-to-end for real:
version bump, `.venv` creation, editable install, `python -m compileall`
clean across `src/`. `run.sh`/`run.bat` executed the entry point for real,
printing name + version + role. No business-logic change - the bump is the
recorded event.

## [0.0.0]

Initial skeleton: `pyproject.toml` (package metadata, no runtime
dependencies yet), `src/hydra_umc_vision_node/` (`__init__.py` + `main.py`
entry point reading its version from installed package metadata),
`bump_version.py` (version bump), `build.sh`/`build.bat`
(venv + editable install + compile-check) and `run.sh`/`run.bat`. Added
`docker-compose.yml`, documenting (not yet functional) how this
integration parent wires in its 4 children as containers once each ships
its own Dockerfile.

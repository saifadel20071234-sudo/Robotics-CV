"""
Dual-camera orchestrator, turntable synchronization, and bounded blur-retry gate
for PharmaSort v3.0 (Section 6 — Team Reda).
"""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import TracebackType

from pharmasort_cam.backends.base import CameraBackend
from pharmasort_cam.backends.sim_backend import create_backend
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.contracts import (
    VALID_ANGLES,
    AngleDeg,
    BGRImage,
    FrameMetadata,
    FrameSource,
    InspectionBundle,
    angle_to_source,
)
from pharmasort_cam.exceptions import CameraSessionError
from pharmasort_cam.preprocessor import (
    encode_dashboard_thumbnail,
    is_frame_sharp,
    prepare_frame_for_yolo,
)

logger = logging.getLogger(__name__)


@dataclass
class _ActiveSession:
    """Internal mutable state for an in-progress 4-angle carton inspection."""

    box_id: str
    started_monotonic: float
    captured_at_iso: str
    top_image: BGRImage | None = None
    side_images: dict[AngleDeg, BGRImage] = field(default_factory=dict)
    metadata: dict[FrameSource, FrameMetadata] = field(default_factory=dict)


class DualCameraManager:
    """
    Coordinates parallel and multi-angle capture across the Top Camera (Logitech C920)
    and Side Camera (Raspberry Pi Camera Module 3), enforcing mechanical settling delays
    and bounded center-weighted Laplacian blur retries.

    Supports both synchronization patterns with Section 5 (Team Amir):
    1. All-in-one orchestrated call: `capture_inspection_bundle(rotate_fn=..., box_id=...)`
    2. Step-by-step event-driven session: `start_session()` -> `capture_angle(angle)` -> `finalize_bundle()`
    """

    def __init__(
        self,
        config: CameraConfig | None = None,
        *,
        backend: CameraBackend | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self._config = config or CameraConfig.from_env()
        self._backend: CameraBackend = backend if backend is not None else create_backend(self._config)
        self._sleep = sleep_fn
        self._executor: ThreadPoolExecutor | None = None
        self._session: _ActiveSession | None = None

    @property
    def config(self) -> CameraConfig:
        return self._config

    @property
    def is_open(self) -> bool:
        return self._backend.is_open

    def open(self) -> None:
        """Initialize camera hardware/simulation streams and worker pool."""
        if not self._backend.is_open:
            self._backend.open()
        if self._executor is None:
            self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="pharmasort-cam")

    def close(self) -> None:
        """Idempotently shut down worker pool, abort unfinished session, and release cameras."""
        self._session = None
        if self._executor is not None:
            self._executor.shutdown(wait=True)
            self._executor = None
        self._backend.close()

    def __enter__(self) -> DualCameraManager:
        self.open()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        self.close()

    def _ensure_open(self) -> None:
        if not self._backend.is_open or self._executor is None:
            raise CameraSessionError(
                "DualCameraManager is not open. Use `with DualCameraManager(...) as mgr:` "
                "or call `mgr.open()` before capturing."
            )

    def _generate_box_id(self) -> str:
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        short_id = uuid.uuid4().hex[:8].upper()
        return f"BOX-{stamp}-{short_id}"

    def _capture_with_quality_gate(
        self,
        *,
        source: FrameSource,
        angle_deg: AngleDeg,
        capture_fn: Callable[[], BGRImage],
        blur_threshold: float,
        allow_macro_af_recovery: bool,
    ) -> tuple[BGRImage, FrameMetadata]:
        """
        Capture a frame and verify center-weighted Laplacian sharpness.

        Retries up to `config.max_capture_attempts` times. Never loops infinitely: if all
        attempts score below `blur_threshold`, returns the sharpest frame seen with
        `is_blur_warning=True`.
        """
        t0 = time.perf_counter()
        max_attempts = self._config.max_capture_attempts

        best_frame: BGRImage | None = None
        best_score = -1.0
        attempts_used = 0
        passed_gate = False

        for attempt in range(1, max_attempts + 1):
            attempts_used = attempt
            if attempt > 1:
                if allow_macro_af_recovery and attempt == max_attempts:
                    logger.info("Triggering macro AF recovery on %s (attempt %d)", source, attempt)
                    self._backend.trigger_side_macro_autofocus()
                if self._config.retry_extra_delay_ms > 0:
                    self._sleep(self._config.retry_extra_delay_ms / 1000.0)

            raw_frame = capture_fn()
            conditioned = prepare_frame_for_yolo(raw_frame)
            is_sharp, score = is_frame_sharp(
                conditioned,
                threshold=blur_threshold,
                roi_fraction=self._config.blur_roi_fraction,
                use_top_patch=(source != "top" and self._config.side_use_top_patch_blur),
            )

            if score > best_score or best_frame is None:
                best_score = score
                best_frame = conditioned

            if is_sharp:
                passed_gate = True
                break

            logger.debug(
                "Blur gate retry on %s (attempt %d/%d): score=%.2f < threshold=%.2f",
                source,
                attempt,
                max_attempts,
                score,
                blur_threshold,
            )

        assert best_frame is not None
        latency_ms = (time.perf_counter() - t0) * 1000.0
        is_warning = not passed_gate
        if is_warning:
            logger.warning(
                "Blur warning on %s after %d attempts: best_score=%.2f < threshold=%.2f",
                source,
                attempts_used,
                best_score,
                blur_threshold,
            )

        height, width = best_frame.shape[:2]
        meta = FrameMetadata(
            source=source,
            angle_deg=angle_deg,
            width=width,
            height=height,
            sharpness_score=best_score,
            attempts_used=attempts_used,
            is_blur_warning=is_warning,
            capture_latency_ms=latency_ms,
        )
        return best_frame, meta

    def start_session(self, box_id: str | None = None) -> str:
        """Begin a new 4-angle carton capture session and return its `box_id`."""
        self._ensure_open()
        resolved_id = box_id.strip() if (box_id and box_id.strip()) else self._generate_box_id()
        self._session = _ActiveSession(
            box_id=resolved_id,
            started_monotonic=time.perf_counter(),
            captured_at_iso=datetime.now(UTC).isoformat(),
        )
        return resolved_id

    def capture_angle(
        self,
        angle_deg: AngleDeg,
        *,
        settle: bool = True,
    ) -> dict[FrameSource, FrameMetadata]:
        """
        Capture frames at a single turntable stop (`0`, `90`, `180`, or `270` degrees).

        - Waits `config.settling_delay_ms` (`120 ms` default) when `settle=True` so stepper
          vibration decays completely before shutter readout.
        - At `0°`, captures Top Camera (`Logitech C920`) and Side Camera (`RPi Cam v3`) in parallel.
        - At `90°`, `180°`, `270°`, captures Side Camera only.
        """
        self._ensure_open()
        if self._session is None:
            raise CameraSessionError("No active session. Call `start_session()` first.")
        if angle_deg not in VALID_ANGLES:
            raise ValueError(
                f"Invalid turntable angle {angle_deg!r}. Expected one of {VALID_ANGLES}."
            )

        if settle and self._config.settling_delay_ms > 0:
            self._sleep(self._config.settling_delay_ms / 1000.0)

        side_source = angle_to_source(angle_deg)
        captured_meta: dict[FrameSource, FrameMetadata] = {}

        if angle_deg == 0:
            assert self._executor is not None
            top_future = self._executor.submit(
                self._capture_with_quality_gate,
                source="top",
                angle_deg=0,
                capture_fn=self._backend.capture_top,
                blur_threshold=self._config.top_blur_threshold,
                allow_macro_af_recovery=False,
            )
            side_future = self._executor.submit(
                self._capture_with_quality_gate,
                source=side_source,
                angle_deg=0,
                capture_fn=lambda: self._backend.capture_side(0),
                blur_threshold=self._config.side_blur_threshold,
                allow_macro_af_recovery=True,
            )
            top_frame, top_meta = top_future.result()
            side_frame, side_meta = side_future.result()

            self._session.top_image = top_frame
            self._session.metadata["top"] = top_meta
            self._session.side_images[0] = side_frame
            self._session.metadata[side_source] = side_meta

            captured_meta["top"] = top_meta
            captured_meta[side_source] = side_meta
        else:
            side_frame, side_meta = self._capture_with_quality_gate(
                source=side_source,
                angle_deg=angle_deg,
                capture_fn=lambda: self._backend.capture_side(angle_deg),
                blur_threshold=self._config.side_blur_threshold,
                allow_macro_af_recovery=True,
            )
            self._session.side_images[angle_deg] = side_frame
            self._session.metadata[side_source] = side_meta
            captured_meta[side_source] = side_meta

        return captured_meta

    def finalize_bundle(self) -> InspectionBundle:
        """
        Validate all 4 angles + top image are present, encode ~640px JPEG thumbnails
        for Section 8, and return the immutable `InspectionBundle`.
        """
        self._ensure_open()
        if self._session is None:
            raise CameraSessionError("No active session to finalize. Call `start_session()` first.")

        missing_angles = [a for a in VALID_ANGLES if a not in self._session.side_images]
        if self._session.top_image is None or missing_angles:
            raise CameraSessionError(
                f"Cannot finalize incomplete session {self._session.box_id!r}: "
                f"top_captured={self._session.top_image is not None}, missing_angles={missing_angles}."
            )

        session = self._session
        self._session = None

        assert session.top_image is not None
        thumbnails: dict[FrameSource, bytes] = {
            "top": encode_dashboard_thumbnail(
                session.top_image,
                max_dim=self._config.thumbnail_max_dim,
                jpeg_quality=self._config.thumbnail_jpeg_quality,
            )
        }
        for angle in VALID_ANGLES:
            src = angle_to_source(angle)
            thumbnails[src] = encode_dashboard_thumbnail(
                session.side_images[angle],
                max_dim=self._config.thumbnail_max_dim,
                jpeg_quality=self._config.thumbnail_jpeg_quality,
            )

        total_ms = (time.perf_counter() - session.started_monotonic) * 1000.0
        return InspectionBundle(
            box_id=session.box_id,
            captured_at_iso=session.captured_at_iso,
            top_image=session.top_image,
            side_images=dict(session.side_images),
            thumbnails_jpeg=thumbnails,
            metadata=dict(session.metadata),
            total_cycle_ms=total_ms,
        )

    def capture_inspection_bundle(
        self,
        rotate_fn: Callable[[AngleDeg], None] | None = None,
        *,
        box_id: str | None = None,
    ) -> InspectionBundle:
        """
        Execute a complete 4-angle turntable inspection cycle in one call.

        1. Captures Top + Side(0°) in parallel after initial settling delay.
        2. For each remaining angle (90°, 180°, 270°), invokes `rotate_fn(angle)` (if provided),
           waits `settling_delay_ms`, and captures the side frame with blur-retry protection.
        3. Encodes dashboard JPEG thumbnails and returns the finished `InspectionBundle`.
        """
        self.start_session(box_id=box_id)
        try:
            self.capture_angle(0, settle=True)
            for angle in (90, 180, 270):
                if rotate_fn is not None:
                    rotate_fn(angle)
                self.capture_angle(angle, settle=True)
            return self.finalize_bundle()
        except Exception:
            self._session = None
            raise

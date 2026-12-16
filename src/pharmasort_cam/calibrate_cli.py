"""
CLI calibration and diagnostic utility for PharmaSort v3.0 Section 6.

Usage examples:
  # Run headless full-bundle diagnostic in simulation mode (Windows / CI):
  python -m pharmasort_cam.calibrate_cli --mode folder_sim

  # Run on Raspberry Pi 5 hardware and save sample frames + enhanced OCR crop:
  python -m pharmasort_cam.calibrate_cli --mode rpi5 --lens-pos 5.71 --save-dir ./calib_dump
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import cast

import cv2

from pharmasort_cam.camera_manager import DualCameraManager
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.contracts import CameraMode, SideSensorProfile
from pharmasort_cam.preprocessor import preprocess_roi_for_ocr


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pharmasort-calibrate",
        description="PharmaSort v3.0 Section 6 — Camera Focus, Blur Gate & OCR Preprocessor Calibration",
    )
    parser.add_argument(
        "--mode",
        choices=["rpi5", "webcam_sim", "folder_sim"],
        default="folder_sim",
        help="Camera backend mode (default: folder_sim).",
    )
    parser.add_argument(
        "--profile",
        choices=["hdr_glossy", "full_12mp"],
        default="hdr_glossy",
        help="IMX708 side sensor profile (default: hdr_glossy @ 2304x1296).",
    )
    parser.add_argument(
        "--lens-pos",
        type=float,
        default=5.71,
        help="Manual lens focus position in dioptres (1 / meters, default: 5.71 for ~17.5cm).",
    )
    parser.add_argument(
        "--side-blur-min",
        type=float,
        default=110.0,
        help="Minimum Laplacian variance threshold for side camera.",
    )
    parser.add_argument(
        "--top-blur-min",
        type=float,
        default=85.0,
        help="Minimum Laplacian variance threshold for top camera.",
    )
    parser.add_argument(
        "--settle-ms",
        type=int,
        default=120,
        help="Post-rotation mechanical settling delay in milliseconds.",
    )
    parser.add_argument(
        "--sim-dir",
        type=Path,
        default=None,
        help="Optional directory with top.jpg and side_0/90/180/270.jpg for folder_sim mode.",
    )
    parser.add_argument(
        "--save-dir",
        type=Path,
        default=None,
        help="Optional output directory to dump captured frames, thumbnails, and enhanced OCR ROI.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    cfg = CameraConfig(
        mode=cast(CameraMode, args.mode),
        side_profile=cast(SideSensorProfile, args.profile),
        side_lens_position_dioptres=args.lens_pos,
        side_blur_threshold=args.side_blur_min,
        top_blur_threshold=args.top_blur_min,
        settling_delay_ms=args.settle_ms,
        sim_folder_path=args.sim_dir,
    )

    rotated_angles: list[int] = []
    with DualCameraManager(cfg) as manager:
        bundle = manager.capture_inspection_bundle(
            rotate_fn=lambda angle: rotated_angles.append(angle),
            box_id="CALIB-TEST-001",
        )

    # Benchmark OCR preprocessing on a realistic expiry-date bounding box (~360x64 px)
    side_h, side_w = bundle.side_images[90].shape[:2]
    cx, cy = side_w // 2, side_h // 2
    expiry_bbox = (cx - 180, cy - 32, cx + 180, cy + 32)
    t0 = time.perf_counter()
    enhanced_roi = preprocess_roi_for_ocr(
        bundle.side_images[90],
        bboxes_xyxy=expiry_bbox,
        mode="auto",
    )
    ocr_prep_ms = (time.perf_counter() - t0) * 1000.0

    summary = bundle.to_dashboard_summary()
    summary["ocr_preprocess_benchmark_ms"] = round(ocr_prep_ms, 3)
    summary["rotated_angles_triggered"] = rotated_angles

    print(json.dumps(summary, indent=2))

    if args.save_dir is not None:
        out_dir: Path = args.save_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out_dir / "top_full.jpg"), bundle.top_image)
        for angle, img in bundle.side_images.items():
            cv2.imwrite(str(out_dir / f"side_{angle}_full.jpg"), img)
        for src, jpeg_bytes in bundle.thumbnails_jpeg.items():
            (out_dir / f"thumb_{src}.jpg").write_bytes(jpeg_bytes)
        cv2.imwrite(str(out_dir / "ocr_roi_enhanced.jpg"), enhanced_roi)
        print(f"Saved calibration artifacts to: {out_dir.resolve()}")

    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

"""
CLI entry point for PharmaSort v3.0 — supports Folder Demo, Live Windows Webcam Test, and RPi 5.

Usage examples:
  # 1. Inspect a medicine folder (Simulation Demo):
  python -m pharmasort_ai.demo_cli --folder "d:/medicine/brufen"

  # 2. Live interactive webcam test on Windows (plug in Logitech C920 or laptop cam):
  python -m pharmasort_ai.demo_cli --live --camera-index 0

  # 3. Live production capture on Raspberry Pi 5:
  python -m pharmasort_ai.demo_cli --mode rpi5
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import cast

import cv2
import numpy as np

from pharmasort_ai.dashboard_client import push_inspection_to_dashboard
from pharmasort_ai.pipeline import PharmaSortInspector
from pharmasort_cam.camera_manager import DualCameraManager
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.contracts import AngleDeg, BGRImage, CameraMode, FrameMetadata, InspectionBundle
from pharmasort_cam.preprocessor import compute_top_patch_sharpness, encode_dashboard_thumbnail


def _run_live_webcam_demo(
    inspector: PharmaSortInspector,
    *,
    camera_index: int,
    ref_date: date,
    dashboard_url: str | None = None,
    edge_api_key: str | None = None,
) -> int:
    """
    Interactive live webcam tester for Windows before deploying to Raspberry Pi 5.

    Step 1: Hold the front/top face of the medicine box in front of the camera -> press SPACE.
    Step 2: Turn the box to show the Expiry Date flap -> press SPACE.
    Press 'q' or ESC at any time to quit.
    """
    api = cv2.CAP_DSHOW if os.name == "nt" else cv2.CAP_ANY
    cap = cv2.VideoCapture(camera_index, api)
    if not cap.isOpened():
        cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print(f"ERROR: Could not open webcam index {camera_index}.", file=sys.stderr)
        return 1

    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    cap.set(cv2.CAP_PROP_FOURCC, float(cv2.VideoWriter.fourcc(*"MJPG")))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)

    stages = [
        "STEP 1/2: Show TOP/FRONT face of box -> press SPACE (q=quit)",
        "STEP 2/2: Show EXPIRY DATE side flap -> press SPACE (q=quit)",
    ]
    captured: list[BGRImage] = []
    window_name = "PharmaSort v3.0 — Live Camera Test"

    try:
        while len(captured) < 2:
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            sharp = compute_top_patch_sharpness(np.ascontiguousarray(frame, dtype=np.uint8))
            overlay = frame.copy()
            oh, ow = overlay.shape[:2]
            # Draw green target box in center (especially helpful for holding debossed flap close)
            gx0, gy0 = int(ow * 0.22), int(oh * 0.22)
            gx1, gy1 = int(ow * 0.78), int(oh * 0.78)
            cv2.rectangle(overlay, (gx0, gy0), (gx1, gy1), (0, 230, 140), 2)
            cv2.rectangle(overlay, (0, 0), (ow, 54), (20, 20, 20), -1)
            cv2.putText(
                overlay,
                f"{stages[len(captured)]} | Sharpness: {sharp:.0f}",
                (14, 36),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.70,
                (0, 255, 180),
                2,
                cv2.LINE_AA,
            )
            cv2.imshow(window_name, overlay)
            key = cv2.waitKey(1) & 0xFF
            if key in (ord("q"), 27):
                print("Live test cancelled by user.")
                return 0
            if key == 32:  # SPACE
                for _ in range(3):
                    cap.grab()
                ok2, fresh = cap.retrieve()
                shot = np.ascontiguousarray(fresh if (ok2 and fresh is not None) else frame, dtype=np.uint8)
                captured.append(shot)
                print(f"Captured frame {len(captured)}/2 ({shot.shape[1]}x{shot.shape[0]}, sharpness={sharp:.1f})")
    finally:
        cap.release()
        cv2.destroyAllWindows()

    top_img, expiry_side_img = captured[0], captured[1]
    side_map: dict[AngleDeg, BGRImage] = {
        0: expiry_side_img,
        90: top_img,
        180: expiry_side_img,
        270: top_img,
    }
    now_iso = datetime.now(UTC).isoformat()
    dummy_meta = FrameMetadata("top", 0, top_img.shape[1], top_img.shape[0], 100.0, 1, False, 0.0)
    bundle = InspectionBundle(
        box_id=f"LIVE-WEBCAM-{int(time.time())}",
        captured_at_iso=now_iso,
        top_image=top_img,
        side_images=side_map,
        thumbnails_jpeg={"top": encode_dashboard_thumbnail(top_img)},
        metadata={"top": dummy_meta},
        total_cycle_ms=0.0,
    )
    result = inspector.inspect_bundle(bundle, reference_date=ref_date)
    print(json.dumps(result.to_dashboard_payload(), indent=2, ensure_ascii=False))
    if dashboard_url:
        ack = push_inspection_to_dashboard(
            result,
            bundle=bundle,
            dashboard_url=dashboard_url,
            edge_api_key=edge_api_key,
        )
        print(f"Pushed to Dashboard ({dashboard_url}): sort_lane={ack.get('sort_lane')} uid={ack.get('inspection_uid')}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="pharmasort-inspect",
        description="PharmaSort v3.0 — End-to-End Drug Recognition & Expiry Date Verification",
    )
    parser.add_argument(
        "--folder",
        type=Path,
        default=None,
        help="Path to a single medicine folder (e.g., d:/medicine/brufen) for simulation demo.",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Run interactive live webcam test on Windows (SPACE captures Top then Expiry side).",
    )
    parser.add_argument(
        "--camera-index",
        type=int,
        default=0,
        help="Webcam index for --live mode (default: 0, try 1 if external Logitech USB cam).",
    )
    parser.add_argument(
        "--mode",
        choices=["usb_dual", "rpi5", "webcam_sim", "folder_sim"],
        default="folder_sim",
        help="Camera backend mode when --folder and --live are not passed (use usb_dual for generic USB webcams).",
    )
    parser.add_argument(
        "--artifacts-dir",
        type=Path,
        default=Path("artifacts"),
        help="Directory containing drug_classifier.onnx and class_index.json.",
    )
    parser.add_argument(
        "--today",
        type=str,
        default=None,
        help="Optional ISO reference date (YYYY-MM-DD) for testing expiry comparison (default: today).",
    )
    parser.add_argument(
        "--allow-batch-fallback",
        action="store_true",
        help="Demo-only opt-in: fall back to reference_batch_db.json when live OCR returns MANUAL_REVIEW.",
    )
    parser.add_argument(
        "--near-expiry-days",
        type=int,
        default=90,
        help="Flag valid medicines expiring within this many days as near-expiry (default: 90).",
    )
    parser.add_argument(
        "--recalled-batches",
        type=str,
        default="",
        help="Optional comma-separated recalled Batch/Lot numbers to auto-route to Expired bin.",
    )
    parser.add_argument(
        "--review-dump-dir",
        type=Path,
        default=None,
        help="Optional folder to auto-save images & JSON whenever a carton routes to MANUAL_REVIEW.",
    )
    parser.add_argument(
        "--dashboard-url",
        type=str,
        default=None,
        help="Optional Command Center URL (e.g. http://127.0.0.1:8000) to push the inspection live.",
    )
    parser.add_argument(
        "--edge-api-key",
        type=str,
        default=None,
        help="Optional X-Edge-Key for pushing to the Command Center API.",
    )
    args = parser.parse_args(argv)

    ref_date = date.fromisoformat(args.today) if args.today else date.today()
    recalls = {b.strip() for b in args.recalled_batches.split(",") if b.strip()}
    inspector = PharmaSortInspector(
        artifacts_dir=args.artifacts_dir,
        enable_batch_db_fallback=args.allow_batch_fallback,
        near_expiry_days=args.near_expiry_days,
        recalled_batches=recalls or None,
        review_dump_dir=args.review_dump_dir,
    )

    if args.live:
        return _run_live_webcam_demo(
            inspector,
            camera_index=args.camera_index,
            ref_date=ref_date,
            dashboard_url=args.dashboard_url,
            edge_api_key=args.edge_api_key,
        )

    bundle: InspectionBundle | None = None
    if args.folder is not None:
        result = inspector.inspect_folder(args.folder, reference_date=ref_date)
    else:
        cfg = CameraConfig(mode=cast(CameraMode, args.mode))
        with DualCameraManager(cfg) as cam:
            bundle = cam.capture_inspection_bundle()
        result = inspector.inspect_bundle(bundle, reference_date=ref_date)

    print(json.dumps(result.to_dashboard_payload(), indent=2, ensure_ascii=False))
    if args.dashboard_url:
        ack = push_inspection_to_dashboard(
            result,
            bundle=bundle,
            dashboard_url=args.dashboard_url,
            edge_api_key=args.edge_api_key,
        )
        print(f"Pushed to Dashboard ({args.dashboard_url}): sort_lane={ack.get('sort_lane')} uid={ack.get('inspection_uid')}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())

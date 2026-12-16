"""
Zero-Retrain Few-Shot Visual Prototype Store for PharmaSort v3.0.

Allows enrolling new Egyptian medicines from 3-5 photos without retraining `drug_classifier.onnx`,
and provides an HSV color + compact luminance descriptor for disambiguating strength variants
(e.g., 400mg blue carton vs 600mg red carton) via fast Cosine Similarity on Raspberry Pi 5.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from pharmasort_cam.contracts import BGRImage
from pharmasort_cam.preprocessor import (
    auto_crop_and_deskew_carton,
    compute_hsv_color_signature,
)


@dataclass(frozen=True, slots=True)
class DrugPrototype:
    """Enrolled visual prototype for one medicine class."""

    class_id: str
    english_name: str
    arabic_name: str
    hsv_signature: tuple[float, ...]
    spatial_signature: tuple[float, ...]
    sample_count: int = 1


def _compute_spatial_signature(frame_bgr: BGRImage, grid: int = 8) -> np.ndarray:
    """Compute a compact L2-normalized LAB spatial descriptor resilient to scale changes."""
    cropped = auto_crop_and_deskew_carton(frame_bgr)
    small = cv2.resize(cropped, (grid, grid), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB).astype(np.float32)
    flat = lab.reshape(-1)
    flat = flat - float(np.mean(flat))
    norm = float(np.linalg.norm(flat))
    if norm > 1e-6:
        flat = flat / norm
    return np.asarray(flat, dtype=np.float32)


def _cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom <= 1e-8:
        return 0.0
    return float(max(0.0, min(1.0, float(np.dot(a, b) / denom))))


class VisualPrototypeStore:
    """Lightweight JSON-backed prototype store for zero-retrain drug enrollment and color matching."""

    def __init__(self, prototypes: dict[str, DrugPrototype] | None = None) -> None:
        self._prototypes: dict[str, DrugPrototype] = dict(prototypes or {})

    def __len__(self) -> int:
        return len(self._prototypes)

    @property
    def prototypes(self) -> dict[str, DrugPrototype]:
        return dict(self._prototypes)

    def enroll_from_frames(
        self,
        *,
        class_id: str,
        english_name: str,
        arabic_name: str,
        frames_bgr: list[BGRImage],
    ) -> DrugPrototype:
        """Enroll or update a medicine prototype from 1..N BGR photos without model retraining."""
        if not frames_bgr:
            raise ValueError("enroll_from_frames requires at least one BGR frame.")

        hsv_vecs = [compute_hsv_color_signature(f) for f in frames_bgr]
        spatial_vecs = [_compute_spatial_signature(f) for f in frames_bgr]

        mean_hsv = np.mean(np.stack(hsv_vecs, axis=0), axis=0)
        hsv_norm = float(np.linalg.norm(mean_hsv))
        if hsv_norm > 1e-6:
            mean_hsv = mean_hsv / hsv_norm

        mean_spatial = np.mean(np.stack(spatial_vecs, axis=0), axis=0)
        sp_norm = float(np.linalg.norm(mean_spatial))
        if sp_norm > 1e-6:
            mean_spatial = mean_spatial / sp_norm

        proto = DrugPrototype(
            class_id=class_id,
            english_name=english_name,
            arabic_name=arabic_name,
            hsv_signature=tuple(round(float(x), 6) for x in mean_hsv),
            spatial_signature=tuple(round(float(x), 6) for x in mean_spatial),
            sample_count=len(frames_bgr),
        )
        self._prototypes[class_id] = proto
        return proto

    def match(
        self,
        frame_bgr: BGRImage,
        *,
        min_similarity: float = 0.78,
        color_weight: float = 0.65,
    ) -> tuple[DrugPrototype | None, float]:
        """Find the closest enrolled prototype using fused HSV color + spatial cosine similarity."""
        if not self._prototypes:
            return None, 0.0

        q_hsv = compute_hsv_color_signature(frame_bgr)
        q_spatial = _compute_spatial_signature(frame_bgr)
        spatial_weight = 1.0 - color_weight

        best_proto: DrugPrototype | None = None
        best_score = 0.0
        for proto in self._prototypes.values():
            p_hsv = np.asarray(proto.hsv_signature, dtype=np.float32)
            p_sp = np.asarray(proto.spatial_signature, dtype=np.float32)
            score = color_weight * _cosine_sim(q_hsv, p_hsv) + spatial_weight * _cosine_sim(
                q_spatial, p_sp
            )
            if score > best_score:
                best_score = score
                best_proto = proto

        if best_proto is not None and best_score >= min_similarity:
            return best_proto, float(best_score)
        return None, float(best_score)

    def save(self, path: Path) -> None:
        """Persist all enrolled prototypes to JSON."""
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            cid: {
                "class_id": p.class_id,
                "english_name": p.english_name,
                "arabic_name": p.arabic_name,
                "hsv_signature": list(p.hsv_signature),
                "spatial_signature": list(p.spatial_signature),
                "sample_count": p.sample_count,
            }
            for cid, p in sorted(self._prototypes.items())
        }
        path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> VisualPrototypeStore:
        """Load enrolled prototypes from JSON if present, otherwise return empty store."""
        if not path.is_file():
            return cls()
        raw = json.loads(path.read_text(encoding="utf-8"))
        protos = {
            cid: DrugPrototype(
                class_id=rec["class_id"],
                english_name=rec["english_name"],
                arabic_name=rec["arabic_name"],
                hsv_signature=tuple(float(v) for v in rec["hsv_signature"]),
                spatial_signature=tuple(float(v) for v in rec["spatial_signature"]),
                sample_count=int(rec.get("sample_count", 1)),
            )
            for cid, rec in raw.items()
        }
        return cls(protos)

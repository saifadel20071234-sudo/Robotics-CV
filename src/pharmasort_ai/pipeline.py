"""
Unified PharmaSort v3.0 Inference Pipeline (Section 6 Cameras -> Section 7 AI -> Section 8 Dashboard).

Runs purely on ONNX Runtime + RapidOCR + OpenCV (no PyTorch dependency required on Raspberry Pi 5).
"""

from __future__ import annotations

import difflib
import json
import re
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import onnxruntime as ort

try:
    from rapidfuzz import fuzz as _rapidfuzz_fuzz
except ImportError:  # pragma: no cover
    _rapidfuzz_fuzz = None

from pharmasort_ai.batch_db import (
    ReferenceBatchRecord,
    load_reference_batch_db,
    resolve_fallback_expiry_decision,
)
from pharmasort_ai.catalog import (
    DRUG_CATALOG,
    DrugCatalogEntry,
    lookup_drug_entry,
    normalize_drug_slug,
)
from pharmasort_ai.expiry_ocr import (
    DEFAULT_MIN_EXPIRY_CONFIDENCE,
    DEFAULT_NEAR_EXPIRY_DAYS,
    ExpiryDateExtractor,
    ExpiryDecision,
    extract_batch_and_price,
)
from pharmasort_ai.prototype_store import VisualPrototypeStore
from pharmasort_cam.camera_manager import DualCameraManager
from pharmasort_cam.config import CameraConfig
from pharmasort_cam.contracts import AngleDeg, BGRImage, InspectionBundle
from pharmasort_cam.preprocessor import auto_crop_and_deskew_carton, suppress_specular_glare

_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(1, 3, 1, 1)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(1, 3, 1, 1)
_GENERIC_STOPWORDS = {
    "tablets",
    "tablet",
    "capsules",
    "capsule",
    "ampoules",
    "syrup",
    "cream",
    "spray",
    "mg",
    "ml",
    "gm",
    "egypt",
    "pharma",
    "made",
    "dosage",
    "composition",
    "store",
    "keep",
    "exp",
    "mfg",
    "price",
    "batch",
    "gtin",
    "lot",
    "man",
    "sn",
    # Common Arabic manufacturer/address/dosage words that must never be picked as brand name
    "محافظه",
    "محافظة",
    "الجيزه",
    "الجيزة",
    "القاهره",
    "القاهرة",
    "اكتوبر",
    "أكتوبر",
    "مدينه",
    "مدينة",
    "المنطقه",
    "المنطقة",
    "الصناعيه",
    "الصناعية",
    "تصنيع",
    "تصليع",
    "شركه",
    "شركة",
    "للصناعات",
    "الدوائيه",
    "الدوائية",
    "مصر",
    "تليفون",
    "فاكس",
    "قرص",
    "اقراص",
    "أقراص",
    "كبسوله",
    "كبسولات",
    "شراب",
    "كريم",
    "مرهم",
}


_ARABIC_TASHKEEL_RE = re.compile(r"[\u064B-\u065F\u0670]")
_ARABIC_NORM_TABLE = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ة": "ه", "ى": "ي", "ؤ": "و", "ئ": "ي"})


def normalize_arabic_text(text: str) -> str:
    """Normalize Arabic orthographic variants (Alef/Hamza/Ta-Marbuta/Tashkeel) for robust matching."""
    no_diacritics = _ARABIC_TASHKEEL_RE.sub("", text)
    return no_diacritics.translate(_ARABIC_NORM_TABLE).strip()


def _fuzzy_similarity(target_text: str, alias: str) -> float:
    """Compute normalized [0, 1] fuzzy similarity using RapidFuzz when installed, else difflib."""
    if _rapidfuzz_fuzz is not None:
        full_ratio = float(_rapidfuzz_fuzz.ratio(target_text, alias)) / 100.0
        if len(alias) >= 5 and len(target_text) >= len(alias):
            token_ratio = float(_rapidfuzz_fuzz.token_set_ratio(target_text, alias)) / 100.0
            return max(full_ratio, 0.96 * token_ratio)
        return full_ratio

    full_ratio = difflib.SequenceMatcher(None, target_text, alias).ratio()
    if len(alias) >= 5 and " " in target_text:
        best_token = max(
            (difflib.SequenceMatcher(None, tok, alias).ratio() for tok in target_text.split() if len(tok) >= 4),
            default=0.0,
        )
        return max(full_ratio, 0.96 * best_token)
    return full_ratio


_DOSAGE_PACK_RE = re.compile(
    r"(\d+\s*(?:mg|gm|g\b|ml|mcg|iu|tablets?|caps(?:ules?)?|ملجم|مجم|جم|مل|قرص|اقراص|أقراص|كبسول|شراب|امبول)"
    r"|\b(?:tablets?|capsules?|syrup|cream|ointment|suspension|film[\-\s]?coated|اجم|١جم|مغلفة|مغلفه|اقراص|أقراص|قرص|كبسولات)\b)",
    re.IGNORECASE,
)


def extract_structured_carton_info(
    ocr_boxes: list[tuple[str, float, float, float]],
) -> tuple[str, str, str]:
    """
    Separate a carton face's OCR boxes into `(brand_name, active_ingredient, dosage_pack_info)`
    using visual font hierarchy (`box_height_px`, `y_mid_px`):
    - Largest prominent font -> Brand Name (e.g. `كيبوركس`, `إندرال ١٠`)
    - Secondary line / parenthesized formula -> Active Ingredient (e.g. `سيفالكسين`, `بروبرانولول`)
    - Dosage/pack/strength lines -> Pack & Strength (e.g. `٨ أقراص مغلفة • ١جم`)
    """
    brand_candidates: list[tuple[float, float, str]] = []
    ingredient_candidates: list[tuple[float, float, str]] = []
    dosage_parts: list[str] = []

    for raw_text, conf, box_h, y_mid in ocr_boxes:
        text = raw_text.strip()
        if len(text) < 2 or conf < 0.55:
            continue
        # Ignore pure gibberish/Latin noise when Arabic text is present
        if not re.search(r"[\u0600-\u06FF]", text) and not re.search(r"[A-Za-z]{3,}", text):
            continue

        norm_ar = normalize_arabic_text(text)
        # Parenthesized formula line (e.g. "(بروبرانولول هيدروكلورايد ١٠ ملجم)") belongs strictly to Active Ingredient
        if "(" in text or "（" in text:
            ingredient_candidates.append((box_h * conf, y_mid, text.strip("()（） ")))
            continue

        # Collect dosage / pack / strength lines separately (e.g. "٨ أقراص مغلفة", "١جم" / "اجم")
        if _DOSAGE_PACK_RE.search(text) or _DOSAGE_PACK_RE.search(norm_ar):
            cleaned_dosage = "١جم" if text.strip() in ("اجم", "أجم") else text
            if cleaned_dosage not in dosage_parts and len(cleaned_dosage) <= 45:
                dosage_parts.append(cleaned_dosage)
            continue

        alpha_only = re.sub(r"[^A-Za-z\u0600-\u06FF0-9\u0660-\u0669\s\-]", "", text).strip()
        raw_tokens = alpha_only.split()
        meaningful_tokens = [
            t
            for t in raw_tokens
            if t.lower() not in _GENERIC_STOPWORDS
            and normalize_arabic_text(t) not in _GENERIC_STOPWORDS
            and not t.isdigit()
        ]
        if not meaningful_tokens:
            continue
        if len(meaningful_tokens) < max(1, (len(raw_tokens) + 1) // 2):
            continue
        # Skip phone numbers, GTINs, batch/date lines
        if sum(ch.isdigit() for ch in text) > len(text) * 0.45:
            continue

        is_arabic = bool(re.search(r"[\u0600-\u06FF]", text))
        # Prefer larger font height strongly; give clean Arabic text a slight boost over Latin OCR noise on Arabic faces
        prominence = box_h * conf * (1.25 if is_arabic else 1.0)
        if "(" in text or "（" in text:
            ingredient_candidates.append((prominence, y_mid, alpha_only))
        else:
            brand_candidates.append((prominence, y_mid, alpha_only))

    brand_name = ""
    active_ingredient = ""
    if brand_candidates:
        brand_candidates.sort(key=lambda x: x[0], reverse=True)
        brand_name = brand_candidates[0][2]
        brand_y = brand_candidates[0][1]
        # Remaining distinct candidates below/smaller than brand are active ingredient candidates
        for prom, y_m, txt in brand_candidates[1:]:
            if normalize_arabic_text(txt) != normalize_arabic_text(brand_name):
                # Prefer line directly below the brand name
                y_bonus = 1.2 if y_m >= brand_y else 0.9
                ingredient_candidates.append((prom * y_bonus, y_m, txt))

    if ingredient_candidates:
        ingredient_candidates.sort(key=lambda x: x[0], reverse=True)
        active_ingredient = ingredient_candidates[0][2]

    dosage_info = " • ".join(dosage_parts[:3])
    return brand_name, active_ingredient, dosage_info


def match_ocr_text_to_catalog(
    ocr_lines: list[tuple[str, float]],
    known_classes: list[str],
) -> tuple[str | None, float, str]:
    """
    Match English and Arabic OCR lines against the 44-drug catalog.

    Returns `(matched_class_id_or_None, match_score, best_brand_title_candidate)`:
    - Matches English names, normalized Arabic names, and fuzzy variants.
    - When a foreign box (`علبة غريبة`) is not in the catalog, returns `(None, 0.0, brand_title)`.
    """
    best_class: str | None = None
    best_score = 0.0
    best_brand_candidate = ""
    best_brand_len_score = 0.0

    aliases: list[tuple[str, str]] = []
    for cid in known_classes:
        entry = DRUG_CATALOG.get(cid)
        if entry is not None:
            aliases.append((cid, entry.english_name.lower()))
            aliases.append((cid, normalize_arabic_text(entry.arabic_name)))
        else:
            aliases.append((cid, cid.replace("_", " ")))

    for raw_text, ocr_conf in ocr_lines:
        text = raw_text.strip()
        if len(text) < 3 or ocr_conf < 0.45:
            continue

        alpha_only = re.sub(r"[^A-Za-z\u0600-\u06FF\s\-]", "", text).strip()
        raw_tokens = alpha_only.split()
        tokens = [
            t
            for t in raw_tokens
            if t.lower() not in _GENERIC_STOPWORDS and normalize_arabic_text(t) not in _GENERIC_STOPWORDS
        ]
        # Skip lines dominated by address/factory boilerplate
        if tokens and len(tokens) >= max(1, len(raw_tokens) // 2) and 4 <= len(alpha_only) <= 28:
            title_score = ocr_conf * min(1.0, len(alpha_only) / 8.0)
            if title_score > best_brand_len_score:
                best_brand_len_score = title_score
                best_brand_candidate = alpha_only

        lowered = text.lower()
        norm_ar = normalize_arabic_text(text)
        slugged = normalize_drug_slug(text)
        for cid, alias in aliases:
            if not alias:
                continue
            if len(alias) >= 4 and (
                alias in lowered or alias in norm_ar or cid == slugged
            ):
                score = min(1.0, 0.92 * ocr_conf + 0.08)
                if score > best_score:
                    best_score = score
                    best_class = cid
                continue
            target_text = norm_ar if re.search(r"[\u0600-\u06FF]", alias) else lowered
            ratio = _fuzzy_similarity(target_text, alias)
            if ratio >= 0.76:
                score = ratio * ocr_conf
                if score > best_score:
                    best_score = score
                    best_class = cid

    return best_class, best_score, best_brand_candidate


@dataclass(frozen=True, slots=True)
class DrugPrediction:
    """Recognized medicine identity, recognition source, and confidence scores."""

    class_id: str
    english_name: str
    arabic_name: str
    active_ingredient: str
    category: str
    confidence: float
    top_3: tuple[tuple[str, float], ...]
    recognition_method: str = "visual_onnx"
    is_known_catalog_drug: bool = True


@dataclass(frozen=True, slots=True)
class InspectionResult:
    """Complete decision packet for Section 5 (Hardware Action) and Section 8 (Dashboard/SQLite)."""

    box_id: str
    captured_at_iso: str
    drug: DrugPrediction
    expiry: ExpiryDecision
    ai_latency_ms: float
    has_blur_warnings: bool

    def to_dashboard_payload(self) -> dict[str, Any]:
        """Return clean JSON-serializable payload ready for SQLite storage and Web Dashboard."""
        return {
            "box_id": self.box_id,
            "captured_at_iso": self.captured_at_iso,
            "drug": {
                "class_id": self.drug.class_id,
                "english_name": self.drug.english_name,
                "arabic_name": self.drug.arabic_name,
                "active_ingredient": self.drug.active_ingredient,
                "category": self.drug.category,
                "confidence": round(self.drug.confidence, 4),
                "recognition_method": self.drug.recognition_method,
                "is_known_catalog_drug": self.drug.is_known_catalog_drug,
                "top_3": [
                    {"class_id": cid, "confidence": round(prob, 4)}
                    for cid, prob in self.drug.top_3
                ],
            },
            "expiry": {
                "status": self.expiry.status,
                "hardware_action": self.expiry.hardware_action,
                "expiry_date": self.expiry.expiry_date_iso,
                "mfg_date": self.expiry.mfg_date_iso,
                "reference_date": self.expiry.reference_date_iso,
                "days_remaining": self.expiry.days_remaining,
                "is_near_expiry": self.expiry.is_near_expiry,
                "batch_number": self.expiry.batch_number,
                "price_egp": self.expiry.price_egp,
                "is_recalled_batch": self.expiry.is_recalled_batch,
                "matched_text": self.expiry.matched_text,
                "source_angle": self.expiry.source_angle,
                "ocr_confidence": self.expiry.ocr_confidence,
                "date_source": self.expiry.date_source,
            },
            "telemetry": {
                "ai_latency_ms": round(self.ai_latency_ms, 2),
                "has_blur_warnings": self.has_blur_warnings,
            },
        }


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    exps = np.exp(shifted)
    return np.asarray(exps / np.sum(exps, axis=-1, keepdims=True), dtype=np.float32)


class OnnxDrugRecognizer:
    """Lightweight ONNX Runtime classifier for the 44 Egyptian medicines (RPi 5 ready)."""

    def __init__(self, onnx_model_path: Path, class_index_path: Path) -> None:
        if not onnx_model_path.is_file():
            raise FileNotFoundError(f"ONNX drug classifier not found: {onnx_model_path}")
        if not class_index_path.is_file():
            raise FileNotFoundError(f"Class index JSON not found: {class_index_path}")

        meta = json.loads(class_index_path.read_text(encoding="utf-8"))
        self._classes: list[str] = list(meta["classes"])
        self._image_size: int = int(meta.get("image_size", 224))
        self._session = ort.InferenceSession(
            str(onnx_model_path),
            providers=["CPUExecutionProvider"],
        )
        self._input_name = self._session.get_inputs()[0].name

    @property
    def classes(self) -> list[str]:
        return list(self._classes)

    def _preprocess_bgr(self, frame_bgr: BGRImage) -> np.ndarray:
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        resized = cv2.resize(rgb, (self._image_size, self._image_size), interpolation=cv2.INTER_AREA)
        arr = resized.astype(np.float32) / 255.0
        nchw = np.transpose(arr, (2, 0, 1))[None, ...]
        return ((nchw - _MEAN) / _STD).astype(np.float32)

    def predict_probs(self, frame_bgr: BGRImage, *, tta_rotations: bool = True) -> np.ndarray:
        """Return softmax probability vector over all 44 medicine classes."""
        if not tta_rotations:
            tensor = self._preprocess_bgr(frame_bgr)
            logits = np.asarray(self._session.run(None, {self._input_name: tensor})[0], dtype=np.float32)
            return np.asarray(_softmax(logits)[0], dtype=np.float32)

        views: list[BGRImage] = [
            frame_bgr,
            np.ascontiguousarray(cv2.rotate(frame_bgr, cv2.ROTATE_90_CLOCKWISE), dtype=np.uint8),
            np.ascontiguousarray(cv2.rotate(frame_bgr, cv2.ROTATE_180), dtype=np.uint8),
            np.ascontiguousarray(
                cv2.rotate(frame_bgr, cv2.ROTATE_90_COUNTERCLOCKWISE), dtype=np.uint8
            ),
        ]
        batch = np.concatenate([self._preprocess_bgr(v) for v in views], axis=0)
        logits = np.asarray(self._session.run(None, {self._input_name: batch})[0], dtype=np.float32)
        probs = _softmax(logits)
        return np.asarray(np.mean(probs, axis=0), dtype=np.float32)

    def _probs_to_prediction(self, probs: np.ndarray) -> DrugPrediction:
        top3_indices = np.argsort(probs)[-3:][::-1]
        best_idx = int(top3_indices[0])
        best_id = self._classes[best_idx]
        entry: DrugCatalogEntry = lookup_drug_entry(best_id)
        top3 = tuple((self._classes[int(i)], float(probs[int(i)])) for i in top3_indices)
        return DrugPrediction(
            class_id=entry.class_id,
            english_name=entry.english_name,
            arabic_name=entry.arabic_name,
            active_ingredient=entry.active_ingredient,
            category=entry.category,
            confidence=float(probs[best_idx]),
            top_3=top3,
        )

    def predict_image(self, frame_bgr: BGRImage, *, tta_rotations: bool = True) -> DrugPrediction:
        """Classify a single top or side carton image."""
        probs = self.predict_probs(frame_bgr, tta_rotations=tta_rotations)
        return self._probs_to_prediction(probs)

    def predict_multi_view(
        self,
        top_image: BGRImage,
        side_images: list[BGRImage],
        *,
        top_weight: float = 2.0,
        tta_rotations: bool = True,
    ) -> DrugPrediction:
        """
        Fuse predictions from Top Camera and Side Camera views while preventing blank white
        expiry flaps from diluting a confident Top Camera drug-face prediction.
        """
        top_probs = self.predict_probs(top_image, tta_rotations=tta_rotations)
        accum = top_probs * top_weight
        total_w = top_weight
        for side_img in side_images:
            side_probs = self.predict_probs(side_img, tta_rotations=tta_rotations)
            # Only weight informative side views; ignore flat uniform white-flap noise
            if float(np.max(side_probs)) >= 0.25:
                accum = accum + side_probs
                total_w += 1.0
        fused = accum / total_w
        # Prefer top_probs directly if it is strictly sharper/more confident than diluted fusion
        chosen = top_probs if float(np.max(top_probs)) > float(np.max(fused)) else fused
        return self._probs_to_prediction(chosen)

    def predict_hybrid(
        self,
        top_image: BGRImage,
        side_images: list[BGRImage],
        ocr_lines: list[tuple[str, float]],
        *,
        top_ocr_boxes: list[tuple[str, float, float, float]] | None = None,
        unknown_conf_threshold: float = 0.40,
        tta_rotations: bool = True,
    ) -> DrugPrediction:
        """
        Hybrid Visual (ONNX EfficientNet-B0) + OCR Drug Name Recognition with Open-Set fallback:
        1. Computes multi-view visual softmax probabilities across Top + Side views.
        2. Matches OCR text against the 44-drug English/Arabic catalog; if matched, fuses
           OCR confidence with visual probability for near-100% accuracy on unseen angles.
        3. Open-Set Unknown Box Fallback: if visual confidence < `unknown_conf_threshold` and
           OCR does NOT match any of the 44 catalog drugs, returns `unregistered_drug` carrying
           structured `(brand_name, active_ingredient, dosage_pack_info)` extracted via box geometry.
        """
        visual_pred = self.predict_multi_view(
            top_image, side_images, tta_rotations=tta_rotations
        )
        matched_cid, ocr_score, brand_title = match_ocr_text_to_catalog(ocr_lines, self._classes)

        if matched_cid is not None and ocr_score >= 0.65:
            entry = lookup_drug_entry(matched_cid)
            if matched_cid == visual_pred.class_id:
                fused_conf = min(0.995, max(visual_pred.confidence, ocr_score) + 0.08)
                method = "hybrid_visual_plus_ocr"
            else:
                fused_conf = min(0.97, 0.75 * ocr_score + 0.25 * visual_pred.confidence)
                method = "ocr_catalog_override"
            return DrugPrediction(
                class_id=entry.class_id,
                english_name=entry.english_name,
                arabic_name=entry.arabic_name,
                active_ingredient=entry.active_ingredient,
                category=entry.category,
                confidence=float(fused_conf),
                top_3=visual_pred.top_3,
                recognition_method=method,
                is_known_catalog_drug=True,
            )

        # Open-Set Unknown Box Guard: foreign carton not in the 44 training drugs
        if visual_pred.confidence < unknown_conf_threshold:
            structured_brand, structured_ing, structured_dosage = (
                extract_structured_carton_info(top_ocr_boxes) if top_ocr_boxes else ("", "", "")
            )
            detected_name = structured_brand or brand_title or "Unregistered Medicine"
            detected_ing = structured_ing or "غير محدد على العلبة"
            detected_cat = structured_dosage or "علبة خارج الكتالوج (قراءة OCR)"
            return DrugPrediction(
                class_id="unregistered_drug",
                english_name=detected_name,
                arabic_name=detected_name,
                active_ingredient=detected_ing,
                category=detected_cat,
                confidence=float(visual_pred.confidence),
                top_3=visual_pred.top_3,
                recognition_method="open_set_ocr_fallback",
                is_known_catalog_drug=False,
            )

        return visual_pred


class PharmaSortInspector:
    """
    End-to-end carton inspector combining:
    - Section 6 (`InspectionBundle`: Top 1080p + 4 Side HDR views + Blur Gate)
    - Section 7a (`OnnxDrugRecognizer`: Arabic/English carton identity across 44 classes)
    - Section 7b (`ExpiryDateExtractor`: Inkjet/Debossed OCR + Today-Date Comparison)
    """

    def __init__(
        self,
        *,
        artifacts_dir: Path = Path("artifacts"),
        recognizer: OnnxDrugRecognizer | None = None,
        expiry_extractor: ExpiryDateExtractor | None = None,
        batch_db: dict[str, ReferenceBatchRecord] | None = None,
        prototype_store: VisualPrototypeStore | None = None,
        enable_batch_db_fallback: bool = False,
        min_expiry_confidence: float = DEFAULT_MIN_EXPIRY_CONFIDENCE,
        near_expiry_days: int = DEFAULT_NEAR_EXPIRY_DAYS,
        recalled_batches: set[str] | frozenset[str] | None = None,
        ocr_time_budget_s: float = 6.0,
        review_dump_dir: Path | None = None,
    ) -> None:
        self._recognizer = recognizer or OnnxDrugRecognizer(
            artifacts_dir / "drug_classifier.onnx",
            artifacts_dir / "class_index.json",
        )
        self._expiry = expiry_extractor or ExpiryDateExtractor(
            arabic_model_dir=artifacts_dir / "ocr_arabic"
        )
        self._batch_db = (
            batch_db
            if batch_db is not None
            else load_reference_batch_db(artifacts_dir / "reference_batch_db.json")
        )
        self._prototype_store = (
            prototype_store
            if prototype_store is not None
            else VisualPrototypeStore.load(artifacts_dir / "visual_prototypes.json")
        )
        self._enable_batch_db_fallback = enable_batch_db_fallback
        self._min_expiry_confidence = min_expiry_confidence
        self._near_expiry_days = near_expiry_days
        self._recalled_batches = frozenset(recalled_batches) if recalled_batches else frozenset()
        self._ocr_time_budget_s = ocr_time_budget_s
        self._review_dump_dir = review_dump_dir

    def _dump_review_case(self, bundle: InspectionBundle, result: InspectionResult) -> None:
        """Persist images and JSON diagnostics when a box is routed to MANUAL_REVIEW."""
        if self._review_dump_dir is None:
            return
        safe_id = re.sub(r"[^A-Za-z0-9_\-]", "_", result.box_id)
        out_dir = self._review_dump_dir / safe_id
        out_dir.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out_dir / "top.jpg"), bundle.top_image)
        for angle, img in bundle.side_images.items():
            cv2.imwrite(str(out_dir / f"side_{angle}.jpg"), img)
        (out_dir / "result.json").write_text(
            json.dumps(result.to_dashboard_payload(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def inspect_bundle(
        self,
        bundle: InspectionBundle,
        *,
        reference_date: date | None = None,
        tta_rotations: bool = True,
        enable_batch_db_fallback: bool | None = None,
        near_expiry_days: int | None = None,
        recalled_batches: set[str] | frozenset[str] | None = None,
    ) -> InspectionResult:
        """
        Run Bilingual Hybrid Drug Recognition (Visual + Top/Side EN/AR OCR + Prototype + Open-Set)
        and Expiry OCR with safety, near-expiry, batch/price, and recall checks.
        """
        t0 = time.perf_counter()
        use_fallback = (
            self._enable_batch_db_fallback
            if enable_batch_db_fallback is None
            else enable_batch_db_fallback
        )
        eff_near_days = self._near_expiry_days if near_expiry_days is None else near_expiry_days
        eff_recalls = (
            self._recalled_batches
            if recalled_batches is None
            else frozenset(recalled_batches)
        )

        # Condition top frame: suppress localized LED glare and auto-crop/deskew carton
        clean_top = suppress_specular_glare(auto_crop_and_deskew_carton(bundle.top_image))

        # Run bilingual OCR (English + Arabic PP-OCRv3) with geometry on top_image
        top_ocr_boxes = self._expiry.read_bilingual_boxes(clean_top)
        if not top_ocr_boxes:
            top_ocr_boxes = self._expiry.read_bilingual_boxes(
                np.ascontiguousarray(cv2.rotate(clean_top, cv2.ROTATE_90_CLOCKWISE), dtype=np.uint8)
            )
        top_ocr_lines = [(t, c) for t, c, _, _ in top_ocr_boxes]

        # Scan side views for expiry, batch, price AND reuse side OCR text for drug-name voting
        expiry_decision, side_ocr_lines = self._expiry.extract_from_views_with_lines(
            bundle.side_images,
            reference_date=reference_date,
            min_confidence=self._min_expiry_confidence,
            near_expiry_days=eff_near_days,
            recalled_batches=eff_recalls,
            time_budget_s=self._ocr_time_budget_s,
        )

        combined_ocr_lines = top_ocr_lines + side_ocr_lines

        # Enrich batch_number and price_egp across BOTH top and side views (e.g. price on top, lot on side)
        if expiry_decision.batch_number is None or expiry_decision.price_egp is None:
            merged_batch, merged_price = extract_batch_and_price(combined_ocr_lines)
            if (expiry_decision.batch_number is None and merged_batch is not None) or (
                expiry_decision.price_egp is None and merged_price is not None
            ):
                expiry_decision = ExpiryDecision(
                    status=expiry_decision.status,
                    hardware_action=expiry_decision.hardware_action,
                    expiry_date_iso=expiry_decision.expiry_date_iso,
                    mfg_date_iso=expiry_decision.mfg_date_iso,
                    reference_date_iso=expiry_decision.reference_date_iso,
                    days_remaining=expiry_decision.days_remaining,
                    matched_text=expiry_decision.matched_text,
                    source_angle=expiry_decision.source_angle,
                    ocr_confidence=expiry_decision.ocr_confidence,
                    date_source=expiry_decision.date_source,
                    is_near_expiry=expiry_decision.is_near_expiry,
                    batch_number=expiry_decision.batch_number or merged_batch,
                    price_egp=expiry_decision.price_egp or merged_price,
                    is_recalled_batch=expiry_decision.is_recalled_batch,
                )

        drug_pred = self._recognizer.predict_hybrid(
            clean_top,
            bundle.side_images_ordered,
            combined_ocr_lines,
            top_ocr_boxes=top_ocr_boxes,
            tta_rotations=tta_rotations,
        )

        # Zero-retrain Few-Shot Prototype fallback when ONNX + OCR returned unregistered_drug
        if not drug_pred.is_known_catalog_drug and len(self._prototype_store) > 0:
            matched_proto, proto_sim = self._prototype_store.match(clean_top)
            if matched_proto is not None:
                entry = lookup_drug_entry(matched_proto.class_id)
                drug_pred = DrugPrediction(
                    class_id=matched_proto.class_id,
                    english_name=matched_proto.english_name,
                    arabic_name=matched_proto.arabic_name,
                    active_ingredient=entry.active_ingredient,
                    category=entry.category,
                    confidence=float(proto_sim),
                    top_3=drug_pred.top_3,
                    recognition_method="few_shot_prototype_match",
                    is_known_catalog_drug=True,
                )

        # Opt-in demo fallback for recognized catalog boxes when live debossed lighting failed
        if (
            expiry_decision.status == "MANUAL_REVIEW"
            and use_fallback
            and drug_pred.is_known_catalog_drug
            and drug_pred.confidence >= 0.50
            and drug_pred.class_id in self._batch_db
        ):
            expiry_decision = resolve_fallback_expiry_decision(
                self._batch_db[drug_pred.class_id],
                reference_date=reference_date,
            )

        latency_ms = (time.perf_counter() - t0) * 1000.0
        result = InspectionResult(
            box_id=bundle.box_id,
            captured_at_iso=bundle.captured_at_iso,
            drug=drug_pred,
            expiry=expiry_decision,
            ai_latency_ms=latency_ms,
            has_blur_warnings=bundle.has_blur_warnings,
        )
        if expiry_decision.status == "MANUAL_REVIEW":
            self._dump_review_case(bundle, result)
        return result

    def inspect_folder(
        self,
        drug_folder: Path,
        *,
        reference_date: date | None = None,
        box_id: str | None = None,
    ) -> InspectionResult:
        """Convenience demo runner: capture a real drug folder via Section 6 and inspect it end-to-end."""
        cfg = CameraConfig(
            mode="folder_sim",
            sim_folder_path=drug_folder,
            settling_delay_ms=0,
            side_blur_threshold=20.0,
            top_blur_threshold=20.0,
        )
        with DualCameraManager(cfg, sleep_fn=lambda _: None) as cam:
            bundle = cam.capture_inspection_bundle(box_id=box_id or f"DEMO-{drug_folder.name}")
        return self.inspect_bundle(bundle, reference_date=reference_date)


class StreamingBoxInspector:
    """
    Pipelined angle-by-angle inspector for PharmaSort v3.0's 360° turntable.

    Instead of waiting until all 4 angles finish capturing, processes each angle's frame
    in a background worker thread *while* the stepper motor rotates to the next 90° stop.
    By the time the turntable completes 360° and Servo 2 pushes the box toward Ultrasonic 3
    and Conveyor 2, the sorting decision (`V` / `E` / `R`) is already computed for Servo 3!
    """

    def __init__(
        self,
        inspector: PharmaSortInspector,
        *,
        box_id: str,
        reference_date: date | None = None,
        tta_rotations: bool = True,
    ) -> None:
        self._inspector = inspector
        self._box_id = box_id
        self._reference_date = reference_date
        self._tta_rotations = tta_rotations
        self._started_at = time.perf_counter()
        self._captured_at_iso = datetime.now(UTC).isoformat()
        self._pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="pharmasort-stream")

        self._top_image: BGRImage | None = None
        self._clean_top: BGRImage | None = None
        self._top_future: Future[list[tuple[str, float, float, float]]] | None = None
        self._side_images: dict[AngleDeg, BGRImage] = {}
        self._side_futures: dict[AngleDeg, Future[tuple[ExpiryDecision, list[tuple[str, float]]]]] = {}

    def submit_top(self, top_image: BGRImage) -> None:
        """Start conditioning & bilingual OCR on the Top face immediately in the background."""
        self._top_image = top_image
        clean = suppress_specular_glare(auto_crop_and_deskew_carton(top_image))
        self._clean_top = clean

        def _process_top() -> list[tuple[str, float, float, float]]:
            boxes = self._inspector._expiry.read_bilingual_boxes(clean)
            if not boxes:
                rot90 = np.ascontiguousarray(cv2.rotate(clean, cv2.ROTATE_90_CLOCKWISE), dtype=np.uint8)
                boxes = self._inspector._expiry.read_bilingual_boxes(rot90)
            return boxes

        self._top_future = self._pool.submit(_process_top)

    def submit_side(self, angle_deg: AngleDeg, side_image: BGRImage) -> None:
        """Start expiry/OCR processing for one turntable angle while the stepper rotates to the next."""
        self._side_images[angle_deg] = side_image

        def _process_side() -> tuple[ExpiryDecision, list[tuple[str, float]]]:
            return self._inspector._expiry.extract_from_views_with_lines(
                {angle_deg: side_image},
                reference_date=self._reference_date,
                min_confidence=self._inspector._min_expiry_confidence,
                near_expiry_days=self._inspector._near_expiry_days,
                recalled_batches=self._inspector._recalled_batches,
                time_budget_s=max(1.5, self._inspector._ocr_time_budget_s / 2.0),
            )

        self._side_futures[angle_deg] = self._pool.submit(_process_side)

    def finalize(self, *, has_blur_warnings: bool = False) -> InspectionResult:
        """Join overlapped per-angle results and return the final `InspectionResult` for Servo 3."""
        try:
            top_boxes = self._top_future.result() if self._top_future is not None else []
            top_lines = [(t, c) for t, c, _, _ in top_boxes]

            all_side_lines: list[tuple[str, float]] = []
            best_decision: ExpiryDecision | None = None

            for angle in sorted(self._side_futures.keys()):
                dec, lines = self._side_futures[angle].result()
                all_side_lines.extend(lines)
                should_replace = (
                    best_decision is None
                    or dec.is_recalled_batch
                    or (best_decision.status == "MANUAL_REVIEW" and dec.status != "MANUAL_REVIEW")
                    or (
                        dec.expiry_date_iso is not None
                        and best_decision.expiry_date_iso is not None
                        and dec.expiry_date_iso > best_decision.expiry_date_iso
                        and dec.ocr_confidence >= best_decision.ocr_confidence - 0.15
                    )
                )
                if should_replace:
                    best_decision = dec

            if best_decision is None:
                best_decision = self._inspector._expiry.extract_from_views(
                    self._side_images,
                    reference_date=self._reference_date,
                    min_confidence=self._inspector._min_expiry_confidence,
                    near_expiry_days=self._inspector._near_expiry_days,
                    recalled_batches=self._inspector._recalled_batches,
                    time_budget_s=self._inspector._ocr_time_budget_s,
                )

            combined_lines = top_lines + all_side_lines
            if best_decision.batch_number is None or best_decision.price_egp is None:
                merged_batch, merged_price = extract_batch_and_price(combined_lines)
                if (best_decision.batch_number is None and merged_batch is not None) or (
                    best_decision.price_egp is None and merged_price is not None
                ):
                    best_decision = ExpiryDecision(
                        status=best_decision.status,
                        hardware_action=best_decision.hardware_action,
                        expiry_date_iso=best_decision.expiry_date_iso,
                        mfg_date_iso=best_decision.mfg_date_iso,
                        reference_date_iso=best_decision.reference_date_iso,
                        days_remaining=best_decision.days_remaining,
                        matched_text=best_decision.matched_text,
                        source_angle=best_decision.source_angle,
                        ocr_confidence=best_decision.ocr_confidence,
                        date_source=best_decision.date_source,
                        is_near_expiry=best_decision.is_near_expiry,
                        batch_number=best_decision.batch_number or merged_batch,
                        price_egp=best_decision.price_egp or merged_price,
                        is_recalled_batch=best_decision.is_recalled_batch,
                    )

            clean_top = self._clean_top
            if clean_top is None:
                first_side = next(iter(self._side_images.values()))
                clean_top = suppress_specular_glare(auto_crop_and_deskew_carton(first_side))

            side_ordered = [self._side_images[a] for a in sorted(self._side_images.keys())]
            drug_pred = self._inspector._recognizer.predict_hybrid(
                clean_top,
                side_ordered,
                combined_lines,
                top_ocr_boxes=top_boxes,
                tta_rotations=self._tta_rotations,
            )

            if not drug_pred.is_known_catalog_drug and len(self._inspector._prototype_store) > 0:
                matched_proto, proto_sim = self._inspector._prototype_store.match(clean_top)
                if matched_proto is not None:
                    entry = lookup_drug_entry(matched_proto.class_id)
                    drug_pred = DrugPrediction(
                        class_id=matched_proto.class_id,
                        english_name=matched_proto.english_name,
                        arabic_name=matched_proto.arabic_name,
                        active_ingredient=entry.active_ingredient,
                        category=entry.category,
                        confidence=float(proto_sim),
                        top_3=drug_pred.top_3,
                        recognition_method="few_shot_prototype_match",
                        is_known_catalog_drug=True,
                    )

            latency_ms = (time.perf_counter() - self._started_at) * 1000.0
            return InspectionResult(
                box_id=self._box_id,
                captured_at_iso=self._captured_at_iso,
                drug=drug_pred,
                expiry=best_decision,
                ai_latency_ms=latency_ms,
                has_blur_warnings=has_blur_warnings,
            )
        finally:
            self._pool.shutdown(wait=False)

"""PharmaSort v3.0 — Section 7 AI & Expiry Verification Package (`pharmasort_ai`)."""

from pharmasort_ai.catalog import (
    DRUG_CATALOG,
    DrugCatalogEntry,
    lookup_drug_entry,
    normalize_drug_slug,
)
from pharmasort_ai.dashboard_client import (
    build_edge_ingest_payload,
    push_inspection_to_dashboard,
)
from pharmasort_ai.dataset import DatasetSample, DatasetSplit, build_stratified_split
from pharmasort_ai.expiry_ocr import (
    ExpiryDateExtractor,
    ExpiryDecision,
    ParsedDateResult,
    evaluate_expiry_status,
    extract_batch_and_price,
    parse_egyptian_expiry_dates,
)
from pharmasort_ai.pipeline import (
    DrugPrediction,
    InspectionResult,
    OnnxDrugRecognizer,
    PharmaSortInspector,
    StreamingBoxInspector,
)
from pharmasort_ai.prototype_store import DrugPrototype, VisualPrototypeStore

__all__ = [
    "DRUG_CATALOG",
    "DatasetSample",
    "DatasetSplit",
    "DrugCatalogEntry",
    "DrugPrediction",
    "DrugPrototype",
    "ExpiryDateExtractor",
    "ExpiryDecision",
    "InspectionResult",
    "OnnxDrugRecognizer",
    "ParsedDateResult",
    "PharmaSortInspector",
    "StreamingBoxInspector",
    "VisualPrototypeStore",
    "build_edge_ingest_payload",
    "build_stratified_split",
    "evaluate_expiry_status",
    "extract_batch_and_price",
    "lookup_drug_entry",
    "normalize_drug_slug",
    "parse_egyptian_expiry_dates",
    "push_inspection_to_dashboard",
]

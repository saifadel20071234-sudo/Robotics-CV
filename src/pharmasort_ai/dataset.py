"""Stratified 80/20 dataset indexing for PharmaSort v3.0 (valid + expired medicine cartons)."""

from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path

from pharmasort_ai.catalog import normalize_drug_slug

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


@dataclass(frozen=True, slots=True)
class DatasetSample:
    """Single labeled medicine carton photo."""

    path: str
    class_id: str
    class_idx: int
    folder_name: str
    source_group: str  # "valid_folder" or "expired_folder" (audit metadata only)


@dataclass(frozen=True, slots=True)
class DatasetSplit:
    """Leakage-free stratified 80% train / 20% test split across all medicine classes."""

    classes: list[str]
    train_samples: list[DatasetSample]
    test_samples: list[DatasetSample]
    seed: int
    test_ratio: float

    def save_json(self, output_path: Path) -> None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "seed": self.seed,
            "test_ratio": self.test_ratio,
            "num_classes": len(self.classes),
            "num_train": len(self.train_samples),
            "num_test": len(self.test_samples),
            "classes": self.classes,
            "train_samples": [asdict(s) for s in self.train_samples],
            "test_samples": [asdict(s) for s in self.test_samples],
        }
        output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    @classmethod
    def load_json(cls, input_path: Path) -> DatasetSplit:
        raw = json.loads(input_path.read_text(encoding="utf-8"))
        return cls(
            classes=list(raw["classes"]),
            train_samples=[DatasetSample(**s) for s in raw["train_samples"]],
            test_samples=[DatasetSample(**s) for s in raw["test_samples"]],
            seed=int(raw["seed"]),
            test_ratio=float(raw["test_ratio"]),
        )


def build_stratified_split(
    dataset_roots: list[tuple[Path, str]],
    *,
    test_ratio: float = 0.20,
    seed: int = 42,
) -> DatasetSplit:
    """
    Scan all medicine folders across `dataset_roots` and create a deterministic stratified
    80% train / 20% test split ensuring every medicine class appears in both train and test.
    """
    by_class: dict[str, list[tuple[Path, str, str]]] = {}

    for root_dir, source_group in dataset_roots:
        if not root_dir.is_dir():
            raise FileNotFoundError(f"Dataset directory not found: {root_dir}")
        for drug_dir in sorted(p for p in root_dir.iterdir() if p.is_dir()):
            slug = normalize_drug_slug(drug_dir.name)
            images = sorted(
                p
                for p in drug_dir.rglob("*")
                if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
            )
            if not images:
                continue
            by_class.setdefault(slug, []).extend((img, drug_dir.name, source_group) for img in images)

    classes = sorted(by_class.keys())
    if not classes:
        raise ValueError("No valid medicine image folders discovered.")

    rng = random.Random(seed)
    train_samples: list[DatasetSample] = []
    test_samples: list[DatasetSample] = []

    for class_idx, class_id in enumerate(classes):
        entries = list(by_class[class_id])
        rng.shuffle(entries)

        n_total = len(entries)
        # Ensure at least 1 test image per class (when >= 2 images) and ~20% overall
        n_test = max(1, int(round(n_total * test_ratio))) if n_total >= 2 else 0
        if n_total - n_test < 1 and n_total >= 2:
            n_test = n_total - 1

        test_part = entries[:n_test]
        train_part = entries[n_test:]

        for img_path, folder_name, src_group in train_part:
            train_samples.append(
                DatasetSample(
                    path=str(img_path),
                    class_id=class_id,
                    class_idx=class_idx,
                    folder_name=folder_name,
                    source_group=src_group,
                )
            )
        for img_path, folder_name, src_group in test_part:
            test_samples.append(
                DatasetSample(
                    path=str(img_path),
                    class_id=class_id,
                    class_idx=class_idx,
                    folder_name=folder_name,
                    source_group=src_group,
                )
            )

    return DatasetSplit(
        classes=classes,
        train_samples=train_samples,
        test_samples=test_samples,
        seed=seed,
        test_ratio=test_ratio,
    )

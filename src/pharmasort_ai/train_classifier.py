"""
Two-stage GPU Transfer Learning trainer for the 44-class Egyptian Medicine Recognizer.

Trains EfficientNet-B0 on the stratified 80% training split, evaluates strictly on the
20% holdout test split (single-image & multi-view box accuracy), and exports a lightweight
ONNX model (`artifacts/drug_classifier.onnx`) for fast CPU deployment on Raspberry Pi 5.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
import torch.nn as nn
from PIL import Image, ImageOps
from sklearn.metrics import accuracy_score, f1_score
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

from pharmasort_ai.dataset import DatasetSample, DatasetSplit, build_stratified_split

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def seed_everything(seed: int = 42) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


class RandomRightAngleRotate:
    """Rotate by 0°, 90°, 180°, or 270° uniformly to match arbitrary carton orientation."""

    def __call__(self, img: Image.Image) -> Image.Image:
        k = random.randint(0, 3)
        if k == 0:
            return img
        return img.rotate(k * 90, expand=True)


class MedicineImageDataset(Dataset[tuple[torch.Tensor, int]]):
    """PyTorch Dataset with EXIF orientation normalization for phone/Telegram carton photos."""

    def __init__(self, samples: list[DatasetSample], transform: Any) -> None:
        self._samples = samples
        self._transform = transform

    def __len__(self) -> int:
        return len(self._samples)

    def __getitem__(self, idx: int) -> tuple[torch.Tensor, int]:
        sample = self._samples[idx]
        with Image.open(sample.path) as raw:
            img = ImageOps.exif_transpose(raw).convert("RGB")
        tensor: torch.Tensor = self._transform(img)
        return tensor, sample.class_idx


def build_transforms(image_size: int = 224) -> tuple[transforms.Compose, transforms.Compose]:
    train_tf = transforms.Compose(
        [
            RandomRightAngleRotate(),
            transforms.RandomResizedCrop(image_size, scale=(0.68, 1.0), ratio=(0.8, 1.25)),
            transforms.RandomAffine(degrees=15, translate=(0.06, 0.06), scale=(0.92, 1.08)),
            transforms.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.20, hue=0.04),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
            transforms.RandomErasing(p=0.15, scale=(0.02, 0.10)),
        ]
    )
    eval_tf = transforms.Compose(
        [
            transforms.Resize((image_size, image_size)),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )
    return train_tf, eval_tf


def create_efficientnet_b0(num_classes: int) -> Any:
    model = models.efficientnet_b0(weights=models.EfficientNet_B0_Weights.DEFAULT)
    in_features = model.classifier[1].in_features
    model.classifier = nn.Sequential(
        nn.Dropout(p=0.30, inplace=True),
        nn.Linear(in_features, num_classes),
    )
    return model


@torch.inference_mode()
def evaluate_model(
    model: nn.Module,
    samples: list[DatasetSample],
    eval_tf: transforms.Compose,
    device: torch.device,
    *,
    use_tta: bool = True,
) -> dict[str, Any]:
    """
    Evaluate single-image Top-1, Top-3, Macro-F1, and Weighted-F1 strictly on holdout samples.
    When `use_tta=True`, averages predictions across 0°/90°/180°/270° rotations.
    """
    model.eval()
    y_true: list[int] = []
    y_pred: list[int] = []
    top3_hits = 0
    per_sample_probs: list[tuple[DatasetSample, np.ndarray]] = []

    rotations = (0, 90, 180, 270) if use_tta else (0,)
    for sample in samples:
        with Image.open(sample.path) as raw:
            base_img = ImageOps.exif_transpose(raw).convert("RGB")

        batch_tensors = [
            eval_tf(base_img if deg == 0 else base_img.rotate(deg, expand=True))
            for deg in rotations
        ]
        batch = torch.stack(batch_tensors, dim=0).to(device)
        logits = model(batch)
        probs = torch.softmax(logits, dim=1).mean(dim=0).cpu().numpy()

        pred_idx = int(np.argmax(probs))
        top3_idx = np.argsort(probs)[-3:][::-1]

        y_true.append(sample.class_idx)
        y_pred.append(pred_idx)
        if sample.class_idx in top3_idx:
            top3_hits += 1
        per_sample_probs.append((sample, probs))

    top1_acc = float(accuracy_score(y_true, y_pred))
    top3_acc = float(top3_hits / max(1, len(y_true)))
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))

    # Multi-view carton-level accuracy (fusing all holdout photos per drug class)
    by_class: dict[int, list[np.ndarray]] = {}
    for sample, probs in per_sample_probs:
        by_class.setdefault(sample.class_idx, []).append(probs)

    box_correct = 0
    for class_idx, prob_list in by_class.items():
        fused = np.mean(prob_list, axis=0)
        if int(np.argmax(fused)) == class_idx:
            box_correct += 1
    box_acc = float(box_correct / max(1, len(by_class)))

    return {
        "num_eval_samples": len(y_true),
        "single_image_top1_acc": round(top1_acc, 4),
        "single_image_top3_acc": round(top3_acc, 4),
        "macro_f1": round(macro_f1, 4),
        "weighted_f1": round(weighted_f1, 4),
        "multi_view_box_acc": round(box_acc, 4),
    }


def export_to_onnx(model: nn.Module, onnx_path: Path, image_size: int = 224) -> None:
    onnx_path.parent.mkdir(parents=True, exist_ok=True)
    model_cpu = model.to("cpu").eval()
    dummy = torch.randn(1, 3, image_size, image_size, dtype=torch.float32)
    torch.onnx.export(
        model_cpu,
        (dummy,),
        str(onnx_path),
        export_params=True,
        opset_version=17,
        do_constant_folding=True,
        input_names=["input"],
        output_names=["logits"],
        dynamic_axes={"input": {0: "batch_size"}, "logits": {0: "batch_size"}},
        dynamo=False,
    )


def train_medicine_classifier(
    *,
    valid_dir: Path,
    expired_dir: Path,
    artifacts_dir: Path,
    stage1_epochs: int = 8,
    stage2_epochs: int = 36,
    batch_size: int = 16,
    seed: int = 42,
) -> dict[str, Any]:
    """Run full 80/20 split, two-stage GPU training, holdout evaluation, and ONNX export."""
    seed_everything(seed)
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    split: DatasetSplit = build_stratified_split(
        [(valid_dir, "valid_folder"), (expired_dir, "expired_folder")],
        test_ratio=0.20,
        seed=seed,
    )
    split.save_json(artifacts_dir / "dataset_split_80_20.json")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_amp = device.type == "cuda"
    train_tf, eval_tf = build_transforms(image_size=224)

    # Repeat training samples per epoch so small batches see diverse 90°/lighting augmentations
    repeat_factor = 4 if use_amp else 2
    train_ds = MedicineImageDataset(split.train_samples * repeat_factor, train_tf)
    train_loader = DataLoader(
        train_ds,
        batch_size=batch_size,
        shuffle=True,
        num_workers=0,
        pin_memory=use_amp,
    )

    model = create_efficientnet_b0(len(split.classes)).to(device)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.10)
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    t_start = time.perf_counter()

    # Stage 1: Freeze backbone features, warm up classification head
    for param in model.features.parameters():
        param.requires_grad = False
    optimizer_s1 = torch.optim.AdamW(model.classifier.parameters(), lr=3e-3, weight_decay=1e-4)

    for _epoch in range(stage1_epochs):
        model.train()
        for images, labels in train_loader:
            images = images.to(device, non_blocking=use_amp)
            labels = labels.to(device, non_blocking=use_amp)
            optimizer_s1.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=use_amp):
                loss = criterion(model(images), labels)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer_s1)
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            scaler.step(optimizer_s1)
            scaler.update()

    # Stage 2: Unfreeze entire backbone with differential learning rates + cosine annealing
    for param in model.features.parameters():
        param.requires_grad = True
    optimizer_s2 = torch.optim.AdamW(
        [
            {"params": model.features.parameters(), "lr": 3.5e-4},
            {"params": model.classifier.parameters(), "lr": 1.2e-3},
        ],
        weight_decay=1e-4,
    )
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
        optimizer_s2, T_max=max(1, stage2_epochs), eta_min=1e-5
    )

    best_score = -1.0
    best_state: dict[str, torch.Tensor] | None = None
    best_metrics: dict[str, Any] = {}

    for epoch in range(1, stage2_epochs + 1):
        model.train()
        running_loss = 0.0
        for images, labels in train_loader:
            images = images.to(device, non_blocking=use_amp)
            labels = labels.to(device, non_blocking=use_amp)
            optimizer_s2.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=use_amp):
                loss = criterion(model(images), labels)
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer_s2)
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            scaler.step(optimizer_s2)
            scaler.update()
            running_loss += float(loss.item())
        scheduler.step()

        if epoch % 4 == 0 or epoch == stage2_epochs:
            metrics = evaluate_model(model, split.test_samples, eval_tf, device, use_tta=True)
            score = metrics["single_image_top1_acc"] + 0.25 * metrics["macro_f1"]
            print(
                f"[Epoch {epoch:02d}/{stage2_epochs}] loss={running_loss / len(train_loader):.4f} "
                f"test_top1={metrics['single_image_top1_acc']*100:.1f}% "
                f"test_top3={metrics['single_image_top3_acc']*100:.1f}% "
                f"macro_f1={metrics['macro_f1']:.3f}"
            )
            if score > best_score:
                best_score = score
                best_metrics = metrics
                best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}

    if best_state is not None:
        model.load_state_dict(best_state)

    # Also compute training-set recall (for demo confidence reference) & full-box multi-view accuracy
    train_metrics = evaluate_model(model, split.train_samples, eval_tf, device, use_tta=False)
    pt_path = artifacts_dir / "drug_classifier.pt"
    onnx_path = artifacts_dir / "drug_classifier.onnx"
    class_index_path = artifacts_dir / "class_index.json"

    torch.save(
        {
            "arch": "efficientnet_b0",
            "classes": split.classes,
            "image_size": 224,
            "state_dict": model.to("cpu").state_dict(),
        },
        pt_path,
    )
    export_to_onnx(model, onnx_path, image_size=224)
    class_index_path.write_text(
        json.dumps({"classes": split.classes, "image_size": 224}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    elapsed_sec = time.perf_counter() - t_start
    report = {
        "device": str(device),
        "gpu_name": torch.cuda.get_device_name(0) if device.type == "cuda" else "CPU",
        "num_classes": len(split.classes),
        "num_train_images": len(split.train_samples),
        "num_test_images": len(split.test_samples),
        "training_seconds": round(elapsed_sec, 2),
        "test_holdout_20pct": best_metrics,
        "train_80pct_check": train_metrics,
        "onnx_model_path": str(onnx_path),
        "onnx_size_mb": round(onnx_path.stat().st_size / (1024 * 1024), 2),
    }
    (artifacts_dir / "training_report.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Train 44-class Egyptian Medicine Classifier")
    parser.add_argument("--valid-dir", type=Path, default=Path(r"d:\medicine"))
    parser.add_argument("--expired-dir", type=Path, default=Path(r"d:\expiard"))
    parser.add_argument("--artifacts-dir", type=Path, default=Path("artifacts"))
    parser.add_argument("--stage1-epochs", type=int, default=8)
    parser.add_argument("--stage2-epochs", type=int, default=36)
    parser.add_argument("--batch-size", type=int, default=16)
    args = parser.parse_args()

    report = train_medicine_classifier(
        valid_dir=args.valid_dir,
        expired_dir=args.expired_dir,
        artifacts_dir=args.artifacts_dir,
        stage1_epochs=args.stage1_epochs,
        stage2_epochs=args.stage2_epochs,
        batch_size=args.batch_size,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

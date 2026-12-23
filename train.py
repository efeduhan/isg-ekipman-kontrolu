"""YOLO11 eğitimi: python train.py [yolo11s.pt]

Ayarlar, models/best.pt içinde kayıtlı eğitim ayarlarından alınmıştır.
Önce veri setini data/css-data klasörüne çıkarın (README.md).
En iyi model runs/<model>/weights/best.pt olarak kaydedilir.
"""

import sys
from pathlib import Path

from src.rules import CLASS_NAMES

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "css-data"


def write_config():
    names = "\n".join(f"  {i}: {name}" for i, name in enumerate(CLASS_NAMES))
    path = ROOT / "data" / "data.yaml"
    path.write_text(f"path: {DATA.as_posix()}\ntrain: train/images\nval: valid/images\n"
                    f"test: test/images\nnames:\n{names}\n", encoding="utf-8")
    return path


def main():
    if not (DATA / "train" / "images").is_dir():
        sys.exit(f"Veri seti bulunamadı: {DATA}")
    from ultralytics import YOLO
    weights = sys.argv[1] if len(sys.argv) > 1 else "yolo11s.pt"
    config = str(write_config())
    model = YOLO(weights)
    model.train(data=config, epochs=60, patience=15, imgsz=640, batch=8, workers=2,
                optimizer="AdamW", lr0=0.000714, warmup_bias_lr=0.0, amp=False, seed=0,
                project=str(ROOT / "runs"), name=Path(weights).stem)
    result = model.val(data=config, split="test")
    print(f"Test mAP50 {result.box.map50:.3f}, mAP50-95 {result.box.map:.3f}")


if __name__ == "__main__":
    main()

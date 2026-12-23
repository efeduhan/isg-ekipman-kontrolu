"""Karar katmanını kişi bazında ölçer: python degerlendir.py [veri klasörü]

Etiketler ve model tahminleri aynı kural kodundan (src/rules.py) geçirilir,
kişi kutuları IoU >= 0,5 ile eşleştirilip kararlar karşılaştırılır.
"""

import sys
from pathlib import Path

from src.rules import (CHECK, CLASS_NAMES, ITEM_CONF, OK, PERSON_CONF, VIOLATION, Detection,
                       evaluate, filter_detections)

ROOT = Path(__file__).resolve().parent


def iou(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    if w <= 0 or h <= 0:
        return 0.0
    area = lambda r: (r[2] - r[0]) * (r[3] - r[1])
    return w * h / (area(a) + area(b) - w * h)


def read_labels(path, width, height):
    found = []
    for line in path.read_text().splitlines():
        c, x, y, w, h = (float(v) for v in line.split()[:5])
        found.append(Detection(CLASS_NAMES[int(c)], 1.0, (
            (x - w / 2) * width, (y - h / 2) * height,
            (x + w / 2) * width, (y + h / 2) * height)))
    return found


def load_split(model, folder):
    data = []
    for image in sorted((folder / "images").glob("*.jpg")):
        r = model.predict(str(image), conf=ITEM_CONF, augment=True, verbose=False)[0]
        height, width = r.orig_shape
        found = [Detection(r.names[int(b.cls)], float(b.conf), tuple(b.xyxy[0].tolist()))
                 for b in r.boxes]
        data.append((read_labels(folder / "labels" / (image.stem + ".txt"), width, height), found))
    return data


def score(data):
    """{(etiket kararı, model kararı veya None): kişi sayısı}, etikette olmayan kutu sayısı."""
    table, extra, extra_ok = {}, 0, 0
    for truth, found in data:
        real, _ = evaluate(truth)
        guess, _ = evaluate(filter_detections(found))
        pairs = sorted(((iou(r.box, g.box), i, j) for i, r in enumerate(real)
                        for j, g in enumerate(guess)), reverse=True)
        match, used = {}, set()
        for value, i, j in pairs:
            if value >= 0.5 and i not in match and j not in used:
                match[i] = j
                used.add(j)
        for i, r in enumerate(real):
            key = (r.status, guess[match[i]].status if i in match else None)
            table[key] = table.get(key, 0) + 1
        rest = [g for j, g in enumerate(guess) if j not in used]
        extra += len(rest)
        extra_ok += sum(g.status == OK for g in rest)
    return table, extra, extra_ok


def show(name, data):
    t, extra, extra_ok = score(data)
    g = lambda a, b: t.get((a, b), 0)
    clear = sum(v for (a, _), v in t.items() if a != CHECK)
    right = g(OK, OK) + g(VIOLATION, VIOLATION)
    print(f"\n{name}: kişi eşiği {PERSON_CONF}, ekipman eşiği {ITEM_CONF} | {sum(t.values())} kişi, "
          f"net {clear}, doğru {right} (%{100 * right / clear:.1f}), fazladan kutu {extra} (uygun: {extra_ok})")
    for a in (VIOLATION, OK, CHECK):
        print(f"  etiket {a:13s} toplam {sum(v for (x, _), v in t.items() if x == a):3d} | "
              f"uygun değil {g(a, VIOLATION):3d} | uygun {g(a, OK):3d} | "
              f"kontrol edin {g(a, CHECK):3d} | bulunamadı {g(a, None):3d}")


if __name__ == "__main__":
    from ultralytics import YOLO
    base = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "css-data"
    model = YOLO(ROOT / "models" / "best.pt")
    for split in ("valid", "test"):
        show(split, load_split(model, base / split))

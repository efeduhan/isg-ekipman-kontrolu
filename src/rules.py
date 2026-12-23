"""Bulunan ekipmanları kişilerle eşleştirir ve bölge kuralını uygular."""

from dataclasses import dataclass, field

CLASS_NAMES = [
    "Hardhat", "Mask", "NO-Hardhat", "NO-Mask", "NO-Safety Vest",
    "Person", "Safety Cone", "Safety Vest", "machinery", "vehicle",
]

# ekipman adı -> (var etiketi, yok etiketi)
EQUIPMENT = {
    "baret": ("Hardhat", "NO-Hardhat"),
    "yelek": ("Safety Vest", "NO-Safety Vest"),
}

AREAS = {
    "Şantiye: baret ve yelek": ("baret", "yelek"),
    "Depo: yalnız yelek": ("yelek",),
}

OK, VIOLATION, CHECK = "uygun", "uygun değil", "kontrol edin"

# Eşikler doğrulama setinde seçildi: ekipman için düşük eşik "kontrol edin" sayısını azaltıyor.
PERSON_CONF = 0.35
ITEM_CONF = 0.10
# "Yok" güveni "var" güveninin bu oranına ulaşırsa model kararsız sayılır ve "var" denmez.
CONFLICT_RATIO = 0.30
# Bu kadar emin bir "yok", komşudan karışan güçlü bir "var" olsa bile ihlal sayılır.
STRONG_ABSENT = 0.70


@dataclass
class Detection:
    label: str
    confidence: float
    box: tuple  # (x1, y1, x2, y2)


@dataclass
class Person:
    box: tuple
    items: dict = field(default_factory=dict)  # ekipman -> "var" | "yok" | "belirsiz"
    status: str = CHECK
    near_machine: bool = False


def _center(box):
    return (box[0] + box[2]) / 2, (box[1] + box[3]) / 2


def _owner(item_box, person_boxes):
    """Merkezi kişi kutusunda olan kişilerden yatayda en yakın olanın sırası."""
    cx, cy = _center(item_box)
    candidates = []
    for i, (x1, y1, x2, y2) in enumerate(person_boxes):
        margin = 0.1 * (y2 - y1)  # baret kişi kutusunun biraz üstüne taşabilir
        if x1 <= cx <= x2 and y1 - margin <= cy <= y2:
            candidates.append((abs(cx - (x1 + x2) / 2), i))
    return min(candidates)[1] if candidates else None


def _is_near(person_box, machine_box, ratio):
    gap_x = max(machine_box[0] - person_box[2], person_box[0] - machine_box[2], 0)
    gap_y = max(machine_box[1] - person_box[3], person_box[1] - machine_box[3], 0)
    limit = ratio * (person_box[3] - person_box[1])
    return (gap_x ** 2 + gap_y ** 2) ** 0.5 <= limit


def _decide(scores):
    """Bir ekipmanın "var"/"yok" güvenlerinden kararı verir; çelişki varsa "belirsiz"."""
    if scores is None:
        return "belirsiz"
    if scores["yok"] >= min(scores["var"], STRONG_ABSENT):
        return "yok"
    if scores["yok"] >= CONFLICT_RATIO * scores["var"]:
        return "belirsiz"
    return "var"


def filter_detections(detections, person_conf=PERSON_CONF, item_conf=ITEM_CONF):
    """Ekipman etiketlerine düşük, kişi ve araçlara yüksek güven eşiği uygular."""
    items = {label for pair in EQUIPMENT.values() for label in pair}
    return [d for d in detections
            if d.confidence >= (item_conf if d.label in items else person_conf)]


def evaluate(detections, required=("baret", "yelek"), near_ratio=0.5):
    """(kişiler, kimseyle eşleşmeyen ihlaller) döndürür."""
    people = [Person(d.box) for d in detections if d.label == "Person"]
    boxes = [p.box for p in people]
    evidence = [{} for _ in people]  # ekipman -> {"var": güven, "yok": güven}
    unmatched = []

    for det in detections:
        for name, (positive, negative) in EQUIPMENT.items():
            if det.label not in (positive, negative):
                continue
            owner = _owner(det.box, boxes)
            if owner is None:
                # Kişi bulunamasa da görülen ihlal kaybolmasın
                # Sahipsiz kutular için düşük güvenli tahminlere uyarı verilmez
                if det.label == negative and name in required and det.confidence >= PERSON_CONF:
                    unmatched.append((name, det))
                continue
            state = "var" if det.label == positive else "yok"
            scores = evidence[owner].setdefault(name, {"var": 0.0, "yok": 0.0})
            scores[state] = max(scores[state], det.confidence)

    machines = [d.box for d in detections if d.label in ("machinery", "vehicle")]
    for person, found in zip(people, evidence):
        person.items = {n: _decide(found.get(n)) for n in required}
        states = person.items.values()
        if "yok" in states:
            person.status = VIOLATION
        elif all(s == "var" for s in states):
            person.status = OK
        else:
            person.status = CHECK
        person.near_machine = any(_is_near(person.box, m, near_ratio) for m in machines)

    people.sort(key=lambda p: p.box[0])  # soldan sağa numaralandır
    return people, unmatched


def overall(people, unmatched):
    """Fotoğrafın tamamı için tek karar; kişi de ihlal de yoksa None."""
    if unmatched or any(p.status == VIOLATION for p in people):
        return VIOLATION
    if any(p.status == CHECK for p in people):
        return CHECK
    return OK if people else None

"""İnternet gerektirmeyen rapor metni."""

from .rules import CHECK, OK, VIOLATION


def build_report(people, unmatched, area):
    if not people and not unmatched:
        return f"{area}\nFotoğrafta kişi bulunamadı. Fotoğrafı gözle kontrol edin."

    counts = {s: sum(p.status == s for p in people) for s in (OK, VIOLATION, CHECK)}
    lines = [
        area,
        f"Kişi: {len(people)} | Uygun: {counts[OK]} | "
        f"Uygun değil: {counts[VIOLATION]} | Kontrol edin: {counts[CHECK]}",
    ]
    for number, person in enumerate(people, start=1):
        missing = [n for n, s in person.items.items() if s == "yok"]
        unsure = [n for n, s in person.items.items() if s == "belirsiz"]
        if missing:
            lines.append(f"Kişi {number}: {' ve '.join(missing)} eksik. Alana girmeden takmalı.")
        if unsure:
            lines.append(f"Kişi {number}: {' ve '.join(unsure)} konusunda emin olunamadı, gözle kontrol edin.")
        if person.near_machine:
            lines.append(f"Kişi {number}: iş makinesine veya araca yakın görünüyor (yaklaşık).")
    for name, _ in unmatched:
        lines.append(f"Kişi kutusuyla eşleşmeyen bir ihlal var: {name} yok.")
    return "\n".join(lines)

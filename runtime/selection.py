"""Per-zone catalogue results and explicit design decisions."""
import json
import catalog


def shortlist(db, terms):
    if not db or not db.is_file():
        raise ValueError("Нет каталога. Выполни robloxset install.")
    found = {}
    for term in dict.fromkeys(terms):
        matches = [(label, row) for cat, label, row in catalog.query(db, [term], -1)
                   if cat == "Models" and row.get("preview")]
        matches.sort(key=lambda pair: -float(pair[1].get("score") or 0))
        found[term] = [label for label, _ in matches[:6]]
        print(term, "·", len(matches))
        for label, row in matches[:6]:
            print(label, row.get("dims_studs"), db.parent / "assets" / row["preview"])
    return found


def select(found, names, skip):
    reason = (skip or "").strip()
    if bool(names) == bool(reason):
        raise ValueError("Укажи имена моделей или --skip с обоснованием")
    candidates = {name for items in found.values() for name in items}
    if not found or not set(names) <= candidates:
        raise ValueError("Сначала выполни map shortlist с нужными моделями")
    return dict(models=names, reason=reason)


def ready(path):
    if not path.is_file():
        return False
    data = json.loads(path.read_text(encoding="utf-8"))
    return bool(data.get("queries") and data.get("decision"))

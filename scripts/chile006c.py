"""Extract outgoing industrial generator reports from Chile SINADER."""
from collections.abc import Callable
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re

from scripts.chile006b import LEVELS, WASTE_CODE, vu_id, workbook_rows

WOOD_TREATMENT = "reciclaje de madera que no contiene sustancias peligrosas"
GROUPS = (
    "wood_and_recycling",
    "wood_recycling_treatment",
    "170201_recycling",
    "wood_treatment_and_170201_recycling",
)


def extract(path: Path, emit: Callable[[dict], None]) -> dict[str, int]:
    """Emit reports in workbook order and count first-failure exclusions."""
    counts = dict.fromkeys((
        "input_rows", "emitted_rows", "excluded_year", "excluded_role",
        "excluded_direction", "excluded_invalid_tonnes", "excluded_nonpositive_tonnes",
        "excluded_invalid_endpoint", "excluded_self_pair", "excluded_invalid_ler",
    ), 0)
    pairs = {group: set() for group in GROUPS}
    for source_row, row in enumerate(workbook_rows(path), start=1):
        counts["input_rows"] += 1
        if row.get("año") != "2025":
            counts["excluded_year"] += 1
            continue
        if row.get("rol_establecimiento") != "Generador Industrial":
            counts["excluded_role"] += 1
            continue
        if row.get("tipo_recepcion") != "2":
            counts["excluded_direction"] += 1
            continue
        try:
            tonnes = Decimal(row.get("cantidad_toneladas", ""))
        except InvalidOperation:
            counts["excluded_invalid_tonnes"] += 1
            continue
        if not tonnes.is_finite():
            counts["excluded_invalid_tonnes"] += 1
            continue
        if tonnes <= 0:
            counts["excluded_nonpositive_tonnes"] += 1
            continue
        origin = vu_id(row.get("id_vu", ""))
        destination = vu_id(row.get("trazabilidad__id_vu", ""))
        if origin is None or destination is None:
            counts["excluded_invalid_endpoint"] += 1
            continue
        if origin == destination:
            counts["excluded_self_pair"] += 1
            continue
        ler = row.get("LER", "")
        match = WASTE_CODE.match(ler)
        material = ler.partition("|")[2].strip()
        if not match or not material:
            counts["excluded_invalid_ler"] += 1
            continue
        code = re.sub(r"\s+", "", match[1])
        if not re.fullmatch(r"[0-9]{6}\*?", code):
            counts["excluded_invalid_ler"] += 1
            continue

        treatments = [row.get(field, "") for field in LEVELS]
        emit({
            "source_row": source_row, "origin_id": origin, "destination_id": destination,
            "tonnes": str(tonnes), "code": code, "material": material, "treatments": treatments,
        })
        counts["emitted_rows"] += 1
        pair = (origin, destination)
        recycling = any(re.search(r"\breciclaje\b", label, re.IGNORECASE) for label in treatments)
        if recycling and re.search(r"\bmadera\b", material, re.IGNORECASE):
            pairs["wood_and_recycling"].add(pair)
        if any(WOOD_TREATMENT in label.casefold() for label in treatments):
            pairs["wood_recycling_treatment"].add(pair)
        if code == "170201" and recycling:
            pairs["170201_recycling"].add(pair)

    pairs["wood_treatment_and_170201_recycling"] = (
        pairs["wood_recycling_treatment"] & pairs["170201_recycling"]
    )
    for group, values in pairs.items():
        counts[f"{group}_pairs"] = len(values)
        counts[f"{group}_destinations"] = len({destination for _, destination in values})
    return counts

"""Aggregate Chile SINADER workbook audit."""
import argparse
from collections import Counter, defaultdict
import hashlib
import math
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

LEVELS = tuple(f"tratamiento_n{level}_name" for level in (1, 2, 3))
FIELDS = {"cantidad_toneladas", "año", "tipo_recepcion", "rol_establecimiento", "id_vu",
          "trazabilidad__id_vu", "LER", *LEVELS}
WASTE_CODE = re.compile(r"^(\d{2}\s+\d{2}\s+\d{2}\s*\*?)\s*\|")


def workbook_rows(path, fields=FIELDS):
    """Parse the Datos worksheet without retaining worksheet elements."""
    with ZipFile(path) as book:
        sheets = ET.fromstring(book.read("xl/workbook.xml"))
        sheet = next(s for s in sheets.findall(".//{*}sheet") if s.get("name") == "Datos")
        rel_id = next(value for key, value in sheet.attrib.items() if key.endswith("}id"))
        rels = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        target = next(x.attrib["Target"] for x in rels if x.get("Id") == rel_id)
        location = target.lstrip("/") if target.startswith("/") else f"xl/{target}"
        strings = []
        if "xl/sharedStrings.xml" in book.namelist():
            shared = ET.fromstring(book.read("xl/sharedStrings.xml"))
            strings = ["".join(t.text or "" for t in si.iterfind(".//{*}t")) for si in shared]
        with book.open(location) as stream:
            columns = None
            for event, element in ET.iterparse(stream, events=("start", "end")):
                if event == "start" and element.tag.endswith("}sheetData"):
                    sheet_data = element
                if event != "end" or not element.tag.endswith("}row"):
                    continue
                values = {}
                for cell in element:
                    column = cell.get("r", "").rstrip("0123456789")
                    if not column or (columns is not None and column not in columns):
                        continue
                    value = cell.findtext("{*}v", "")
                    kind = cell.get("t")
                    if kind == "s":
                        value = strings[int(value)]
                    elif kind == "inlineStr":
                        value = "".join(t.text or "" for t in cell.iterfind(".//{*}t"))
                    values[column] = value.strip()
                if columns is None:
                    columns = {column: name for column, name in values.items() if name in fields}
                    if set(columns.values()) != fields:
                        raise ValueError(f"Missing audit columns: {sorted(fields - set(columns.values()))}")
                elif values.get(next(c for c, n in columns.items() if n == "año")):
                    yield {columns[column]: value for column, value in values.items()}
                sheet_data.remove(element)


def vu_id(value):
    if re.fullmatch(r"[0-9]+(?:\.0+)?", value):
        number = int(value.split(".")[0])
        if number > 0:
            return number
    return None


def profile(rows):
    counts = Counter()
    years, roles, directions, endpoint_status = Counter(), Counter(), Counter(), Counter()
    treatment = {field: Counter() for field in LEVELS}
    waste, wood_codes = set(), set()
    pairs = defaultdict(set)
    strata = defaultdict(Counter)
    positive = defaultdict(set)
    positive_rows = Counter()
    for row in rows:
        counts["rows"] += 1
        years[row["año"]] += 1
        role = row.get("rol_establecimiento") or "(missing)"
        direction = {"1": "incoming", "2": "outgoing"}.get(
            row.get("tipo_recepcion"), "missing_or_unknown"
        )
        roles[role] += 1
        directions[direction] += 1
        stratum = strata[f"{role} / {direction}"]
        stratum["rows"] += 1

        labels = [row.get(field) or "(missing)" for field in LEVELS]
        for field, label in zip(LEVELS, labels):
            treatment[field][label] += 1
        recycling = any(re.search(r"\breciclaje\b", label, re.IGNORECASE) for label in labels)
        ler = row.get("LER", "")
        code_match = WASTE_CODE.match(ler)
        wood = bool(code_match and re.search(r"\bmadera\b", ler.split("|", 1)[1], re.IGNORECASE))
        if code_match:
            code = re.sub(r"\s+", "", code_match[1])
            waste.add(code)
            if wood:
                wood_codes.add(code)
        else:
            counts["missing_or_unparseable_ler_rows"] += 1
        groups = ["all"]
        if recycling:
            groups.append("recycling")
        if wood:
            groups.append("wood")
        if recycling and wood:
            groups.append("wood_and_recycling")
        for group in groups[1:]:
            counts[f"{group}_rows"] += 1

        reporting_value = row.get("id_vu", "")
        other_value = row.get("trazabilidad__id_vu", "")
        start, other = vu_id(reporting_value), vu_id(other_value)
        for side, value, valid in (("reporting", reporting_value, start),
                                   ("trace", other_value, other)):
            state = "valid" if valid else ("missing" if not value else "sentinel_or_invalid")
            endpoint_status[f"{side}_{state}"] += 1
        if not start or not other:
            status = "missing_or_invalid_endpoint_rows"
        elif start == other:
            status = "self_pair_rows"
        elif direction == "missing_or_unknown":
            status = "unknown_direction_rows_with_distinct_endpoints"
        else:
            status = "valid_directed_pair_rows"
            pair = (other, start) if direction == "incoming" else (start, other)
            for group in groups:
                pairs[group].add(pair)
            try:
                tonnes = float(row.get("cantidad_toneladas", ""))
            except ValueError:
                tonnes = 0
            if math.isfinite(tonnes) and tonnes > 0:
                labels_lower = " ".join(labels).casefold()
                if "reciclaje de madera que no contiene sustancias peligrosas" in labels_lower:
                    groups.append("wood_recycling_treatment")
                if code_match and code == "170201" and recycling:
                    groups.append("170201_recycling")
                for key in groups:
                    positive[key].add(pair)
                    positive_rows[key] += 1
            pairs[f"stratum:{role} / {direction}"].add(pair)
        counts[status] += 1
        stratum[status] += 1

    for key, entry in strata.items():
        entry["distinct_directed_pairs"] = len(pairs[f"stratum:{key}"])
    return {
        "positive_tonnage": {
            key: {"rows": positive_rows[key], "pairs": len(value),
                  "origins": len({a for a, _ in value}), "destinations": len({b for _, b in value})}
            for key, value in positive.items()
        },
        "counts": counts,
        "years": years,
        "roles": roles,
        "directions": directions,
        "endpoint_status": endpoint_status,
        "rows_by_role_and_direction": strata,
        "treatment_label_rows_by_level": treatment,
        "distinct_ler_codes": len(waste),
        "distinct_wood_ler_codes": len(wood_codes),
        "distinct_directed_pairs": {
            group: len(pairs[group]) for group in ("all", "recycling", "wood", "wood_and_recycling")
        },
    }


def audit(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"filename": path.name, "sha256": digest, "sheet": "Datos",
            **profile(workbook_rows(path))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipient", type=Path, required=True)
    parser.add_argument("--generator", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = {
        "scope": "Independent worksheet profiles. Rows are declarations or waste lines, and pair counts represent reported connections rather than verified reuse.",
        "direction_rule": "Resumen documents tipo_recepcion 1 as trace facility to reporter and 2 as reporter to trace facility. A trace facility can be an intermediary.",
        "pair_rule": "As-listed direction with two positive integral VU identifiers, excluding self-links. Positive format alone does not establish registry validity.",
        "recycling_rule": "Word reciclaje in a treatment label at any level. Other valorización labels are not assumed to be recycling.",
        "positive_tonnage_rule": "Finite, positive reported or estimated tonnes plus the same pair test. wood_recycling_treatment requires the explicit nonhazardous wood recycling label. 170201_recycling requires that LER code and a recycling label.",
        "wood_rule": "Word madera in the LER waste description; may include mixtures or treated wood.",
        "recipient": audit(args.recipient),
    }
    if args.generator:
        result["generator"] = audit(args.generator)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()

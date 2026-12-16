"""Train fixed waste-code rankings on the earlier workbook and score the later one."""

import argparse
import hashlib
import json
import posixpath
import re
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

if __package__:
    from .supply004 import HEADER, NS, SHRINKAGE, collect, fit
else:
    from supply004 import HEADER, NS, SHRINKAGE, collect, fit

SOURCE_SHA256 = {
    "earlier": "dded0d7c63f4a3ca1c3f96d337220d102edb7c567cc47a6bb60c0336e72ba139",
    "later": "6a233bbc802fe6755aa3d3cf521d40a74187774e32693173b268427d2abe3ca7",
}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def waste_rows(path):
    with ZipFile(path) as archive:
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        relationships = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        targets = {item.get("Id"): item.get("Target") for item in relationships}
        matching = [
            sheet for sheet in workbook.iter(NS + "sheet")
            if re.fullmatch(r"\d{4} Waste Transfers", sheet.get("name", ""), re.I)
        ]
        if len(matching) != 1:
            raise ValueError("Expected one annual Waste Transfers sheet")
        target = targets[matching[0].get(REL + "id")]
        member = target.lstrip("/") if target.startswith("/") else posixpath.normpath(
            posixpath.join("xl", target)
        )
        strings = []
        if "xl/sharedStrings.xml" in archive.namelist():
            strings = [
                "".join(node.text or "" for node in item.iter(NS + "t"))
                for item in ET.fromstring(archive.read("xl/sharedStrings.xml"))
            ]
        expected = {name: key for key, name in HEADER.items()}
        mapping = None
        with archive.open(member) as sheet_file:
            for _, row in ET.iterparse(sheet_file, events=("end",)):
                if row.tag != NS + "row":
                    continue
                values = {}
                for cell in row:
                    column = cell.attrib["r"].rstrip("0123456789")
                    if mapping is not None and column not in mapping:
                        continue
                    value = cell.findtext(NS + "v", "")
                    kind = cell.get("t")
                    if kind == "s":
                        value = strings[int(value)]
                    elif kind == "inlineStr":
                        value = "".join(node.text or "" for node in cell.iter(NS + "t"))
                    elif kind == "e":
                        continue
                    values[column] = value.strip()
                row.clear()
                if mapping is None:
                    candidate = {
                        column: expected[value.upper()] for column, value in values.items()
                        if value.upper() in expected
                    }
                    if len(candidate) == len(HEADER) and set(candidate.values()) == set(HEADER):
                        mapping = candidate
                        yield 10, HEADER.copy()
                else:
                    yield 11, {mapping[column]: value for column, value in values.items()}
        if mapping is None:
            raise ValueError("Waste Transfers sheet lacks the expected column headings")


def later_unlinked(earlier, later):
    links = defaultdict(list)
    for year, permits in enumerate((earlier, later)):
        for permit_id, permit in permits.items():
            identity = (year, permit_id)
            links[("permit", permit_id)].append(identity)
            for value in permit.operators:
                links[("operator", value)].append(identity)
            for value in permit.postcodes:
                links[("postcode", value)].append(identity)

    neighbors = defaultdict(list)
    for first, *others in links.values():
        for other in others:
            neighbors[first].append(other)
            neighbors[other].append(first)
    connected = {(0, permit_id) for permit_id in earlier}
    pending = list(connected)
    while pending:
        current = pending.pop()
        for other in neighbors[current]:
            if other not in connected:
                connected.add(other)
                pending.append(other)
    return {permit_id for permit_id in later if (1, permit_id) not in connected}


def eligible_ids(permits):
    return sorted(
        permit_id for permit_id, permit in permits.items()
        if permit.labels and len(permit.industries) == 1
    )


def evaluate_temporal(earlier, later):
    training = eligible_ids(earlier)
    testing = eligible_ids(later)
    if not training or not testing:
        raise ValueError("Both years must have eligible permits")
    new = later_unlinked(earlier, later)
    training_codes = set().union(*(earlier[permit_id].labels for permit_id in training))
    training_industries = {next(iter(earlier[permit_id].industries)) for permit_id in training}
    training_sectors = {sector for sector, _ in training_industries}
    baseline, rank = fit(earlier, training)
    rankings = {}
    subsets = {"all": testing, "new": [permit_id for permit_id in testing if permit_id in new]}
    summary = {}
    for name, permit_ids in subsets.items():
        totals = Counter()
        for permit_id in permit_ids:
            permit = later[permit_id]
            industry = next(iter(permit.industries))
            if industry not in rankings:
                rankings[industry] = rank(industry)
            totals["seen_sector_fraction"] += industry[0] in training_sectors
            totals["seen_sector_subsector_fraction"] += industry in training_industries
            totals["seen_code_macro_recall"] += len(permit.labels & training_codes) / len(permit.labels)
            for model, codes in (("global", baseline), ("hierarchical", rankings[industry])):
                hits = len(permit.labels.intersection(codes))
                totals[f"{model}_hit_at_5"] += bool(hits)
                totals[f"{model}_macro_recall_at_5"] += hits / len(permit.labels)
        summary[name] = {
            "eligible_permits": len(permit_ids),
            "fraction_of_all_later_permits": len(permit_ids) / len(later),
            "fraction_of_eligible_later_permits": len(permit_ids) / len(testing),
            "scores": {metric: value / len(permit_ids) for metric, value in sorted(totals.items())},
        }
    return {
        "shrinkage_pseudo_permits": SHRINKAGE,
        "earlier_permits": len(earlier),
        "earlier_eligible_permits": len(training),
        "later_permits": len(later),
        "later_unlinked_permits": len(new),
        "subsets": summary,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("earlier", type=Path)
    parser.add_argument("later", type=Path)
    args = parser.parse_args()
    for role, path in (("earlier", args.earlier), ("later", args.later)):
        with path.open("rb") as file:
            actual = hashlib.file_digest(file, "sha256").hexdigest()
        if actual != SOURCE_SHA256[role]:
            parser.error(f"Unexpected SHA-256 for the {role} workbook")
    earlier, earlier_counts = collect(waste_rows(args.earlier))
    later, later_counts = collect(waste_rows(args.later))
    summary = evaluate_temporal(earlier, later)
    summary["source_sha256"] = SOURCE_SHA256
    summary["earlier_input"] = dict(earlier_counts)
    summary["later_input"] = dict(later_counts)
    report = json.dumps(summary, indent=2) + "\n"
    destination = Path(__file__).resolve().parents[1] / "data" / "004"
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "temporal004_metrics.json").write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()

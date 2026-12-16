"""Evaluate same-year reported outgoing waste-code rankings on held-out groups."""

import argparse
import csv
import heapq
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
HEADER = {
    "A": "AUTHORISATION ID / PERMIT ID",
    "C": "OPERATOR NAME",
    "E": "SITE POSTCODE",
    "K": "EWC ID",
    "O": "RELEASE LEVEL",
    "P": "REGULATED INDUSTRY SECTOR",
    "Q": "REGULATED INDUSTRY SUB SECTOR",
}
EWC_CHAPTERS = {f"{chapter:02}" for chapter in range(1, 21)}
POSTCODE = re.compile(r"(?:GIR0AA|[A-Z]{1,2}[0-9][0-9A-Z]?[0-9][ABD-HJLNP-UW-Z]{2})")
SHRINKAGE = 20


@dataclass
class Permit:
    operators: set[str] = field(default_factory=set)
    postcodes: set[str] = field(default_factory=set)
    industries: set[tuple[str, str]] = field(default_factory=set)
    labels: set[str] = field(default_factory=set)


def worksheets_rows(workbook):
    with ZipFile(workbook) as archive:
        with archive.open("xl/sharedStrings.xml") as strings_file:
            strings = [
                "".join(node.text or "" for node in item.iter(NS + "t"))
                for item in ET.parse(strings_file).getroot()
            ]
        with archive.open("xl/worksheets/sheet2.xml") as sheet:
            for _, row in ET.iterparse(sheet, events=("end",)):
                if row.tag != NS + "row":
                    continue
                row_number = int(row.attrib["r"])
                values = {}
                if row_number >= 10:
                    for cell in row:
                        column = cell.attrib["r"].rstrip("0123456789")
                        if column not in HEADER:
                            continue
                        kind = cell.get("t")
                        value = cell.findtext(NS + "v", "")
                        if kind == "s":
                            value = strings[int(value)]
                        elif kind == "inlineStr":
                            value = "".join(cell.find(NS + "is").itertext())
                        elif kind == "e":
                            continue
                        values[column] = value.strip()
                    yield row_number, values
                row.clear()


def normalize(value):
    return " ".join(re.findall(r"[^\W_]+", value.casefold()))


def collect(rows):
    permits = defaultdict(Permit)
    counts = Counter()
    for number, row in rows:
        if number == 10:
            if row != HEADER:
                raise ValueError("Unexpected header on waste transfer sheet")
            continue
        if not any(row.values()):
            continue
        counts["rows"] += 1
        permit_id = row.get("A", "").strip().upper()
        if not permit_id:
            counts["rows_without_permit"] += 1
            continue
        permit = permits[permit_id]
        operator = normalize(row.get("C", ""))
        if operator and operator not in {"n a", "unknown", "not applicable"}:
            permit.operators.add(operator)
        postcode = re.sub(r"\s", "", row.get("E", "").upper())
        if POSTCODE.fullmatch(postcode):
            permit.postcodes.add(postcode)
        sector = normalize(row.get("P", ""))
        subsector = normalize(row.get("Q", ""))
        if sector:
            permit.industries.add((sector, subsector))
        code = re.sub(r"\s", "", row.get("K", ""))
        if not re.fullmatch(r"[0-9]{6}\*?", code) or code[:2] not in EWC_CHAPTERS:
            counts["rows_without_valid_ewc"] += 1
            continue
        permit.labels.add(code.removesuffix("*"))
        if "threshold" in row.get("O", "").casefold():
            counts["threshold_rows_with_valid_ewc"] += 1
    return permits, counts


def connected_groups(permits):
    parent = {permit_id: permit_id for permit_id in permits}

    def root(permit_id):
        while parent[permit_id] != permit_id:
            parent[permit_id] = parent[parent[permit_id]]
            permit_id = parent[permit_id]
        return permit_id

    seen = {}
    for permit_id, permit in sorted(permits.items()):
        for kind, values in (("operator", permit.operators), ("postcode", permit.postcodes)):
            for value in sorted(values):
                other = seen.setdefault((kind, value), permit_id)
                left, right = sorted((root(other), root(permit_id)))
                parent[right] = left

    groups = defaultdict(list)
    for permit_id, permit in sorted(permits.items()):
        if permit.labels and len(permit.industries) == 1:
            groups[root(permit_id)].append(permit_id)
    return groups


def split_groups(groups, count):
    if count < 2 or count > len(groups):
        raise ValueError("Require between two folds and the number of eligible groups")
    folds = [[] for _ in range(count)]
    sizes = [(0, index) for index in range(count)]
    for group in sorted(groups.values(), key=lambda ids: (-len(ids), ids[0])):
        size, index = heapq.heappop(sizes)
        folds[index].extend(group)
        heapq.heappush(sizes, (size + len(group), index))
    return folds


def fit(permits, training):
    frequency = Counter()
    counts = Counter()
    conditional = defaultdict(Counter)
    for permit_id in training:
        permit = permits[permit_id]
        frequency.update(permit.labels)
        sector, subsector = next(iter(permit.industries))
        for key in ((sector,), (sector, subsector)):
            counts[key] += 1
            conditional[key].update(permit.labels)

    global_rank = sorted(frequency, key=lambda code: (-frequency[code], code))[:5]

    def rank(industry):
        sector, subsector = industry
        sector_key = (sector,)
        sector_frequency = conditional[sector_key]
        subsector_frequency = conditional[industry]

        def score(code):
            global_probability = frequency[code] / len(training)
            sector_probability = (
                sector_frequency[code] + SHRINKAGE * global_probability
            ) / (counts[sector_key] + SHRINKAGE)
            if not subsector:
                return sector_probability
            return (
                subsector_frequency[code] + SHRINKAGE * sector_probability
            ) / (counts[industry] + SHRINKAGE)

        return sorted(frequency, key=lambda code: (-score(code), -frequency[code], code))[:5]

    return global_rank, rank


def evaluate(permits, groups, fold_count):
    folds = split_groups(groups, fold_count)
    group_by_permit = {
        permit_id: group for group, ids in groups.items() for permit_id in ids
    }
    eligible = sorted(group_by_permit)
    predictions = []
    fold_sizes = []
    scores = {model: Counter() for model in ("global", "hierarchical")}
    for number, held_out in enumerate(folds, 1):
        held_out_set = set(held_out)
        training = [permit_id for permit_id in eligible if permit_id not in held_out_set]
        global_rank, rank = fit(permits, training)
        fold_sizes.append({
            "permits": len(held_out),
            "groups": len({group_by_permit[permit_id] for permit_id in held_out}),
            "training_permits": len(training),
        })
        rankings = {}
        for permit_id in held_out:
            permit = permits[permit_id]
            industry = next(iter(permit.industries))
            if industry not in rankings:
                rankings[industry] = rank(industry)
            hierarchical = rankings[industry]
            for model, predicted in (("global", global_rank), ("hierarchical", hierarchical)):
                hits = len(permit.labels.intersection(predicted))
                scores[model]["hit_at_5"] += bool(hits)
                scores[model]["macro_recall_at_5"] += hits / len(permit.labels)
            predictions.append((number, permit_id, group_by_permit[permit_id],
                                *industry, " ".join(sorted(permit.labels)),
                                " ".join(global_rank), " ".join(hierarchical)))
    return {
        "eligible_permits": len(eligible),
        "eligible_groups": len(groups),
        "largest_group_permits": max(map(len, groups.values())),
        "distinct_eligible_codes": len(set().union(*(permits[key].labels for key in eligible))),
        "folds": fold_sizes,
        "shrinkage_pseudo_permits": SHRINKAGE,
        "metrics": {
            model: {metric: total / len(eligible) for metric, total in totals.items()}
            for model, totals in scores.items()
        },
    }, predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--folds", type=int, default=5)
    args = parser.parse_args()
    permits, counts = collect(worksheets_rows(args.workbook))
    groups = connected_groups(permits)
    summary, predictions = evaluate(permits, groups, args.folds)
    summary["input"] = dict(sorted(counts.items()))
    summary["input"]["permits"] = len(permits)
    summary["input"]["permits_without_labels"] = sum(not item.labels for item in permits.values())
    summary["input"]["permits_with_labels_missing_industry"] = sum(
        bool(item.labels) and not item.industries for item in permits.values()
    )
    summary["input"]["permits_with_labels_conflicting_industry"] = sum(
        bool(item.labels) and len(item.industries) > 1 for item in permits.values()
    )
    output = Path(__file__).resolve().parents[1] / "data" / "004"
    output.mkdir(parents=True, exist_ok=True)
    report = json.dumps(summary, indent=2) + "\n"
    (output / "supply004_metrics.json").write_text(report, encoding="utf-8")
    with (output / "supply004_predictions.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(("fold", "permit", "group", "sector", "subsector",
                         "observed", "global_top5", "hierarchical_top5"))
        writer.writerows(predictions)
    print(report, end="")


if __name__ == "__main__":
    main()

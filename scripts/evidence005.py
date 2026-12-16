"""Inventory local evidence and audit overlaps without opening evaluation data."""
import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

from scripts.evidence004 import normalize

ROOT = Path(__file__).resolve().parents[1]
CONTEXT_HASH = "2be31dadad8fd3eb8853467412cd685988c070f3c6e884363947ae4a117abc6d"
CANDIDATES_HASH = "c6dda00bbf099037d247004607b04de2774d6038a9e34a3010003ee27bfb2e0f"
EVIDENCE_TYPES = {
    "Research demonstration": "research_demonstration",
    "Company-reported use": "company_report",
    "Company product announcement": "company_product_announcement",
    "Published business case": "business_case",
    "Regional government case": "government_case",
    "Public company disclosure": "company_report",
}
CONTEXT_TYPES = {
    "Approach": "scheme_or_initiative",
    "Platform": "platform",
    "Methodology": "methodology",
}
# Locations below match named sites/networks in the supplied context descriptions.
PROJECTS = {
    "Styria": ("symba-10",),
    "Norrkoping": ("symba-8", "symba-26"),
    "Kalundborg": ("symba-35", "symba-137"),
    "Chamusca": ("symba-77",),
}
CONTEXT_PROJECTS = {
    "ULTIMATE": ("symba-69", "symba-105", "symba-106", "symba-116",
                 "symba-124", "symba-127", "symba-130", "symba-137", "symba-150"),
    "Landskrona": ("symba-67", "symba-120"),
    "Créalys Scientific Park": ("symba-34", "symba-36"),
    "Mönsterås": ("symba-38", "symba-39"),
}
USES = {
    "illustration-1": "demonstrated_conversion",
    "illustration-2": "reported_conversion",
    "illustration-3": "reported_substrate_use",
    "illustration-4": "demonstrated_conversion",
    "illustration-5": "announced_conversion",
    "illustration-6": "reported_conversion",
    "illustration-7": "reported_conversion",
    "illustration-8": "reported_conversion",
    "disclosure-1": "reported_mixed_routes",
    "disclosure-2": "reported_intended_reuse",
}
PROCESS_OUTPUT_FAMILIES = {
    "illustration-1": ("material_forming", "moulded_components"),
    "illustration-2": ("feed_processing", "animal_feed"),
    "illustration-3": ("substrate_use", "food"),
    "illustration-4": ("carbonisation", "water_treatment_material"),
    "illustration-5": ("fibre_blending", "paper_packaging"),
    "illustration-6": ("fermentation_and_formulation", "cleaning_product"),
    "illustration-7": ("metal_reworking", "metal_components"),
    "illustration-8": ("joinery", "furniture"),
    "disclosure-1": ("mixed", "mixed"),
    "disclosure-2": ("direct_reuse", "construction_and_training_material"),
}
LIMITATIONS = [
    "This audit uses local source summaries and references. Current operations, purchasing, and availability are unknown.",
    "Illustration and company-report use labels describe the documented scope. SYMBA rows and candidate exchanges are context and receive no verified use label.",
    "Repeated URLs and DOIs indicate shared references. Bibliographies, registers and dataset landing pages can cover many different claims.",
    "Project overlap groups flag named matches for review. A project can describe many different exchanges and the inventory is not exhaustive.",
    "Duplicate claim candidates use exact normalized fields only. Paraphrases and materially different descriptions of the same exchange may remain.",
    "W2RKG was excluded to preserve the evaluation boundary. Its coverage and overlap are unassessed.",
]


def reference_keys(reference):
    for url in [*reference.get("urls", []), reference.get("url", "")]:
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            continue
        host = parts.hostname.removeprefix("www.")
        path = unquote(parts.path).rstrip("/")
        if host in {"doi.org", "dx.doi.org"} and path:
            yield "doi", path.lstrip("/").casefold()
            host, path = "doi.org", path.casefold()
        query = f"?{parts.query}" if parts.query else ""
        yield "url", host + path + query
    for doi in re.findall(r"\b10\.\d{4,9}/[-._;()/:A-Z0-9]+", reference["name"], re.I):
        yield "doi", doi.rstrip(".,;)").casefold()


def collect(context, candidates, candidate_file):
    records = []
    claims = defaultdict(set)
    projects = defaultdict(set)
    for collection in ("illustration", "symba", "disclosure"):
        for record in context[collection]:
            record_id = record["id"]
            if collection == "symba":
                evidence_type = CONTEXT_TYPES[record["category"]]
                # Require the title, place, description and resource mapping to match.
                claim = (record["name"], record["country"], record["description"],
                         json.dumps(record["resources"], sort_keys=True))
            elif collection == "illustration":
                evidence_type = EVIDENCE_TYPES[record["evidence"]]
                claim = tuple(record[field] for field in
                              ("country", "participants", "origin", "material_en", "process", "output"))
            else:
                evidence_type = EVIDENCE_TYPES[record["evidence"]]
                claim = (record["country"], record["company"], record["material_en"], record["report"])
            claims[(collection, tuple(map(normalize, claim)))].add(record_id)
            process, output = PROCESS_OUTPUT_FAMILIES.get(record_id, ("unknown", "unknown"))
            records.append({
                **record, "evidence_type": evidence_type, "use_status": USES.get(record_id, "unknown"),
                "current_status": "unknown", "process_family": process, "output_family": output,
            })

    for row in candidates:
        snapshot = re.fullmatch(r"Kwinana(\d{4})", row["location"])
        record_id = f"isdata-{row['source_row']}"
        claims[("isdata", tuple(normalize(row[field]) for field in
                               ("location", "Supplier", "Transaction", "Accepter", "Attribute")))].add(record_id)
        projects[row["location"]].add(record_id)
        records.append({
            "id": record_id, "collection": "isdata", "evidence_type": "research_case_candidate",
            "use_status": "unknown", "current_status": "unknown",
            "process_family": "unknown", "output_family": "unknown",
            "provenance": {"file": candidate_file, "row": int(row["source_row"]),
                           "line": int(row["source_line"])},
            "references": [{"name": "Candidate dataset", "url": row["source_url"]}],
            "location": row["location"], "supplier": row["Supplier"],
            "material_en": row["Transaction"], "recipient": row["Accepter"],
        })
        if snapshot:
            records[-1]["snapshot_year"] = int(snapshot[1])
    return records, claims, projects


def audit(context, candidates, candidate_file):
    records, claims, candidate_projects = collect(context, candidates, candidate_file)
    references = defaultdict(set)
    for record in records:
        for reference in record["references"]:
            for key in reference_keys(reference):
                references[key].add(record["id"])
    existing_ids = {record["id"] for record in records}
    project_groups = []
    for name, members in {**CONTEXT_PROJECTS, **PROJECTS}.items():
        context_ids = existing_ids.intersection(members)
        candidate_ids = candidate_projects[name]
        if context_ids and len(context_ids) + len(candidate_ids) > 1:
            project_groups.append({"project": name, "record_ids": sorted(context_ids | candidate_ids)})
    shared_references = [
        {"kind": kind, "identifier": key, "record_ids": sorted(ids)}
        for (kind, key), ids in sorted(references.items()) if len(ids) > 1
    ]
    duplicate_claims = [
        {"collection": collection, "record_ids": sorted(ids)}
        for (collection, _), ids in claims.items() if len(ids) > 1
    ]
    summary = {
        "collections": dict(Counter(record["collection"] for record in records)),
        "evidence_types": dict(Counter(record["evidence_type"] for record in records)),
        "use_statuses": dict(Counter(record["use_status"] for record in records)),
        "process_families": dict(Counter(record["process_family"] for record in records)),
        "output_families": dict(Counter(record["output_family"] for record in records)),
        "duplicate_claim_groups": len(duplicate_claims),
        "duplicate_claim_groups_by_collection": dict(Counter(group["collection"] for group in duplicate_claims)),
        "shared_reference_groups": dict(Counter(group["kind"] for group in shared_references)),
        "shared_project_groups": len(project_groups),
        "cross_collection_project_groups": sum(
            any(record_id.startswith("isdata-") for record_id in group["record_ids"])
            for group in project_groups
        ),
        "limitations": LIMITATIONS,
    }
    return summary, {
        "summary": summary, "records": records, "duplicate_claims": duplicate_claims,
        "shared_references": shared_references, "shared_projects": project_groups,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context", type=Path, default=ROOT / "data/004/context.json")
    parser.add_argument("--candidates", type=Path, default=ROOT / "data/external/isdata/byproduct_candidates.csv")
    parser.add_argument("--output", type=Path, default=ROOT / "data/005/evidence.json")
    parser.add_argument("--summary", type=Path, default=ROOT / "experiments/005_quality/evidence.json")
    args = parser.parse_args()
    inputs = {}
    for label, path, expected in (
        ("context", args.context, CONTEXT_HASH),
        ("byproduct_candidates", args.candidates, CANDIDATES_HASH),
    ):
        digest = sha256(path.read_bytes()).hexdigest()
        if digest != expected:
            parser.error(f"{label} SHA-256 mismatch for {path}; the evidence mappings require the audited snapshot")
        inputs[label] = {"file": path.name, "sha256": digest}
    context = json.loads(args.context.read_text(encoding="utf-8"))
    with args.candidates.open(encoding="utf-8", newline="") as handle:
        summary, detail = audit(context, csv.DictReader(handle), args.candidates.name)
    summary["inputs"] = inputs
    for path, result in ((args.output, detail), (args.summary, summary)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

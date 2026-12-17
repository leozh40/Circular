"""Validate new case records and report possible overlaps with prior evidence."""
from collections import defaultdict
import re
import unicodedata

from scripts.evidence005 import CONTEXT_PROJECTS, PROJECTS, reference_keys

EU_COUNTRIES = frozenset(
    "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
)
TEXT_FIELDS = (
    "id", "country", "project", "supplier", "recipient", "location", "original",
    "material", "activity", "output", "evidence", "url", "note",
)
CLAIM_FIELDS = ("country", "project", "supplier", "recipient", "location",
                "material", "activity", "output")
EVIDENCE_TYPES = {"company", "government", "academic", "scheme"}
SCOPES = {'same_site', 'within_group', 'single_installation_or_batch', 'unspecified_or_external'}
GENERIC_WORDS = set(
    "a an and area business buyer case companies company cooperative exchange factory farm "
    "facility food for industrial industry initiative local manufacturer manufacturers "
    "municipal municipality network of operator park partner plant private processing producer "
    "program programme project public recipient recycler recyclers recycling regional scheme "
    "site supplier symbiosis the treatment unknown unspecified various waste wastewater "
    "water unnamed operators partners other users use research academic anonymous".split()
)
GENERIC_NAMES = {"n a", "na", "none", "not disclosed", "not named", "not reported",
                 "not specified", "非公開", "不明", "未公表"}


def _normalize(value):
    text = unicodedata.normalize("NFKC", value).casefold()
    return " ".join(re.findall(r"[^\W_]+", text))


def _specific_name(value):
    name = _normalize(value)
    if name in GENERIC_NAMES:
        return ""
    if not set(name.split()) - GENERIC_WORDS:
        return ""
    return name


def _references(record):
    references = [
        {"name": "", "url": url}
        for url in [record.get("url", ""), *record.get("sources", [])]
    ]
    references.extend({"name": "", **reference} for reference in record.get("references", []))
    return {key for reference in references for key in reference_keys(reference)}


def validate(rows):
    """Raise ValueError on the first invalid row; leave valid input unchanged."""
    if not isinstance(rows, list):
        raise ValueError("Expected a list of case records")
    seen_ids = set()
    claims = {}
    cohort_keys = {}
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"Row {index}: expected an object")
        for field in TEXT_FIELDS:
            if not isinstance(row.get(field), str) or not row[field].strip():
                raise ValueError(f"Row {index}: {field} must be a nonempty string")
        case_id = row["id"]
        if not re.fullmatch(r"[ej][fi][0-9]{2}", case_id):
            raise ValueError(f"{case_id}: invalid case ID")
        if case_id in seen_ids:
            raise ValueError(f"{case_id}: duplicate ID")
        seen_ids.add(case_id)
        cohort = case_id[0]
        countries = EU_COUNTRIES if cohort == "e" else {"JP"}
        if row["country"] not in countries:
            raise ValueError(f"{case_id}: country does not match ID cohort")
        if "year" not in row or (row["year"] is not None and type(row["year"]) is not int):
            raise ValueError(f"{case_id}: year must be an integer or null")
        if row["evidence"] not in EVIDENCE_TYPES:
            raise ValueError(f"{case_id}: unknown evidence type")
        if not isinstance(row.get("scope"), str) or row["scope"] not in SCOPES:
            raise ValueError(f"{case_id}: missing or invalid scope")
        claim = tuple(_normalize(row[field]) for field in CLAIM_FIELDS) + (row["year"],)
        if claim in claims:
            raise ValueError(f"{case_id}: duplicate claim from {claims[claim]}")
        claims[claim] = case_id
        keys = _references(row)
        if not any(kind == "url" for kind, _ in keys):
            raise ValueError(f"{case_id}: expected an HTTP(S) evidence URL")
        for field in ("project", "recipient"):
            name = _specific_name(row[field])
            if name:
                keys.add((field, name))
        for kind, key in sorted(keys):
            opposite_cohort = "j" if cohort == "e" else "e"
            other = cohort_keys.get((opposite_cohort, kind, key))
            if other:
                raise ValueError(f"{case_id}: cross-cohort {kind} overlap with {other} ({key})")
            cohort_keys.setdefault((cohort, kind, key), case_id)


def _contains_name(text, name):
    if len(name) < 4 or name.isdecimal():
        return False
    if any("\u3040" <= char <= "\u9fff" for char in name):
        return name in text
    return f" {name} " in f" {text} "


def overlap_flags(rows, prior):
    """Report candidate matches, with the prior record ID and matching fields."""
    known_projects = defaultdict(list)
    for project_groups in (PROJECTS, CONTEXT_PROJECTS):
        for name, record_ids in project_groups.items():
            for record_id in record_ids:
                known_projects[record_id].append(_normalize(name))

    prior_index = []
    named_fields = ("project", "name", "supplier", "recipient", "location", "company")
    prose_fields = ("description", "participants", "report")
    for record in prior:
        names = [(field, _specific_name(record[field]))
                 for field in named_fields if record.get(field)]
        names.extend(("project", name) for name in known_projects[record["id"]])
        prose = [(field, _normalize(record[field])) for field in prose_fields if record.get(field)]
        prior_index.append((record["id"], _references(record), names, prose))

    flags = []
    for row in rows:
        refs = _references(row)
        names = [(field, _specific_name(row[field]))
                 for field in ("project", "supplier", "recipient", "location")]
        for prior_id, prior_refs, prior_names, prior_prose in prior_index:
            reasons = {f"{kind}: {key}" for kind, key in refs & prior_refs}
            for field, name in names:
                if not name:
                    continue
                for prior_field, prior_name in prior_names:
                    if name == prior_name or _contains_name(prior_name, name) or (
                        prior_field in {"project", "name", "location"}
                        and _contains_name(name, prior_name)
                    ):
                        reasons.add(f"{field} / {prior_field}: {name} / {prior_name}")
                if field != "location":
                    for prior_field, value in prior_prose:
                        if _contains_name(value, name):
                            reasons.add(f"{field} / {prior_field}: {name}")
            if reasons:
                flags.append({"id": row["id"], "prior_id": prior_id, "reasons": sorted(reasons)})
    return flags

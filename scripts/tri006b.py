"""Profile EPA TRI file 3a without exporting raw values or entity identifiers."""

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

MEMBER = "US_3a_2024.txt"
HEADERS = {
    2: "TRIFID",
    6: "CHEMICAL NAME",
    12: "UNIT OF MEASURE",
    41: "REPORTING YEAR",
    105: "OFFSITE RCRA ID NR",
    106: "OFFSITE TRANSFER SEQUENCE NUMBER",
    107: "OFFSITE NAME",
    130: "FRS ID  TRANSFER LOCATION",
    174: "OFFSITE OTHER REUSE OR RECOVERY M26 LBS",
    175: "OFFSITE OTHER REUSE OR RECOVERY M26 BOE",
    198: "TOTAL AMOUNT TRANSFERRED OFFSITE FOR TREATMENT",
}
PLACEHOLDERS = {
    "", "NA", "N/A", "N.A.", "NONE", "NULL", "UNKNOWN", "NOT APPLICABLE",
    "NOT AVAILABLE", "NOT REPORTED", "UNAVAILABLE", "NO DATA", "-", "--",
}
RCRA_FORMAT = re.compile(r"[A-Z]{2}[A-Z0-9][0-9]{9}")


def valid_receiver_id(value):
    return bool(RCRA_FORMAT.fullmatch(value)) and len(set(value[3:])) > 1


def profile(rows):
    header = next(rows, [])
    if (
        len(header) != 199
        or any(not name.startswith(f"{i}. ") for i, name in enumerate(header[:198], 1))
        or any(header[i - 1] != f"{i}. {name}" for i, name in HEADERS.items())
        or not re.fullmatch(r"[0-9]{8}", header[-1])
    ):
        raise ValueError("Unexpected EPA TRI file 3a header")

    row_count = named_count = id_count = 0
    reporters, receiver_ids, pairs = set(), set(), set()
    units = Counter()
    for line_number, row in enumerate(rows, start=2):
        if len(row) != len(header) or row[40] != "2024" or row[-1]:
            raise ValueError(f"Unexpected record structure or year on line {line_number}")
        row_count += 1
        reporter = row[1].strip().upper()
        receiver_name = row[106].strip().upper()
        receiver_id = row[104].strip().upper()
        unit = row[11].strip().upper()
        units[unit if unit in {"POUNDS", "GRAMS"} else "OTHER_OR_MISSING"] += 1
        named_count += receiver_name not in PLACEHOLDERS
        valid_reporter = reporter not in PLACEHOLDERS
        if valid_reporter:
            reporters.add(reporter)
        if valid_receiver_id(receiver_id):
            id_count += 1
            receiver_ids.add(receiver_id)
            if valid_reporter:
                pairs.add((reporter, receiver_id))

    return {
        "reporting_year": 2024,
        "header_date_token": header[-1],
        "rows": row_count,
        "rows_with_reported_receiver_name": named_count,
        "distinct_reporting_trifids": len(reporters),
        "rows_with_plausible_rcra_receiver_id": id_count,
        "distinct_plausible_rcra_receiver_ids": len(receiver_ids),
        "distinct_trifid_to_plausible_rcra_receiver_id_pairs": len(pairs),
        "rows_by_reported_unit": dict(units),
        "limitations": [
            "Counts refer to chemical-by-reported-offsite-location records, not shipments, businesses, or verified supply matches.",
            "Names count as reported when nonblank and outside a short list of generic placeholders. Names and identities are not independently verified.",
            "RCRA IDs are screened for two letters, one alphanumeric character, and nine digits, excluding repeated-digit suffixes. This is a conservative format check with no registry validation or inferred IDs.",
            "The method columns identify reported off-site management categories and units such as pounds or grams via the unit field. BOE columns indicate basis of estimate. No quantities are summed.",
            "Recovery and recycling labels can include brokers and do not confirm final use by the named receiver. TRI covers reportable chemicals under applicable thresholds rather than total material or waste mass.",
        ],
    }


def audit(archive):
    with archive.open("rb") as source:
        sha256 = hashlib.file_digest(source, "sha256").hexdigest()
    with zipfile.ZipFile(archive) as source, source.open(MEMBER) as member:
        with io.TextIOWrapper(member, encoding="cp1252", errors="replace", newline="") as stream:
            result = profile(csv.reader(stream, delimiter="\t", quoting=csv.QUOTE_NONE))
    return {"archive_sha256": sha256, "member": MEMBER, **result}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.archive), indent=2, sort_keys=True))

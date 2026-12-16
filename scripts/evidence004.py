"""Build and search local, source-linked evidence for experiment 004."""
import argparse
import json
from pathlib import Path
import posixpath
import re
import unicodedata
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

DATA = Path(__file__).resolve().parents[1] / "data" / "004"
DEFAULT_WORKBOOK = Path.home() / "Downloads" / "Database of IS Solutions_v3.0.xlsx"
SHEET = "Database IS Solutions"
REL_ID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
HEADERS = {
    "A": "Category", "B": "IS Solution", "E": "Country",
    "U": "Description", "V": "Reference",
}
RESOURCES = "HIJKLMNOPQRST"
CASE_FIELDS = (
    "country", "material_ja", "material_en", "origin", "process", "output",
    "participants", "evidence", "notes",
)
REGISTER = "https://www.maff.go.jp/j/shokusan/recycle/syokuhin/s_hourei/attach/pdf/keikaku-14.pdf#page=2"


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def read_cases(path):
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or len(cases) != 8:
        raise ValueError("Expected eight illustration records")
    seen = set()
    records = []
    for number, case in enumerate(cases, 1):
        if not isinstance(case, dict) or not all(
            isinstance(case.get(key), str) and case[key].strip() for key in CASE_FIELDS
        ):
            raise ValueError(f"Missing illustration field in entry {number}")
        urls = case.get("sources")
        if not isinstance(urls, list) or not urls or not all(
            isinstance(url, str) and re.fullmatch(r"https?://[^\s/]+[^\s]*", url)
            for url in urls
        ):
            raise ValueError(f"Invalid source URLs in illustration {number}")
        identity = (case["participants"], case["output"], tuple(sorted(urls)))
        if identity in seen:
            raise ValueError(f"Duplicate illustration at entry {number}")
        seen.add(identity)
        records.append({
            **case,
            "id": f"illustration-{number}",
            "collection": "illustration",
            "provenance": {"file": path.name, "entry": number},
            "references": [
                {"name": "Japanese ministry register" if url == REGISTER else case["evidence"],
                 "url": url}
                for url in urls
            ],
        })
    return records


def xml(archive, name):
    return ElementTree.fromstring(archive.read(name))


def relationships(archive, part):
    folder, file = posixpath.split(part)
    name = posixpath.join(folder, "_rels", file + ".rels")
    if name not in archive.namelist():
        return {}
    return {
        rel.attrib["Id"]: rel.attrib["Target"]
        for rel in xml(archive, name).findall("{*}Relationship")
    }


def workbook_rows(archive):
    workbook = "xl/workbook.xml"
    sheets = xml(archive, workbook).findall(".//{*}sheet")
    sheet = next((item for item in sheets if item.get("name") == SHEET), None)
    if sheet is None:
        raise ValueError(f"Missing worksheet {SHEET!r}")
    target = relationships(archive, workbook)[sheet.attrib[REL_ID]]
    part = target.lstrip("/") if target.startswith("/") else posixpath.normpath(
        posixpath.join("xl", target)
    )
    worksheet = xml(archive, part)
    shared_strings = []
    if "xl/sharedStrings.xml" in archive.namelist():
        shared_strings = [
            "".join(t.text or "" for t in item.findall(".//{*}t"))
            for item in xml(archive, "xl/sharedStrings.xml").findall("{*}si")
        ]
    targets = relationships(archive, part)
    hyperlinks = {
        link.attrib["ref"]: targets[link.attrib[REL_ID]]
        for link in worksheet.findall(".//{*}hyperlink") if REL_ID in link.attrib
    }

    for row in worksheet.findall(".//{*}sheetData/{*}row"):
        number = int(row.attrib["r"])
        cells = {}
        for cell in row.findall("{*}c"):
            column = re.fullmatch(r"([A-Z]+)\d+", cell.attrib["r"])[1]
            value = cell.findtext("{*}v", default="")
            if cell.get("t") == "s":
                value = shared_strings[int(value)]
            if cell.get("t") == "inlineStr":
                value = "".join(t.text or "" for t in cell.findall(".//{*}t"))
            if value.strip():
                cells[column] = value.strip()
        if cells:
            yield number, cells, hyperlinks.get(f"V{number}")


def read_workbook(path):
    records = []
    with ZipFile(path) as archive:
        rows = workbook_rows(archive)
        first, header, _ = next(rows, (None, {}, None))
        if first != 1 or any(header.get(key) != value for key, value in HEADERS.items()):
            raise ValueError(f"Unexpected column headings in {SHEET!r}")
        if not all(key in header for key in RESOURCES):
            raise ValueError("Missing a resource column heading")
        for number, cells, link in rows:
            if number != len(records) + 2 or not all(cells.get(key) for key in HEADERS):
                raise ValueError(f"Missing row or required workbook field at row {number}")
            reference = cells["V"]
            links = [url.rstrip(".,;)") for url in re.findall(r'https?://[^\s<>"]+', reference)]
            if link and link.startswith(("http://", "https://")):
                links.append(link)
            records.append({
                "id": f"symba-{number}",
                "collection": "symba",
                "evidence": "Context-only initiative",
                "provenance": {"file": path.name, "sheet": SHEET, "row": number},
                "category": cells["A"],
                "name": cells["B"],
                "country": cells["E"],
                "description": cells["U"],
                "resources": {
                    header[key]: cells[key] for key in RESOURCES
                    if key in cells and normalize(cells[key]) not in {"na", "n/a"}
                },
                "references": [{"name": reference, "urls": list(dict.fromkeys(links))}],
            })
    if len(records) != 165:
        raise ValueError(f"Expected 165 SYMBA rows, found {len(records)}")
    return records


def read_disclosures(path):
    disclosures = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(disclosures, list):
        raise ValueError("Expected a list of company disclosures")
    fields = ("company", "material_en", "report", "limitation", "url")
    records = []
    for number, row in enumerate(disclosures, 1):
        if not isinstance(row, dict) or not all(
            isinstance(row.get(key), str) and row[key].strip() for key in fields
        ):
            raise ValueError(f"Missing company disclosure field in entry {number}")
        if not re.fullmatch(r"https?://[^\s/]+[^\s]*", row["url"]):
            raise ValueError(f"Invalid source URL in company disclosure {number}")
        records.append({
            **{key: row[key] for key in fields},
            "id": f"disclosure-{number}",
            "collection": "disclosure",
            "country": "UK",
            "evidence": "Public company disclosure",
            "provenance": {"file": path.name, "entry": number},
            "references": [{"name": row["report"], "url": row["url"]}],
        })
    return records


def build(cases, workbook, disclosures=None):
    index = {"illustration": read_cases(cases), "symba": read_workbook(workbook)}
    if disclosures is not None:
        index["disclosure"] = read_disclosures(disclosures)
    return index


def search(index, query, collection=None):
    """Search supplied illustration aliases and literal words in workbook text."""
    term = normalize(query)
    if not term:
        raise ValueError("Enter a non-empty search term")
    pattern = re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)")
    result = {}
    if collection in (None, "illustration"):
        illustrations = index["illustration"]
        english_aliases = {
            normalize(row["material_en"]) for row in illustrations
            if term in {normalize(row[key]) for key in ("material_ja", "material_en")}
        }
        result["illustration"] = [
            row for row in illustrations
            if normalize(row["material_en"]) in english_aliases or any(
                pattern.search(normalize(row[key]))
                for key in ("material_ja", "material_en", "output", "participants", "process", "origin")
            )
        ]
    if collection in (None, "symba"):
        result["symba"] = [
            row for row in index["symba"] if any(
                pattern.search(normalize(value))
                for value in (row["name"], row["description"], *row["resources"].values())
            )
        ]
    if collection == "disclosure" or (collection is None and "disclosure" in index):
        result["disclosure"] = [
            row for row in index.get("disclosure", []) if any(
                pattern.search(normalize(row[key]))
                for key in ("company", "material_en", "report")
            )
        ]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    build_parser = actions.add_parser("build")
    build_parser.add_argument("--cases", type=Path, default=DATA / "cases.json")
    build_parser.add_argument("--workbook", type=Path, default=DEFAULT_WORKBOOK)
    build_parser.add_argument("--disclosures", type=Path)
    build_parser.add_argument("--index", type=Path, default=DATA / "context.json")
    search_parser = actions.add_parser("search")
    search_parser.add_argument("query")
    search_parser.add_argument("--index", type=Path, default=DATA / "context.json")
    search_parser.add_argument("--collection", choices=("illustration", "symba", "disclosure"))
    args = parser.parse_args()
    try:
        if args.action == "build":
            index = build(args.cases, args.workbook, args.disclosures)
            args.index.parent.mkdir(parents=True, exist_ok=True)
            args.index.write_text(json.dumps(index, ensure_ascii=False) + "\n", encoding="utf-8")
            summary = f"{len(index['illustration'])} illustrations and {len(index['symba'])} SYMBA initiatives"
            if "disclosure" in index:
                summary += f", plus {len(index['disclosure'])} public company disclosures"
            print(f"Indexed {summary}")
        else:
            index = json.loads(args.index.read_text(encoding="utf-8"))
            print(json.dumps(search(index, args.query, args.collection), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, BadZipFile, ElementTree.ParseError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

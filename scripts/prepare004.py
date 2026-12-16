"""Rebuild the ISDATA by-product candidate extract from the pinned source."""
import argparse
import csv
import hashlib
from pathlib import Path

SHA256 = 'c942cefe08224cf0cb83c277ec0875ced2f62af53f684408817da4c813697164'
URL = 'https://github.com/isdata-org/Industrial-Symbiosis-Word-Vectors'
ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path.home() / 'Downloads/Derived_data_used_to_create_figures_and_charts/all_Exchanges.csv'
OUTPUT = ROOT / 'data/external/isdata/byproduct_candidates.csv'


def extract(source, output, expected_hash=SHA256):
    source, output = Path(source), Path(output)
    if hashlib.sha256(source.read_bytes()).hexdigest() != expected_hash:
        raise ValueError('Source SHA-256 does not match the pinned input')
    if source.resolve() == output.resolve():
        raise ValueError('Output must differ from source')
    output.parent.mkdir(parents=True, exist_ok=True)
    with source.open(encoding='utf-8', newline='') as src, output.open('w', encoding='utf-8', newline='') as dst:
        reader = csv.DictReader(src)
        fields = reader.fieldnames + ['source_row', 'source_line', 'source_url', 'evidence_type']
        writer = csv.DictWriter(dst, fieldnames=fields)
        writer.writeheader()
        for row_number, row in enumerate(reader, 2):
            if row['Attribute'].strip().lower() != 'by-product':
                continue
            if any(not row[k].strip() or row[k].strip().lower() == 'na' for k in ('Supplier', 'Accepter', 'Transaction', 'location')):
                continue
            row.update(source_row=row_number, source_line=reader.line_num, source_url=URL, evidence_type='research_case_only')
            writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    args = parser.parse_args()
    extract(args.source, args.output)


if __name__ == '__main__':
    main()

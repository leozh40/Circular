"""Audit the downloaded feedstock dictionary, Australia workbook and Brazil CSV."""
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

LOCAL = Path(__file__).resolve().parents[1] / 'data/006b'
MATERIALS = {'waste', 'renewable_by_product', 'fossil_by_product'}


def labelled(rows):
    counts, ids = Counter(), set()
    for row in rows:
        counts[row['curated_material_status']] += 1
        ids.add(row['record_id'])
    return {'item_rows': sum(counts.values()), 'source_ids': len(ids),
            'rows_by_label': counts, 'waste_or_byproduct_rows': sum(counts[k] for k in MATERIALS)}


def dictionary(path):
    with ZipFile(path) as z:
        def table(suffix):
            name, = (f for f in z.namelist() if f.endswith('/' + suffix))
            with io.TextIOWrapper(z.open(name), encoding='utf-8-sig', newline='') as stream:
                yield from csv.DictReader(stream)
        result = labelled(table('feedstock_all_technologies_labels_final.csv'))
        keys, counts, total = set(), Counter(), 0
        for row in table('global__unique_items_dictionary_labeling_all_technologies.csv'):
            keys.add(row['token_canon'])
            counts[row['curated_material_status']] += 1
            total += int(row['n_rows_merged'])
        return {**result, 'dictionary_rows': sum(counts.values()), 'distinct_keys': len(keys),
                'dictionary_waste_or_byproduct_rows': sum(counts[k] for k in MATERIALS),
                'dictionary_reported_members': total, 'unreconciled_difference': result['item_rows'] - total}


def australia(path):
    years, regions, types = Counter(), Counter(), set()
    with ZipFile(path) as book:
        doc = ET.fromstring(book.read('xl/workbook.xml'))
        if doc.findall('.//{*}sheet')[1].get('name') != 'Database':
            raise ValueError('Unexpected sheet order')
        strings = [''.join(t.text or '' for t in node.findall('.//{*}t'))
                   for node in ET.fromstring(book.read('xl/sharedStrings.xml'))]
        with book.open('xl/worksheets/sheet2.xml') as stream:
            for _, row in ET.iterparse(stream, events=('end',)):
                if not row.tag.endswith('}row'):
                    continue
                values = {}
                for cell in row.findall('{*}c'):
                    raw = cell.findtext('{*}v', '')
                    values[cell.get('r').rstrip('0123456789')] = strings[int(raw)] if cell.get('t') == 's' else raw
                if row.get('r') == '2':
                    if [values[k] for k in 'ABDH'] != ['Year','Jurisdiction','Type','Tonnes']:
                        raise ValueError('Unexpected Australian workbook headers')
                elif int(row.get('r')) > 2 and all(values.get(k) for k in 'ABDH'):
                    years[values['A']] += 1
                    regions[values['B']] += 1
                    types.add(values['D'])
                row.clear()
    return {'rows_with_year_region_type_and_tonnage': sum(years.values()),
            'distinct_types': len(types), 'rows_by_year': years, 'rows_by_jurisdiction': regions}


def brazil(path):
    with path.open(encoding='latin1', newline='') as handle:
        reader = csv.reader(handle, delimiter=';')
        columns = next(reader)
        records = list(reader)
    if (not columns or columns[0] != 'NOME DA BASE DE DADOS'
            or [r[0] for r in records if r and r[0]] != ['MTR Nacional']
            or not any('somente mediante solicitação' in cell for r in records for cell in r)):
        raise ValueError('Recheck the Brazilian resource before classifying it')
    return {'header_columns': len(columns), 'access': 'API by request', 'unit': 'Catalogue details about MTR. No shipment rows identified.'}


def main():
    results = {}
    for name, read in [('labels.zip', dictionary), ('australia.xlsx', australia), ('brazil.sample', brazil)]:
        path = LOCAL / name
        with path.open('rb') as file:
            checksum = hashlib.file_digest(file, 'sha256').hexdigest()
        results[name] = {'sha256': checksum, **read(path)}
    print(json.dumps(results, indent=2, ensure_ascii=False, sort_keys=True))


if __name__ == '__main__':
    main()

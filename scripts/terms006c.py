"""Stream the DataverseNO global feedstock dictionary vocabulary."""
from collections.abc import Callable
import csv
import io
from pathlib import Path
from zipfile import ZipFile

_NAME = 'global__unique_items_dictionary_labeling_all_technologies.csv'
_FIELDS = {'token_canon', 'feedstock_item_representative', 'curated_material_status', 'n_rows_merged'}
_ALLOWED = {'waste', 'renewable_by_product', 'fossil_by_product'}
_PLACEHOLDERS = {'', '-', '--', '?', 'n/a', 'na', 'none', 'null', 'unknown', 'not applicable', 'not_applicable'}


def extract(path: Path, emit: Callable[[dict], None]) -> dict[str, int]:
    counts = {'input_rows': 0, 'emitted_rows': 0, 'excluded_status': 0,
              'excluded_placeholder': 0, 'excluded_members': 0}
    seen = set()
    with ZipFile(path) as archive:
        matches = [n for n in archive.namelist() if n.rsplit('/', 1)[-1] == _NAME]
        if len(matches) != 1:
            raise ValueError('Expected exactly one global dictionary CSV')
        with archive.open(matches[0]) as raw, io.TextIOWrapper(raw, encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            if not reader.fieldnames or not _FIELDS.issubset(reader.fieldnames):
                raise ValueError('Missing expected dictionary fields')
            for ordinal, row in enumerate(reader, 1):
                counts['input_rows'] += 1
                key = row['token_canon']
                material = row['feedstock_item_representative']
                status = row['curated_material_status']
                if key in seen:
                    raise ValueError(f'Duplicate source key: {key!r}')
                seen.add(key)
                if status not in _ALLOWED:
                    counts['excluded_status'] += 1
                elif any(not isinstance(v, str) or v.strip().casefold() in _PLACEHOLDERS or not any(c.isalnum() for c in v) for v in (key, material)):
                    counts['excluded_placeholder'] += 1
                else:
                    try:
                        members = int(row['n_rows_merged'])
                    except (TypeError, ValueError):
                        members = 0
                    if members <= 0:
                        counts['excluded_members'] += 1
                        continue
                    emit({'source_row': ordinal, 'key': key, 'material': material,
                          'status': status, 'members': members})
                    counts['emitted_rows'] += 1
    return counts

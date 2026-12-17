"""Extract eligible individual TRI reporter-to-receiver records."""
import csv
import io
import re
from pathlib import Path
from typing import Callable
from zipfile import ZipFile

from scripts.tri006b import HEADERS, MEMBER, PLACEHOLDERS, valid_receiver_id


def extract(path: Path, emit: Callable[[dict], None]) -> dict[str, int]:
    counts = dict.fromkeys(('input_rows', 'emitted_rows', 'excluded_reporter',
                            'excluded_receiver', 'excluded_chemical', 'excluded_unit',
                            'distinct_pairs'), 0)
    pairs = set()
    with ZipFile(path) as archive, archive.open(MEMBER) as raw:
        with io.TextIOWrapper(raw, encoding='cp1252', newline='') as stream:
            rows = csv.reader(stream, delimiter='\t', quoting=csv.QUOTE_NONE)
            header = next(rows, [])
            if (len(header) != 199
                or any(not name.startswith(f'{i}. ') for i, name in enumerate(header[:198], 1))
                or any(header[i - 1] != f'{i}. {name}' for i, name in HEADERS.items())
                or not re.fullmatch(r'[0-9]{8}', header[-1])):
                raise ValueError('Unexpected EPA TRI file 3a header')
            for ordinal, row in enumerate(rows, 1):
                if len(row) != len(header) or row[40] != '2024' or row[-1]:
                    raise ValueError(f'Unexpected record structure or year on line {ordinal + 1}')
                counts['input_rows'] += 1
                reporter, receiver = row[1].strip().upper(), row[104].strip().upper()
                chemical, unit = row[5], row[11].strip().upper()
                if reporter in PLACEHOLDERS:
                    counts['excluded_reporter'] += 1
                elif not valid_receiver_id(receiver):
                    counts['excluded_receiver'] += 1
                elif chemical.strip().upper() in PLACEHOLDERS:
                    counts['excluded_chemical'] += 1
                elif unit not in {'POUNDS', 'GRAMS'}:
                    counts['excluded_unit'] += 1
                else:
                    emit({'source_row': ordinal, 'origin_id': reporter, 'destination_id': receiver,
                          'material': chemical, 'unit': unit, 'sequence': row[105]})
                    counts['emitted_rows'] += 1
                    pairs.add((reporter, receiver))
    counts['distinct_pairs'] = len(pairs)
    return counts

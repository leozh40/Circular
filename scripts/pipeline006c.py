"""Create immutable, local review files from three pinned 006B sources."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unicodedata

from scripts import chile006c, terms006c, tri006c

ROOT = Path(__file__).resolve().parents[1]
AUDITS = ROOT / 'experiments/006b_sources'
LEXICON = ROOT / 'experiments/006c_pipeline'
REVIEW_CODES = {
    '161102', '170209', '180102', '210401', '210404', '210405', '210504', '210604',
    '210704', '210706',
}


def digest(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sources():
    cl = read(AUDITS / 'chile_audit.json')['generator']
    us = read(AUDITS / 'tri_audit.json')
    terms = read(AUDITS / 'resources_audit.json')['labels.zip']
    return {
        'cl_sinader_2025': ('generators.xlsx', cl['sha256'], chile006c.extract,
                            cl['counts']['rows'], cl['positive_tonnage']['all']['rows']),
        'us_tri_3a_2024': ('us_2024.zip', us['archive_sha256'], tri006c.extract,
                           us['rows'], us['rows_with_plausible_rcra_receiver_id']),
        'feedstock_v1': ('labels.zip', terms['sha256'], terms006c.extract,
                         terms['dictionary_rows'], terms['dictionary_waste_or_byproduct_rows']),
    }


def normalise(text):
    """Comparison only. Preserve punctuation, numbers and Unicode distinctions."""
    return ' '.join(unicodedata.normalize('NFC', text).split())


def glossary():
    materials = {}
    for suffix in ('01_09', '10_17', '18_21'):
        entries = read(LEXICON / f'ler_{suffix}.json')
        if materials.keys() & entries.keys():
            raise ValueError('Overlapping LER chapters')
        materials.update(entries)
    treatments = read(LEXICON / 'treatments.json')
    if (len(materials) != 335 or len(treatments) != 81 or not REVIEW_CODES <= materials.keys()
            or not all(v.strip() for v in [*materials.values(), *treatments.values()])):
        raise ValueError('Incomplete glossary for pinned Chile release')
    return materials, treatments


def translate(row, materials, treatments):
    code = row['code']
    english = materials[code]
    refs = r'\b\d{2} \d{2} \d{2}\b'
    if re.findall(refs, row['material']) != re.findall(refs, english):
        raise ValueError(f'Changed cross-reference in {code}')
    return dict(material_en=english,
                treatments_en=[treatments[label] if label else None for label in row['treatments']],
                translation_status='needs_review' if code in REVIEW_CODES else 'draft')


def stage(name, source, folder, extract, lexicon):
    previous = written = flagged = repeats = 0
    descriptions, seen, labels = {}, {}, set()
    target = folder / f'{name}.jsonl'
    with target.open('x', encoding='utf-8', newline='\n') as stream:
        def emit(raw):
            nonlocal previous, written, flagged, repeats
            ordinal = raw['source_row']
            if ordinal <= previous:
                raise ValueError('Non-increasing source row')
            previous = ordinal
            row = dict(raw, source=name, training_allowed=False)
            if name == 'cl_sinader_2025':
                if descriptions.setdefault(raw['code'], raw['material']) != raw['material']:
                    raise ValueError('Conflicting descriptions for one LER code')
                labels.update(filter(None, raw['treatments']))
                row.update(translate(raw, *lexicon))
                flagged += row['translation_status'] == 'needs_review'
            row['material_normalised'] = normalise(row.get('material_en', row['material']))
            if not row['material_normalised'] or '\ufffd' in row['material_normalised']:
                raise ValueError('Empty or damaged material label')
            # Repeated fields can be separate reports. Keep every source ordinal.
            fields = {k: v for k, v in raw.items() if k != 'source_row'}
            key = hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).digest()
            first = seen.setdefault(key, ordinal)
            if first != ordinal:
                row['same_fields_as'] = first
                repeats += 1
            stream.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + '\n')
            written += 1

        counts = extract(source, emit)
    excluded = sum(n for k, n in counts.items() if k.startswith('excluded_'))
    if written != counts['emitted_rows'] or written + excluded != counts['input_rows']:
        raise ValueError(f'Unreconciled extraction counts for {name}')
    if name == 'cl_sinader_2025':
        counts.update(material_codes_translated=len(descriptions),
                      treatment_labels_translated=len(labels), translation_review_rows=flagged,
                      translation_review_codes=len(REVIEW_CODES.intersection(descriptions)))
    return dict(counts, repeated_field_rows=repeats, output_sha256=digest(target))


def run(inputs, output, specs):
    for filename, expected, *_ in specs.values():
        if digest(inputs / filename) != expected:
            raise ValueError(f'{filename} differs from 006B. Audit this release before use.')
    lexicon = glossary()
    output.mkdir(parents=True, exist_ok=True)
    summary = {'schema': '006c-v1', 'training_rows': 0, 'sources': {},
               'glossary_sha256': hashlib.sha256(json.dumps(lexicon, sort_keys=True).encode()).hexdigest()}
    with tempfile.TemporaryDirectory(dir=output) as temp:
        folder = Path(temp)
        for name, (filename, expected, extract, total, retained) in specs.items():
            stats = stage(name, inputs / filename, folder, extract, lexicon)
            if (stats['input_rows'], stats['emitted_rows']) != (total, retained):
                raise ValueError(f'{name} differs from 006B counts')
            summary['sources'][name] = dict(stats, input_sha256=expected)
        report = json.dumps(summary, indent=2, sort_keys=True) + '\n'
        manifest = folder / 'manifest.json'
        manifest.write_text(report, encoding='utf-8')
        snapshot = output / digest(manifest)
        if snapshot.exists():
            if (snapshot.is_symlink() or not snapshot.is_dir()
                    or {p.name for p in snapshot.iterdir()} != {p.name for p in folder.iterdir()}
                    or any(p.is_symlink() or not p.is_file() for p in snapshot.iterdir())):
                raise ValueError('Existing local snapshot has been modified')
            for file in folder.iterdir():
                if digest(snapshot / file.name) != digest(file):
                    raise ValueError('Existing local snapshot has been modified')
        else:
            folder.rename(snapshot)
    return summary


if __name__ == '__main__':
    result = run(ROOT / 'data/006b', ROOT / 'data/006c', sources())
    print(json.dumps(result, indent=2, sort_keys=True))

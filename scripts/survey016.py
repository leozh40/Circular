"""Collect an APC product listing review queue. Never creates training labels."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import subprocess
from urllib.request import urlopen

from scripts.sources007b import ROOT, sha

URL = 'https://p2infohouse.org/ref/31/30490.pdf'
LOCAL = ROOT / 'data/017b'
COMPANY = re.compile(r'(?im)^[ \t•-]*company:[ \t]*')
CONTENT = re.compile(r'(?im)^[ \t]*content:[ \t]*([^\n]+)')
COMMENT = re.compile(r'(?im)^[ \t]*comments:[ \t]*([^\n]+)')
SPECIFIC = re.compile(r'\b(?:HDPE|LDPE|LLDPE|PET|polyethylene|polypropylene|polystyrene|'
                      r'vinyl|PVC|reclaimed cotton|tire scrap|beverage bottles)\b', re.I)
POSITIVE = re.compile(r'^(?:[1-9]\d?|100)(?:\+|[-–]\d+)?\s*%\s*(?:minimum )?'
                      r'(?:post[- ]consumer|recovered material)\b', re.I)


def extract(text):
    """Treat the material tokens as leads. They can also describe an output."""
    blocks = COMPANY.split(text.replace('**', '').replace('\r\n', '\n'))[1:]
    for i, block in enumerate(blocks, 1):
        name = block.split('\n', 1)[0].strip()
        claim, detail = CONTENT.search(block), COMMENT.search(block)
        content = claim[1].strip() if claim else ''
        terms = sorted({m.casefold() for m in SPECIFIC.findall(detail[1])}) if detail else []
        if not name or not POSITIVE.search(content):
            state = 'unclear_minimum'
        elif not terms:
            state = 'no_specific_term'
        else:
            state = 'check_source'
        yield dict(position=i, company=name, claim=content, terms=';'.join(terms), state=state)


def fetch(folder):
    """Optional fresh collection. Do not silently overwrite an earlier snapshot."""
    path = folder / 'source.pdf'
    if not path.exists():
        with urlopen(URL, timeout=60) as response:
            pdf = response.read(30_000_001)
        if not pdf.startswith(b'%PDF-') or len(pdf) > 30_000_000:
            raise ValueError('Unexpected survey response')
        path.write_bytes(pdf)
    out = folder / 'poppler.txt'
    if not out.exists():
        subprocess.run(['pdftotext', '-raw', str(path), str(out)], check=True)
    return out


def run(path, folder):
    records = list(extract(path.read_text(encoding='utf-8')))
    if not records:
        raise ValueError('No product records extracted')
    with (folder / 'candidates.csv').open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    return dict(source=URL, input_sha256=sha(path), listings=len(records),
                review_counts=dict(sorted(Counter(r['state'] for r in records).items())),
                company_strings=len({r['company'] for r in records if r['state'] == 'check_source'}),
                queue_sha256=sha(folder / 'candidates.csv'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('--text', type=Path, default=LOCAL / 'listings.txt')
    args = parser.parse_args()
    LOCAL.mkdir(exist_ok=True, parents=True)
    print(json.dumps(run(fetch(LOCAL) if args.fetch else args.text, LOCAL), indent=2))

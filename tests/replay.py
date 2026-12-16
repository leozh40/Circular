"""Run from the root with python3 tests/replay.py."""
import json
from pathlib import Path
from subprocess import check_output

root = Path(__file__).resolve().parents[1]
expected = json.loads((root / 'experiments/001_baseline/expected.json').read_text())
actual = json.loads(check_output(['node','scripts/audit.mjs','data/w2r.json'],cwd=root))
if actual != expected:
    raise SystemExit(f'Unexpected audit result: {actual}')
print('All baseline counts and metrics reproduced.')

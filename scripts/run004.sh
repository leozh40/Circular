#!/bin/sh
# Run from the project root after restoring the private inputs.
set -eu
py=${PYTHON:-python3.14}
downloads=${CIRCULAR_DOWNLOADS:-"$HOME/Downloads"}
early=${PI_2024:-"$downloads/2024 Pollution Inventory Dataset/2024 Pollution Inventory Dataset.xlsx"}
late=${PI_2025:-"$downloads/2025 Pollution Inventory Dataset.xlsx"}
symba=${SYMBA:-"$downloads/Database of IS Solutions_v3.0.xlsx"}
cases=${CASES:-data/004/cases.json}
exchanges=${EXCHANGES:-"$downloads/Derived_data_used_to_create_figures_and_charts/all_Exchanges.csv"}

"$py" - "$symba" "$cases" <<'PY'
import hashlib
from pathlib import Path
import sys

for filename, expected in zip(sys.argv[1:], [
    "0fbb22c705e33e1b289529e746494d81307f321dfbbed98e434b1ef48b0a0f3a",
    "be78306556ae051137ca77a51a563e3a95ee649b5ba7dc9fa888842b7ed866aa",
], strict=True):
    payload = Path(filename).read_bytes()
    if filename == sys.argv[2]:
        payload = payload.rstrip(b"\r\n") + b"\n"
    if hashlib.sha256(payload).hexdigest() != expected:
        raise SystemExit(f"Unexpected source fingerprint for {filename}")
PY
"$py" -m scripts.temporal004 "$early" "$late"
"$py" -m scripts.supply004 "$late"
"$py" -m scripts.prepare004 --source "$exchanges"
"$py" -m scripts.recipient004
"$py" -m scripts.encode003
"$py" -m scripts.hybrid004
"$py" -m scripts.evidence004 build --cases "$cases" --workbook "$symba" \
    --disclosures experiments/004_evidence/disclosures.json
